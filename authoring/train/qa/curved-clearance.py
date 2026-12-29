"""Exact semantic match plus conservative continuous curved-train clearance.
3D convex hull of all original vertices with both car orientations; 0.25m
centerline samples, .12m nominal margin; extra directional longitudinal half-step and rotational guard under R150. Actual body transforms are
midpoints and chord directions of the two bogie pivots s±5.17.
"""
from pathlib import Path
import json,gzip,hashlib,sys
import numpy as np
from scipy.spatial import ConvexHull,cKDTree
R=Path(__file__).resolve().parents[1];B=Path(sys.argv[1]).resolve();S=B/'sources';OUT=Path(sys.argv[2])
V=np.frombuffer(gzip.decompress((R/'curved/rolling/yomichi-local-car.bin.gz').read_bytes()),dtype=np.dtype([('pos','<f4',(3,)),('meta','u1',(12,))]))['pos'].astype(float)
pts=np.concatenate([V,V*np.array([-1,1,-1])]);h=ConvexHull(pts);eq=np.unique(np.round(h.equations,10),axis=0);n=eq[:,:3];d=eq[:,3];directionalGuard=.12+.128*np.abs(n[:,0])+.009*(np.abs(n[:,0])+np.abs(n[:,2]))
def load(p):return json.load(gzip.open(p,'rt') if p.suffix=='.gz' else open(p))
orig=load(S/'r21-scene.json.gz');rec=orig['geo'];add=[];remove=set();world=json.loads((B/'build/world.json').read_text());order=world['replacements']
for name in order:
 q=S/(name+'.json.gz');o=load(q if q.exists() else S/(name+'.json'));over=set(o.get('removeObjects',[]));add=[g for g in add if g[3] not in over];add+=o.get('geo',[]);remove.update(over)
remove.add('Context real crown mass placeholder');rec=[q for q in rec if q[3] not in remove]+add
mapped=[];names=[]
for q in rec:
 v,no,c,name,uv,r,*_=q
 if len(v)!=4 or len(no)!=3:continue
 for idx in ((0,1,2),(0,2,3)):
  a,b,c0=[v[i]for i in idx]
  if a==b or b==c0 or a==c0:continue
  dx,dy,dz=[b[j]-a[j]for j in range(3)];ex,ey,ez=[c0[j]-a[j]for j in range(3)];ar=(dy*ez-dz*ey,dz*ex-dx*ez,dx*ey-dy*ex)
  if sum(x*x for x in ar)<1e-14:continue
  if sum(ar[j]*no[j]for j in range(3))<0:b,c0=c0,b
  mapped.append([*a,*b,*c0]);names.append(name)
raw=(B/'build/bake-input.f32').read_bytes();tri=np.frombuffer(raw,dtype='<f4').reshape(-1,12)[:,:9].reshape(-1,3,3)
assert len(mapped)==len(tri) and np.array_equal(np.asarray(mapped,dtype='<f4').reshape(-1,3,3),tri)
sha=hashlib.sha256(raw).hexdigest();print('matched source',sha,'tris',len(tri),'hull unique planes',len(eq),flush=True);del mapped,rec,orig,add
def rail(s):
 s=np.asarray(s,float);sg=np.where(s<0,-1,1);t=np.maximum(0,np.abs(s)-34);a=np.minimum(t/150,55*np.pi/180);b=np.maximum(0,t-150*55*np.pi/180)
 return np.stack([np.where(t>0,sg*(34+150*np.sin(a)+b*np.cos(a)),s),-29.95+sg*(150*(1-np.cos(a))+b*np.sin(a))],axis=-1)
ss=np.arange(-173.1,173.1001,.25);pa,pb=rail(ss-5.17),rail(ss+5.17);orig=(pa+pb)/2;delta=pb-pa;dirs=delta/np.linalg.norm(delta,axis=1)[:,None]
# Independent broadphase: each static triangle is entirely bounded by a
# centroid sphere and each body is bounded by 9.1m horizontal radius.
xz=tri[:,:,[0,2]].astype(float);cent=xz.mean(1);rad=np.linalg.norm(xz-cent[:,None],axis=2).max(1)
low=tri[:,:,1].min(1);hi=tri[:,:,1].max(1)
mask=(hi>.179)&(low<5.404+.26)
# Global nearest center via rail points (positions, not just x-axis distance).
dist,_=cKDTree(orig).query(cent);mask&=dist<rad+9.25
idx=np.flatnonzero(mask)
# Contact wire: report separately, don't spend repeated poly clipping on its
# thousands of intentional contacts. Still test every nearby support arm.
allowed=np.array([('hard drawn copper contact conductor' in names[i].lower()) for i in idx])
intent=idx[allowed];idx=idx[~allowed]
print('broad candidates',len(idx),'intent conductor triangles',len(intent),flush=True)
groups=[]
for lo,hi in zip([-1,.5,1,2,4,8,16,32,64],[.5,1,2,4,8,16,32,64,1e9]):
 ids=idx[(rad[idx]>lo)&(rad[idx]<=hi)]
 if len(ids):groups.append((ids,cKDTree(cent[ids]),float(rad[ids].max())))
