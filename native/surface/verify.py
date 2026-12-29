"""Measure irradiance discontinuity across physically identical coplanar shared edges, comparing old one-sample-per-face with calibrated spatial receiver. No screenshots or fabricated subjective grades."""
from pathlib import Path
import numpy as np,struct,sys,json,collections
B,Q,O=map(Path,sys.argv[1:4]);b=np.fromfile(B/'bake-input.f32','<f4').reshape(-1,12)[:,:9].reshape(-1,3,3);raw=(O/'field.raw').read_bytes();m,n,k,s=struct.unpack_from('<4I',raw);ids=np.frombuffer(raw,'<u4',k,16);v=np.frombuffer(raw,'<f4',-1,16+4*k).reshape(k,s,s,3);li=np.fromfile(Q/'light.f32','<f4').reshape(-1,6)[:,:3];tri=b[ids];N=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);N/=np.linalg.norm(N,axis=1)[:,None];ed=collections.defaultdict(list)
for i,t in enumerate(tri):
 for a,c in [(0,1),(1,2),(2,0)]:
  ka=tuple(t[a].tolist());kc=tuple(t[c].tolist())
  if ka>kc:ka,kc=kc,ka;a,c=c,a
  ed[ka,kc].append((i,a,c))
L=np.array([.2126,.7152,.0722]);U=np.array([[0,0],[1,0],[0,1.]])
def sample(i,a,b,t):
 u,w=(s-1)*(U[a]*(1-t)+U[b]*t);x,y=int(u),int(w);f,g=u-x,w-y;xx,yy=min(s-1,x+1),min(s-1,y+1);A=v[i];return ((A[y,x]*(1-f)+A[y,xx]*f)*(1-g)+(A[yy,x]*(1-f)+A[yy,xx]*f)*g)@L
vals=collections.defaultdict(list)
for e,q in ed.items():
 if len(q)!=2:continue
 (i,a,c),(j,f,h)=q
 if N[i]@N[j]<.9999:continue
 center=(np.array(e[0])+np.array(e[1]))*.5;shop= -21<center[0]<-14 and -64<center[2]<-55 and center[1]<5.3
 v1,v2=li[ids[i]]@L,li[ids[j]]@L
 for t in [.2,.4,.6,.8]:
  w1,w2=sample(i,a,c,t),sample(j,f,h,t);q0=np.array([2*abs(w1-w2)/max(.015,w1+w2),2*abs(v1-v2)/max(.015,v1+v2)])
  vals['quarter'].append(q0)
  if shop:vals['repairShop'].append(q0)
res={}
for name,a in vals.items():
 r=np.array(a);res[name]={'samplePairs':len(r),'medianRelativeDiscontinuityBefore':float(np.median(r[:,1])),'medianRelativeDiscontinuityAfter':float(np.median(r[:,0])),'p90Before':float(np.quantile(r[:,1],.90)),'p90After':float(np.quantile(r[:,0],.90)),'mismatchAbove25pctBefore':int((r[:,1]>.25).sum()),'mismatchAbove25pctAfter':int((r[:,0]>.25).sum())}
(O/'shared-edges.json').write_text(json.dumps(res,indent=2));print(res)
