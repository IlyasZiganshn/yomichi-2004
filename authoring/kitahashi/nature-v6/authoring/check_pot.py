"""Measure source soil decimation against actual original height mesh, in metres; do not infer geometry from its texture."""
from pathlib import Path
from collections import defaultdict
import json,sys,numpy as np
from adapt import load,extract,P,D
t=extract(load(D/'potted_plant_02/potted_plant_02_1k.gltf'),lambda n,m:'dirt'in n.lower());r=extract(load(P/'source/pot-soil-reduced.glb'));old=np.concatenate([x['POSITION'][ids].reshape(-1,3,3)for x,ids,*_ in t]);new=np.concatenate([x['POSITION'][ids].reshape(-1,3,3)for x,ids,*_ in r])
def sampler(T):
 a=T[:,0];b=T[:,1]-a;c=T[:,2]-a;mn=T.min(1)[:,[0,2]];mx=T.max(1)[:,[0,2]];origin=mn.min(0)-.001;cell=.006;lo=np.floor((mn-origin)/cell).astype(int);hi=np.floor((mx-origin)/cell).astype(int);idx=defaultdict(list)
 for i,((x,z),(u,v))in enumerate(zip(lo,hi)):
  for j in range(x,u+1):
   for k in range(z,v+1):idx[(j,k)].append(i)
 def hit(P):
  target=((P[:,[0,2]]-origin)/cell).astype(int);groups=defaultdict(list)
  for i,x in enumerate(target):groups[tuple(x)].append(i)
  val=np.full(len(P),np.nan)
  for site,q in groups.items():
   ks=idx.get(site,[]); 
   if not ks:continue
   A=a[ks];B=b[ks];C=c[ks];den=B[:,0]*C[:,2]-B[:,2]*C[:,0];den=np.where(abs(den)>1e-12,den,np.nan)
   X=P[q,0,None]-A[None,:,0];Z=P[q,2,None]-A[None,:,2];u=(X*C[:,2]-Z*C[:,0])/den;v=(B[:,0]*Z-B[:,2]*X)/den;good=(u>=-1e-5)&(v>=-1e-5)&(u+v<=1+1e-5);y=A[:,1]+B[:,1]*u+C[:,1]*v;y[~good]=np.nan;d=np.abs(y-P[q,1,None]);best=np.argmin(np.where(np.isfinite(d),d,np.inf),axis=1);rows=np.arange(len(q));valid=np.isfinite(y[rows,best]);val[np.array(q)[valid]]=y[rows,best][valid]
  return val
 return hit
out=[]
for A,B,label in [(old,new,'original->reduced'),(new,old,'reduced->original')]:
 p=A.mean(1);h=sampler(B)(p);good=np.isfinite(h);err=np.abs(h[good]-p[:,1][good]);out.append(dict(direction=label,sourceSamples=len(p),coverage=float(good.mean()),medianM=float(np.median(err)),p95M=float(np.quantile(err,.95)),p99M=float(np.quantile(err,.99)),maxM=float(err.max())))
passed=min(x['coverage']for x in out)>.98 and max(x['p99M']for x in out)<.002 and max(x['maxM']for x in out)<.008;print(out,passed);(P/'QA/pot-soil-rejected-reduction.json').write_text(json.dumps({'originalFaces':len(old),'newFaces':len(new),'measurement':out,'accepted':passed,'decision':'Retain full real source soil, not this rejected reduced shape'},indent=2))
