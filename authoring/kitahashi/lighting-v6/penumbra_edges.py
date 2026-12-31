#!/usr/bin/env python3
"""Prepare actual measured RG8 SUN6 partial-edge candidates and physically compare native
fine finite-disk rays + blocker separation. No fake shadow blur or screenshot editing.
"""
from pathlib import Path
import argparse,collections,gzip,hashlib,json,math,struct
import numpy as np
from scipy.ndimage import maximum_filter,minimum_filter,map_coordinates
RAW=np.dtype([('x','<f4'),('y','<f4'),('z','<f4'),('visibility','<f4'),('minBlocker','<f4'),('meanBlocker','<f4'),('maxBlocker','<f4'),('receiver','<i4'),('modeBlocker','<i4'),('blockerRays','<i4')]);assert RAW.itemsize==40
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();load=lambda p:json.loads(Path(p).read_text())
def read(path):
 b=gzip.decompress(path.read_bytes());m,W,H=struct.unpack_from('<3I',b)
 if m==0x314d5359:assert struct.unpack_from('<I',b,12)[0]==2;return np.frombuffer(b,'u1',offset=16).reshape(2,H,W,2)
 if m==0x364e5553:return np.frombuffer(b,'u1',offset=12).reshape(6,H,W,2)[4:]
 raise ValueError('Expected exact mixed SUN6 receiver ABI')
def worldcoord(layer,y,x,W,H):return (8+(y+.5)*60/H,4+(x+.5)*32/W) if layer==0 else (-23+(x+.5)*38/W,-74+(y+.5)*39/H)
def uvindex(layer,X,Z,W,H):return ((X-8)/60*H-.5,(Z-4)/32*W-.5) if layer==0 else ((Z+74)/39*H-.5,(X+23)/38*W-.5)
def camera(world,x,z,dir):
 # Exact source route circles + collision AABB, not teleport through solid fixtures.
 def walk(X,Z):
  if not any((X-a)**2+(Z-b)**2<(max(0,r-.24))**2 for a,b,r in world['extraWalk']):return False
  for s in world['solids']:
   if len(s)>=6 and s[4]>.3 and s[5]<1.7 and abs(X-s[0])<s[2]/2+.25 and abs(Z-s[1])<s[3]/2+.25:return False
  return True
 for d in [1.2,1.6,2.0,2.3]:
  for angle in [0,math.pi/2,-math.pi/2,math.pi,math.pi/4,-math.pi/4]:
   v=np.array([math.cos(angle)*dir[0]-math.sin(angle)*dir[1],math.sin(angle)*dir[0]+math.cos(angle)*dir[1]]);P=np.array([x,z])-v*d
   if walk(*P):return [float(P[0]),float(P[1]),math.atan2(x-P[0],-(z-P[1])),-math.atan2(1.55,d)]
 return None

def prepare(field,world,out):
 A=read(field);_,H,W,_=A.shape;w=load(world);offsets=np.linspace(-.35,.35,71);candidates=[];jobs=[]
 for layer in range(2):
  a=A[layer,:,:,0]/255.;valid=A[layer,:,:,1]>0;yu,xu=np.gradient(a);metric=[60/H,32/W] if layer==0 else [39/H,38/W];yu/=metric[0];xu/=metric[1];mag=np.hypot(yu,xu);select=valid&(a>.15)&(a<.85)&(minimum_filter(valid,size=7))&(maximum_filter(a,size=7)>.96)&(minimum_filter(a,size=7)<.04)
  ys,xs=np.where(select);score=mag[ys,xs];order=np.argsort(-score);used=[]
  for i in order:
   y,x=int(ys[i]),int(xs[i]);X,Z=worldcoord(layer,y,x,W,H)
   if any((X-a0)**2+(Z-b0)**2<1.2**2 for a0,b0 in used):continue
   v=np.array([yu[y,x],xu[y,x]]) if layer==0 else np.array([xu[y,x],yu[y,x]]);v/=max(1e-12,np.linalg.norm(v));P=np.array([X,Z])+offsets[:,None]*v;iy,ix=uvindex(layer,P[:,0],P[:,1],W,H);profile=map_coordinates(a,[iy,ix],order=1,mode='nearest');coverage=map_coordinates(valid.astype(float),[iy,ix],order=0,mode='nearest');
   # Coherent region: a true edge crossing full sun and full shade, no isolated speckle.
   if coverage.min()<.99 or profile[:8].mean()>.1 or profile[-8:].mean()<.9 or np.sum(np.maximum(0,-np.diff(profile)))>.18:continue
   pose=camera(w,X,Z,v)
   if pose is None:continue
   resid=float(np.sum(np.maximum(0,-np.diff(profile))));width=float(np.interp(.9,np.maximum.accumulate(profile),offsets)-np.interp(.1,np.maximum.accumulate(profile),offsets));used.append((X,Z));candidates.append({'id':len(candidates),'region':layer,'receiverCenterXZ':[X,Z],'towardLitXZ':v.tolist(),'candidatePose':pose,'jobOffset':len(jobs),'jobCount':len(P),'RG8InterpolatedVisibility':profile.tolist(),'RG8width10to90M':width,'monotonicDeviation':resid,'pixelCenter':[y,x]});jobs.extend(P.tolist())
   if len(used)>=24:break
 out.mkdir(parents=True,exist_ok=False);np.asarray(jobs,'<f4').tofile(out/'points.bin');j={'version':1,'fieldSHA256':sha(field),'worldSHA256':sha(world),'offsetMeters':offsets.tolist(),'candidates':candidates,'pointsSHA256':sha(out/'points.bin')};(out/'candidates.json').write_text(json.dumps(j,indent=2));print('Actual measured RG8 edge candidates',len(candidates),'jobs',len(jobs));return j

