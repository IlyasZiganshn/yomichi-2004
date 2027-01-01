"""Exact R8 ordinary Tada porch source material/geometry ray-classification.
Source ray stack through real transparent panes, closed-vs-open topology.
No shader edit, no browser, no native bake."""
from pathlib import Path
import numpy as np,json,struct,hashlib,math,collections
from PIL import Image
D=Path.cwd();cap=D/'v6-r7-native-day/main';rt=D/'v6-r7-day-r8-pages';qa=D/'qa-v6/r8-live-final';out=D/'transport-v6/r8-tada-glass-audit'
info=json.load(open(cap/'capture-input.json'));n=info['triangles'];irr=json.load(open(rt/'imports/irradiance.json'));assert info['inputDigest']==irr['inputDigest'];G=np.memmap(cap/'mixed.f32','<f4','r',shape=(n,12));FD=np.dtype([('mi','<i4'),('rest','V72')]);F=np.memmap(cap/'face-info.bin',FD,'r',shape=(n,));f=open(cap/'optical-materials.bin','rb');h=struct.unpack('<4I',f.read(16));M=[struct.unpack('<6i16f',f.read(248)[:88])for _ in range(h[1])];f.close();alpha=np.array([m[0]for m in M]);ds=np.array([m[1]for m in M]);opacity=np.array([m[9]for m in M]);mi0=next(i for i,x in enumerate(info['materialNames'])if x=='aki-tada:MAT_HTB_Glass')
ids=np.flatnonzero(F['mi']==mi0);T=G[ids,:9].reshape(-1,3,3).astype(float);V,I=np.unique(np.rint(T.reshape(-1,3)/1e-5).astype('i8'),axis=0,return_inverse=True);I=I.reshape(-1,3);edge=collections.defaultdict(list);P=list(range(len(I)))
def find(i):
 while P[i]!=i:P[i]=P[P[i]];i=P[i]
 return i
def union(a,b):
 a=find(a);b=find(b)
 if a!=b:P[b]=a
for j,tri in enumerate(I):
 for a,b in [(tri[0],tri[1]),(tri[1],tri[2]),(tri[2],tri[0])]:
  e=tuple(sorted((int(a),int(b))))
  for k in edge[e]:union(j,k)
  edge[e].append(j)
comps=collections.defaultdict(list)
for j in range(len(I)):comps[find(j)].append(j)
rows=[];faceComp={}
for ci,c in enumerate(comps.values()):
 local=I[c];k=collections.Counter(tuple(sorted((int(a),int(b))))for tri in local for a,b in [(tri[0],tri[1]),(tri[1],tri[2]),(tri[2],tri[0])]);pts=V[np.unique(local)].astype(float)*1e-5;ctr=pts.mean(0);_,sv,B=np.linalg.svd(pts-ctr,full_matrices=False);ext=np.ptp((pts-ctr)@B.T,axis=0)
 row=dict(id=ci,triangles=len(c),vertices=len(pts),boundaryEdges=sum(v==1 for v in k.values()),nonManifoldEdges=sum(v>2 for v in k.values()),closedManifold=all(v==2 for v in k.values()),pcaDimensionsM=ext.tolist(),bounds=[pts.min(0).tolist(),pts.max(0).tolist()],minExtentM=float(ext.min()))
 rows.append(row)
 for i in c:faceComp[int(ids[i])]=ci
# exact authored material source
p= D/'v6-r7-prepared-day/authored/imports/architecture/aki-tada.glb';raw=p.read_bytes();nn=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+nn]);mat=next(x for x in g['materials']if x['name']=='MAT_HTB_Glass')
q=json.load(open(qa/'report.json'));photo=next(x for x in q['photos']if x['file']=='desktop-12-Tada-porch.png');im=np.asarray(Image.open(qa/photo['file']).convert('RGB'));h,w=im.shape[:2];v=photo['actualBefore'];eye=np.array(v['eye']);fw=np.array(v['fw']);fw/=np.linalg.norm(fw);rtv=np.cross(fw,[0,1,0]);rtv/=np.linalg.norm(rtv);up=np.cross(rtv,fw);tf=math.tan(math.radians(33))
lo=eye-np.array([2.,3,5]);hi=eye+np.array([12.,5,5]);sel=[];geo=[]
for off in range(0,n,32768):
 T0=G[off:min(off+32768,n),:9].reshape(-1,3,3);keep=np.all(T0.max(1)>=lo,1)&np.all(T0.min(1)<=hi,1);sel.extend((np.flatnonzero(keep)+off).tolist());geo.append(T0[keep].copy())
