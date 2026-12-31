"""Native actual receiver integration + independent conservative chart gate.
No stale field reuse; visible charts only, unvalidated regions exact SH fallback.
"""
from pathlib import Path
import argparse,json,gzip,hashlib,math,subprocess,time
from collections import defaultdict
import numpy as np
import chart_common as C
from geometry_lock import optical_lock
MED=.18;P90=.45;L=np.array([.2126,.7152,.0722]);MIN_HOLD=12
def norm(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-30)
def sha(p):return C.SHA(Path(p).read_bytes())
def ys(q):x,y=q['offset'];w,h=q['size'];return slice(y,y+h),slice(x,x+w)
def group_ids(tex,q,side):
 y,x=ys(q);a=tex[side,y,x];return np.unique(a[a>=0])
def verify_source(D,P,cap,layout):
 lock=json.loads((cap/'optical-lock.json').read_text());r=json.loads((cap/'capture-report.json').read_text())
 assert optical_lock(D)['canonicalGeometry']==lock['canonicalGeometry']==r['canonicalGeometry']
 assert r['triangles']==layout['expectedMixedFaces'] and r['triangles']<=3500000
 assert sha(D/'imports/placements.json')==layout['placementSHA256']
 for n,h in layout['nativeInputSHA256'].items():assert sha(P/n)==h
 doc=json.loads((D/'imports/placements.json').read_text());rows={m['id']:m for m in doc['models']};cache={}
 for m,v in layout['sourceLineage'].items():
  f=D/'imports'/rows[m]['url'];assert sha(f)==v['derivedSHA256'];j,b=C.S.decode(f)
  assert j['asset']['extras']['yomichiContactChart']['layoutKey']==layout['layoutKey'];cache[m]=(j,b)
 for e in layout['entries']:
  j,b=cache[e['modelId']];pr=j['meshes'][e['meshIndex']]['primitives'][e['primitiveIndex']];I=C.S.triangle_indices(j,b,pr)
  assert len(I)==e['sourceTriangles'] and pr['attributes']['_YOMI_LIGHT_UV']==e['uvAccessor']
  assert j['accessors'][e['uvAccessor']]['count']==e['vertexCount']
  u=C.raw_attr(j,b,e['uvAccessor']);assert np.all((u==-1).all(1)|((u>=0)&(u<=1)).all(1))
  v=u[:,0]>=0;assert np.all(v[I]==v[I[:,0]][:,None]) and int(v[I[:,0]].sum())==e['validTriangles']
  for k,h in e['orderedRawAttributeSHA256'].items():assert C.SHA(C.raw_attr(j,b,pr['attributes'][k])[I].tobytes())==h
 # Actual exact packed triangle positions and face addresses, not just names.
 legacy,total,ranges=C.ranges(D,doc);assert legacy==layout['legacyFaces'] and total==layout['expectedMixedFaces']
 mixed=np.memmap(cap/'mixed.f32',dtype='<f4',mode='r').reshape(-1,12);assert len(mixed)==total
 err=0.
 for q in layout['charts']:
  for t in q['triangles']:
   start,n=ranges[tuple(t['draw'])];assert 0<=t['ordinal']<n and t['face']==start+t['ordinal']
   diff=float(abs(mixed[t['face'],:9].reshape(3,3)-np.array(t['P'])).max());err=max(err,diff);assert diff<2e-5
 return lock,r,err
def footprint(q,side,p,tex):
 # The exact GPU linear texture coordinate; no chart-specific artificial bias.
 xy=np.array(q['offset'])+np.asarray(p)@np.array(q['basis']).T/q['pitch']-np.array(q['origin'])-.5
 lo=np.floor(xy).astype(int);f=xy-lo;x,y=lo
 if x<0 or y<0 or x+1>=tex.shape[2] or y+1>=tex.shape[1]:return None
 loc=np.array([[side,y,x],[side,y,x+1],[side,y+1,x],[side,y+1,x+1]],dtype=int)
 ids=tex[tuple(loc.T)];w=np.array([(1-f[0])*(1-f[1]),f[0]*(1-f[1]),(1-f[0])*f[1],f[0]*f[1]])
 return ids,w,loc
def value(ids,w,half,valid):
 result=np.zeros((4,4),float);ok=(ids>=0)&valid[np.maximum(ids,0)];result[ok]=half[ids[ok]].astype(float);return w@result
