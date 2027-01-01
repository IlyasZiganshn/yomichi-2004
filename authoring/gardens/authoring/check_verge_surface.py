"""Reject all plant faces under an actual hard raised structure/cutting surface; buried bases allowed."""
from pathlib import Path
import json,numpy as np,collections,math
from rail_verge_ground import TR,NAMES,NOR,A,U,V,DEN,LO,HI
P=Path(__file__).resolve().parent.parent;d=json.load(open(P/'rail-verges.json'))
cats=np.array([1 if s.startswith('Far land') else 2 if s.startswith('Higashi soil') else 3 for s in NAMES])
bins=collections.defaultdict(list)
for i,(lo,hi) in enumerate(zip(LO,HI)):
 x0,z0=np.floor(lo/4).astype(int);x1,z1=np.floor(hi/4).astype(int)
 for x in range(x0,x1+1):
  for z in range(z0,z1+1):bins[x,z].append(i)
pts=np.array([q[0]for q in d['geo']]);xyz=pts.reshape(-1,3);names=np.repeat([q[3]for q in d['geo']],4)
p=xyz[:,[0,2]];cells=np.floor(p/4).astype(int);top=np.full(len(xyz),-999.,float);ty=np.full(len(xyz),-1,int)
key=cells[:,0]*100000+cells[:,1];ids=np.argsort(key);keys=key[ids];first=np.r_[0,1+np.where(np.diff(keys)!=0)[0],len(keys)]
for i,j in zip(first,first[1:]):
 ii=ids[i:j];xx,zz=cells[ii[0]];cand=np.array(bins[(xx,zz)],int)
 if not len(cand):continue
 xy=p[ii];dx=xy[:,None,0]-A[cand,0];dz=xy[:,None,1]-A[cand,2]
 a=(dx*V[cand,2]-dz*V[cand,0])/DEN[cand];b=(U[cand,0]*dz-U[cand,2]*dx)/DEN[cand];ok=(a>=-.00001)&(b>=-.00001)&(a+b<=1.00001)
 h=np.where(ok,A[cand,1]+a*U[cand,1]+b*V[cand,1],-999.);jj=np.argmax(h,axis=1);top[ii]=h[np.arange(len(ii)),jj];ty[ii]=cand[jj]
bel=top-xyz[:,1];idx=np.where((ty>=0)&(bel>.095))[0]
# Surface-aware categories: branches buried deep, long blades under slope, or inside masonry.
hard=np.array([i for i in idx if cats[ty[i]]==3],int)
soft=np.array([i for i in idx if cats[ty[i]] in (1,2)],int)
print('UNDER SOURCE HARD STRUCTURES',len(hard),collections.Counter(names[hard]).most_common(12));print('UNDER SOURCE NATURAL SOIL >9.5cm',len(soft),collections.Counter(names[soft]).most_common(12))
if len(hard):print([(names[i],NAMES[ty[i]],xyz[i].round(3).tolist(),float(bel[i]))for i in hard[:15]])
if len(soft):print([(names[i],NAMES[ty[i]],xyz[i].round(3).tolist(),float(bel[i]))for i in soft[:12]])