hit_exact=set();hit_margin=set();hit_guard=set();first={};bounds=np.max(np.abs(pts),axis=0)
def clip(poly,margin):
 for k,row in enumerate(eq):
  H=np.dot(poly,row[:3])+row[3]-(margin[k] if np.ndim(margin) else margin);out=[]
  for i,b in enumerate(poly):
   a=poly[i-1];aa,bb=H[i-1],H[i]
   if (aa>0)!=(bb>0):out.append(a+(b-a)*aa/(aa-bb))
   if bb<=0:out.append(b)
  if not out:return False
  poly=np.array(out)
 return True
for k,(s,O,D)in enumerate(zip(ss,orig,dirs)):
 ids=np.concatenate([base[tree.query_ball_point(O,9.25+r)]for base,tree,r in groups])
 if not len(ids):continue
 P=tri[ids].astype(float);DX=P[:,:,0]-O[0];DZ=P[:,:,2]-O[1]
 L=np.stack([DX*D[0]+DZ*D[1],P[:,:,1]-.139,-DX*D[1]+DZ*D[0]],axis=-1)
 lm=L.min(1);lx=L.max(1);m=(lm[:,0]<=bounds[0]+.255)&(lx[:,0]>=-bounds[0]-.255)&(lm[:,1]<=bounds[1]+.255)&(lx[:,1]>=-.255)&(lm[:,2]<=bounds[2]+.255)&(lx[:,2]>=-bounds[2]-.255)
 ids,L=ids[m],L[m]
 if not len(ids):continue
 # Early exact separating plane test, then clip only genuine candidates.
 F=np.einsum('ntk,fk->ntf',L,n)+d
 amin=F.min(axis=1);poss=(amin<=directionalGuard).all(1)
 for j in np.flatnonzero(poss):
  i=int(ids[j]);poly=L[j]
  if i not in hit_guard and clip(poly,directionalGuard):hit_guard.add(i);first.setdefault(i,float(s))
  if i not in hit_margin and (amin[j]<=.12).all() and clip(poly,.12):hit_margin.add(i)
  if i not in hit_exact and (amin[j]<=0).all() and clip(poly,0):hit_exact.add(i)
 if k%400==0:print('sweep',round(s,2),'hits',len(hit_exact),len(hit_margin),len(hit_guard),flush=True)
report={}
for i in hit_guard|hit_margin|hit_exact:
 name=names[i];p=tri[i];m=p.min(0);M=p.max(0)
 r=report.setdefault(name,{'exact':0,'margin12cm':0,'continuousDirectionalGuard':0,'first_s':first.get(i),'xyzMin':[1e9]*3,'xyzMax':[-1e9]*3})
 r['exact']+=i in hit_exact;r['margin12cm']+=i in hit_margin;r['continuousDirectionalGuard']+=i in hit_guard
 r['xyzMin']=np.minimum(r['xyzMin'],m).tolist();r['xyzMax']=np.maximum(r['xyzMax'],M).tolist()
pump={}
for i,name in enumerate(names):
 if name.endswith(('pump moving polished shaft','pump moving handle')):
  a=pump.setdefault(name,[])
  if a and a[-1][1]==i:a[-1][1]=i+1
  else:a.append([i,i+1])
data={'modelSha256':hashlib.sha256((R/'curved/rolling/yomichi-local-car.bin.gz').read_bytes()).hexdigest(),'sourceSha':sha,'source_bytes_sha256':sha,'exact_semantic_mapping':True,'pumpVertices':pump,'triangleCount':len(tri),'mapping':'all positions bitwise exact','sampleCount':len(ss),'sampleSpacing':.25,'guardMargin':'0.12 + .128*abs(nx) + .009*(abs(nx)+abs(nz))','expectedContactConductorTriangles':len(intent),'hullPlanes':len(eq),'objects':report}
OUT.write_text(json.dumps(data,indent=2));print(json.dumps(data,indent=2),flush=True)