def samples(q,side,tex,valid,n,seed):
 rng=np.random.default_rng(int(seed));T=q['triangles'];A=np.array([t['area']for t in T]);cdf=np.cumsum(A);out=[];sgn=1 if side==0 else -1
 # Independent area-stratified samples, each position genuinely inside a
 # source triangle. Rejection is based only on preexisting binary validity.
 for k in range(max(n*40,512)):
  i=min(len(T)-1,int(np.searchsorted(cdf,rng.random()*cdf[-1])));t=T[i];r=math.sqrt(rng.random());v=rng.random();b=np.array([1-r,r*(1-v),r*v])
  P=b@np.asarray(t['P']);ng=sgn*np.asarray(t['G']);ns=sgn*norm(b@np.asarray(t['N']));f=footprint(q,side,P,tex)
  if f is None:continue
  ids,w,loc=f
  if np.any(ids<0) or not np.all(valid[ids]):continue
  out.append({'chart':q['id'],'side':side,'p':P.tolist(),'ng':ng.tolist(),'ns':ns.tolist(),'face':t['face'],'texels':loc.tolist(),'weights':w.tolist(),'ids':ids.tolist()})
  if len(out)>=n:break
 return out
def trace(exe,cap,O,name,items,spp,threads,salt):
 if not items:return np.empty((0,4),'f4')
 p=O/(name+'.jobs');q=O/(name+'.raw')
 np.array([(x['p'],x['ng'],x['ns'],x['face'])for x in items],dtype=C.JOB).tofile(p)
 subprocess.run(list(map(str,[exe,'ray',cap,p,q,spp,threads,salt])),check=True)
 a=np.fromfile(q,'<f4').reshape(-1,4);assert len(a)==len(items) and np.isfinite(a).all() and (a>=0).all() and a[:,:3].max(initial=0)<65504 and np.all(a[:,3]==1);return a
def assess(items,y,half,valid):
 out=[]
 for k,(x,r)in enumerate(zip(items,y)):
  ids=np.array(x['ids']);w=np.array(x['weights']);pred=value(ids,w,half,valid)[:3]
  rel=abs((pred-r[:3])@L)/max(.025,abs(r[:3]@L));out.append(dict(x,rawIndex=k,measuredRGB=r[:3].tolist(),interpolatedRGB=pred.tolist(),relativeLumaError=float(rel),absoluteLumaError=float(abs((pred-r[:3])@L))))
 return out
def metrics(items):return float(np.median([x['relativeLumaError']for x in items])),float(np.quantile([x['relativeLumaError']for x in items],.9))
def seam_audit(charts,tex,half,valid,mutate=True):
 # Exact shared world edge + smooth normal. Hard normal discontinuities do
 # not share irradiance. Shared chart coordinates are naturally identical.
 edges=defaultdict(list)
 for q in charts:
  for t in q['triangles']:
   P=np.asarray(t['P']);N=np.asarray(t['N'])
   k=[tuple(np.r_[np.rint(p/5e-5),np.rint(n/1e-4)].astype('i8'))for p,n in zip(P,N)]
   for a,b in [(0,1),(1,2),(2,0)]:
    aa,bb=(a,b)if k[a]<k[b]else(b,a)
    if k[aa]==k[bb]:continue
    edges[(k[aa],k[bb])].append((q['id'],P[aa],P[bb]))
 comparisons=0;rejected=0;maxerr=0.;checks=[]
 for items in edges.values():
  ids=sorted(set(x[0]for x in items))
  if len(ids)<2:continue
  for a,b in zip(ids,ids[1:]):
   P=next(x for x in items if x[0]==a)
   qa,qb=charts[a],charts[b]
   for side in set(qa['sides'])&set(qb['sides']):
    for t in [.25,.5,.75]:
     p=P[1]*(1-t)+P[2]*t;f=footprint(qa,side,p,tex);g=footprint(qb,side,p,tex)
     if f is None or g is None:continue
     A=value(f[0],f[1],half,valid);B=value(g[0],g[1],half,valid);err=float(np.max(abs(A-B)));comparisons+=1;maxerr=max(maxerr,err);checks.append({'charts':[a,b],'side':side,'p':p.tolist()})
     if mutate and err>1e-7:
      rr=np.r_[f[0],g[0]];valid[rr[rr>=0]]=False;rejected+=1
 return {'comparisons':comparisons,'rejectedFootprints':rejected,'maxPremultRGBAError':maxerr,'checks':checks}