sel=np.asarray(sel,'i4');T0=np.concatenate(geo).astype(float);A=T0[:,0];E=T0[:,1]-A;Q=T0[:,2]-A;mi=F[sel]['mi'];samples=[]
for y in (58,80,105,130,155,180,205,230,250):
 for x in (170,190,215,240,265,290,315,340,365):
  d=fw+rtv*((2*(x+.5)/w-1)*tf*w/h)+up*((1-2*(y+.5)/h)*tf);d/=np.linalg.norm(d);c=np.cross(d,Q);det=(E*c).sum(1);ok=(abs(det)>1e-10)&((ds[mi]!=0)|(det>0));iv=np.divide(1,det,out=np.zeros_like(det),where=ok);q=eye-A;u=(q*c).sum(1)*iv;v=(np.cross(q,E)@d)*iv;t=(np.cross(q,E)*Q).sum(1)*iv;ok&=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)&(t>0)&(t<12);ix=np.flatnonzero(ok);ix=ix[np.argsort(t[ix])]
  ray=[];tr=1.
  for k in ix:
   i=int(sel[k]);m=int(mi[k]);q={'face':i,'material':info['materialNames'][m],'alphaMode':int(alpha[m]),'alphaFactor':float(opacity[m]),'distanceM':float(t[k]),'pos':(eye+d*t[k]).tolist(),'glassComponent':faceComp.get(i)}
   ray.append(q)
   if alpha[m]==2:tr*=1-opacity[m]
   if alpha[m]==0:break
   if len(ray)>=16:break
  glass=[z for z in ray if z['glassComponent'] is not None]
  samples.append(dict(pixel=[x,y],photoRGB=im[y,x].tolist(),ray=ray,glassHits=len(glass),glassComponents=sorted(set(z['glassComponent']for z in glass)),simpleBlendTransmission=float(tr)))
glassSamples=[z for z in samples if z['glassHits']];summary={'actualPhotoSHA256':hashlib.sha256((qa/photo['file']).read_bytes()).hexdigest(),'sourceInputDigest':info['inputDigest'],'sourceGLBSHA256':hashlib.sha256(raw).hexdigest(),'sourceMaterial':mat,'nativeMaterialID':mi0,'sourceGlassTriangles':len(ids),'sourceGlassComponents':len(rows),'closedComponents':sum(q['closedManifold']for q in rows),'openOrNonManifoldComponents':sum(not q['closedManifold']for q in rows),'actualSampleCount':len(samples),'glassSampleCount':len(glassSamples),'glassHitCountHistogram':dict(collections.Counter(z['glassHits']for z in glassSamples)),'actualVisibleGlassComponents':sorted(set(x for z in glassSamples for x in z['glassComponents'])),'blendTransmissionRange':[min(z['simpleBlendTransmission']for z in glassSamples),max(z['simpleBlendTransmission']for z in glassSamples)]if glassSamples else [],'actualBehindGlassFirstOpaque':dict(collections.Counter(z['ray'][-1]['material']for z in glassSamples if z['ray'][-1]['alphaMode']==0))}
rec={'scope':'Exact current R8 source model/camera rays and welded source world topology. Standard BLEND transmittance across actual physical pane intersections is a geometric/material classification, not GPU render ablation. Alpha mask sampling outside selected panes not modeled.','summary':summary,'componentProof':rows,'samples':samples}
(out/'tada-glass-proof.json').write_text(json.dumps(rec,indent=2));print(json.dumps(summary,indent=2));print('visible component topology',json.dumps([rows[i]for i in summary['actualVisibleGlassComponents']],indent=2));print('center sample',next((z for z in samples if z['pixel']==[265,155]),None))