def report(cap,work,field,profile):
 c=load(work/'candidates.json');assert c['fieldSHA256']==sha(field) and c['pointsSHA256']==sha(work/'points.bin');A=np.fromfile(work/'native-edge.raw',RAW);p=load(profile);r=load(cap/'capture-report.json');assert r['lightingProfile']['sourceSHA256']==sha(profile) and p['kind']=='day';d=load(cap/'capture-input.json');models=[];start=0
 for k,n in d['byModel'].items():models.append((start,start+n,k));start+=n
 def model(i):return next((name for a,b,name in models if a<=i<b),'unmatched')
 off=np.array(c['offsetMeters']);res=[]
 for q in c['candidates']:
  j=q['jobOffset'];s=A[j:j+q['jobCount']];vis=s['visibility'].astype(float);partial=(vis>.1)&(vis<.9)&(s['blockerRays']>0)&(s['receiver']>=0);shade=(vis<.1)&(s['blockerRays']>0);sun=vis>.9
  if not partial.any() or not shade.any()or not sun.any() or np.any(s['receiver']<0):continue
  if np.sum(np.maximum(0,-np.diff(vis)))>.35 or vis[:5].mean()>.15 or vis[-5:].mean()<.85:continue
  ids=s['modeBlocker'][partial];dist=s['meanBlocker'][partial];major=collections.Counter(model(int(i))for i in ids if i>=0).most_common(1)[0];width=float(np.interp(.9,np.maximum.accumulate(vis),off)-np.interp(.1,np.maximum.accumulate(vis),off));medianDist=float(np.median(dist));
  # Physical scale perpendicular to solar rays; horizontal receiver projection
  # bound additionally expands by 1/sin(solar elevation). Tree shapes may differ.
  full=2*medianDist*math.tan(p['solarDiskRadiusRad']);res.append({**q,'actualSolarSamples':256,'actualWidth10to90M':width,'representativeBlockerRangeM':medianDist,'physicalFullPenumbraTransverseM':full,'physicalFullPenumbraGroundBoundM':full/p['solarDirection'][1],'dominantBlockerModel':major[0],'dominantBlockerFrequency':major[1]/len(ids),'actualVisibility':vis.tolist(),'actualReceiverFaceIDs':sorted(set(map(int,s['receiver']))),'actualBlockerFaceIDs':sorted(set(map(int,ids))),'actualBlockerRanges':dist.tolist(),'actualVsRG8MeanAbs':float(np.mean(np.abs(vis-q['RG8InterpolatedVisibility']))),'cameraPose':q['candidatePose']})
 res.sort(key=lambda q:(-q['dominantBlockerFrequency'],q['actualVsRG8MeanAbs']));result={'version':1,'fieldSHA256':sha(field),'profileSHA256':sha(profile),'inputDigest':r['geometryDigest'],'nativeEdgeRawSHA256':sha(work/'native-edge.raw'),'actualAcceptedEdges':len(res),'edges':res};(work/'penumbra-report.json').write_text(json.dumps(result,indent=2));print('Actual physically sampled coherent edges:',len(res));
 for z in res[:10]:print(z['dominantBlockerModel'],z['representativeBlockerRangeM'],z['actualWidth10to90M'],z['physicalFullPenumbraGroundBoundM'],z['cameraPose'])
if __name__=='__main__':
 p=argparse.ArgumentParser();s=p.add_subparsers(dest='cmd',required=True);a=s.add_parser('prepare');a.add_argument('field',type=Path);a.add_argument('world',type=Path);a.add_argument('out',type=Path);a=s.add_parser('report');a.add_argument('cap',type=Path);a.add_argument('work',type=Path);a.add_argument('field',type=Path);a.add_argument('profile',type=Path);q=p.parse_args()
 if q.cmd=='prepare':prepare(q.field,q.world,q.out)
 else:report(q.cap,q.work,q.field,q.profile)