def main():
 p=argparse.ArgumentParser();p.add_argument('authored',type=Path);p.add_argument('capture',type=Path);p.add_argument('chart_source',type=Path);p.add_argument('out',type=Path);p.add_argument('--spp',type=int,default=64);p.add_argument('--threads',type=int,default=4);a=p.parse_args()
 D,cap,P,O=map(lambda x:x.resolve(),[a.authored,a.capture,a.chart_source,a.out]);assert not O.exists() and a.spp>=64 and 1<=a.threads<=4;O.mkdir(parents=True)
 start=time.monotonic();layout=json.loads((P/'chart-layout.json').read_text());charts=layout['charts'];W,H=layout['width'],layout['height'];lock,r,positionError=verify_source(D,P,cap,layout)
 tex=np.fromfile(P/'texel-map.bin','<i4').reshape(2,H,W);jobs=np.fromfile(P/'texel-jobs.bin',C.JOB);assert len(jobs)==layout['jobs'] and tex.max()<len(jobs)
 sourceTex=tex.copy();visbin=P/'visibility-jobs.bin';exe=O/'chart-samples'
 subprocess.run(['c++','-std=c++17','-O3','-pthread',str(Path(__file__).resolve().with_name('chart_samples.cpp')),'-o',str(exe)],check=True)
 subprocess.run(list(map(str,[exe,'visibility',cap,visbin,O/'visibility.raw',64,a.threads,991])),check=True)
 vis=np.fromfile(O/'visibility.raw','u1');assert len(vis)==visbin.stat().st_size//C.VIS.itemsize and (vis<=1).all()
 groups=set();visibility=[]
 for g in layout['visibilityGroups']:
  q=charts[g['chart']];side=g['side'];ct=int(vis[g['offset']:g['offset']+g['count']].sum());ok=ct>0;visibility.append(dict(g,visible=ct,passed=ok))
  if ok:groups.add((q['id'],side))
  else:y,x=ys(q);tex[side,y,x]=-1
 active=np.unique(tex[tex>=0]);assert len(active)>0,'No physically visible chart side';jobs[active].tofile(O/'primary.jobs')
 subprocess.run(list(map(str,[exe,'ray',cap,O/'primary.jobs',O/'primary.raw',a.spp,a.threads,7127])),check=True)
 primary=np.fromfile(O/'primary.raw','<f4').reshape(-1,4);assert len(primary)==len(active) and np.isfinite(primary).all() and (primary>=0).all() and primary[:,:3].max()<65504 and np.all(primary[:,3]==1)
 active.astype('<i4').tofile(O/'active.ids');half=np.zeros((len(jobs),4),'<f2');half[active]=primary.astype('<f2');valid=np.zeros(len(jobs),bool);valid[active]=True
 def kill(key):
  valid[group_ids(tex,charts[key[0]],key[1])]=False
 # Dense area-spaced independent local rejection. Same accepted radiance data,
 # no smoothing, only invalidating source physical side IDs.
 local=[]
 for i,s in sorted(groups):
  q=charts[i];n=max(24,math.ceil(q['area']/(4*q['pitch'])**2))
  local+=samples(q,s,tex,valid,n,11001+131*i+17*s)
 y=trace(exe,cap,O,'local',local,96,a.threads,15177);localEvidence=assess(local,y,half,valid)
 for x in localEvidence:
  if x['relativeLumaError']>P90:valid[np.asarray(x['ids'])]=False
 seam0=seam_audit(charts,tex,half,valid,True);stages=[];finalEvidence=[]
 for stage in range(1,4):
  held=[];candidate=set()
  for i,s in sorted(groups):
   q=charts[i];ss=samples(q,s,tex,valid,24,31177+104729*stage+971*i+17*s)
   if len(ss)<MIN_HOLD:kill((i,s));continue
   candidate.add((i,s));held+=ss
  groups=candidate;y=trace(exe,cap,O,'holdout-'+str(stage),held,192,a.threads,51317+stage*10007);evidence=assess(held,y,half,valid);by=defaultdict(list)
  for x in evidence:by[(x['chart'],x['side'])].append(x)
  passed=set();records=[]
  for key in sorted(groups):
   xx=[x for x in by[key]if np.all(valid[np.array(x['ids'])])];med,p90=metrics(xx)if len(xx)>=MIN_HOLD else (999.,999.)
   ok=med<=MED and p90<=P90
   records.append({'group':list(key),'n':len(xx),'median':med,'p90':p90,'passed':ok})
   if ok:passed.add(key)
   else:kill(key)
  groups=passed;stages.append({'stage':stage,'groups':records,'samples':len(evidence)})
  if stage==3:finalEvidence=evidence
 # A later group rejection can invalidate a welded sample of another group.
 # Re-evaluate final independent untouched measurements until fixed point.
 while True:
  seam_audit(charts,tex,half,valid,True)
  rejected=[];finalGroups=[]
  for key in sorted(groups):
   xx=[x for x in finalEvidence if (x['chart'],x['side'])==key and np.all(valid[np.array(x['ids'])])]
   med,p90=metrics(xx)if len(xx)>=MIN_HOLD else (999.,999.)
   if med>MED or p90>P90:rejected.append(key)
   else:finalGroups.append({'group':list(key),'n':len(xx),'median':med,'p90':p90})
  if not rejected and seam_audit(charts,tex,half,valid,False)['maxPremultRGBAError']<=1e-7:break
  for key in rejected:kill(key);groups.remove(key)
 assert groups,'No contact-irradiance chart side met independent thresholds; ship SH only'
 # Any chart never accepted is explicitly zero even if a weld was shared.
 A=np.zeros((2,H,W,4),'<f2');mask=(tex>=0)&valid[np.maximum(tex,0)];A[mask]=half[tex[mask]]
 seam1=seam_audit(charts,tex,half,valid,False)
 assert seam1['maxPremultRGBAError']<=1e-7,'seam mismatch after conservative masking; retain SH instead'
 finalKept=[x for x in finalEvidence if (x['chart'],x['side'])in groups and np.all(valid[np.array(x['ids'])])]
 for x in finalKept:
  loc=np.array(x['texels']);pred=np.array(x['weights'])@A[tuple(loc.T)].astype(float);assert abs(pred[3]-1)<1e-7;assert np.max(abs(pred[:3]-np.asarray(x['interpolatedRGB'])))<1e-7
 coverage=[]
 for q in charts:
  yy,xx=ys(q)
  for side in q['sides']:
   total=int(np.sum(sourceTex[side,yy,xx]>=0));good=int(mask[side,yy,xx].sum());key=(q['id'],side)
   assert key in groups or good==0
   coverage.append({'group':list(key),'model':q['modelId'],'pitchMeters':q['pitch'],'sourceAreaM2':q['area'],'physicalTexelCenters':total,'acceptedCenters':good,'passed':key in groups})
 raw=A.tobytes();bin=O/'contact-atlas.bin.gz';bin.write_bytes(gzip.compress(raw,6,mtime=0));med,p90=metrics(finalKept)
 evidence={'visibility':visibility,'localEvidence':localEvidence,'stages':stages,'finalGroups':finalGroups,'finalSamples':finalKept,'seamBefore':seam0,'seamAfter':seam1}
 (O/'holdout-evidence.json').write_bytes(C.enc(evidence))
 report={'canonicalGeometry':lock['canonicalGeometry'],'inputDigest':r['geometryDigest'],'chartReceiptSHA256':sha(P/'chart-layout.json'),'samplesPerTexel':a.spp,'primaryPaths':len(active)*a.spp,'selectionSamples':len(local),'independentHoldoutSpp':192,'thresholds':{'median':MED,'p90':P90,'min':MIN_HOLD},'finalSamples':len(finalKept),'median':med,'p90':p90,'coverage':coverage,'validTexels':int(mask.sum()),'actualPackedTriangleMaxPositionErrorMeters':positionError,'evidenceSHA256':sha(O/'holdout-evidence.json'),'nativeSHA256':{f.name:sha(f)for f in O.iterdir()if f.suffix in {'.jobs','.raw','.ids'}},'seconds':round(time.monotonic()-start,2),'method':'Exact metric triangle texel cosine E/pi, independent four-bounce off-grid heldouts. Failed regions zero alpha and exact SH fallback; no AO double counting.'}
 (O/'guard-report.json').write_bytes(C.enc(report))
 meta={'version':1,'width':W,'height':H,'layers':2,'encoding':'rgba16f-linear-irradiance-valid','bin':'contact-atlas.bin.gz','sha256':sha(bin),'rawHash':C.SHA(raw),'inputDigest':r['geometryDigest'],'canonicalGeometry':lock['canonicalGeometry'],'chartReceiptSHA256':report['chartReceiptSHA256'],'guardReceiptSHA256':sha(O/'guard-report.json'),'validTexels':report['validTexels'],'entries':layout['entries']}
 (O/'contact-atlas.json').write_bytes(C.enc(meta));print('Actual conservative contact atlas',report['validTexels'],'valid texels',len(groups),'accepted chart sides',len(finalKept),'heldouts; median',med,'p90',p90)
if __name__=='__main__':main()
