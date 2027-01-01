"""Exact projected positive-area cross-owner test of three engineered top ribbons.
No external geometry library. Double precision polygon clipping."""
import numpy as np,json,collections,math
from pathlib import Path
r=json.load(open('south-r20/junction3-grade-receipt.json'))
T=[];names=[]
for name,q in r.items():
 if not q.get('surfaceGrid'):continue
 g=np.array(q['surfaceGrid'],float);a=g[:-1,:-1];b=g[1:,:-1];c=g[1:,1:];d=g[:-1,1:];T.append(np.concatenate([np.stack([a,b,c],-2).reshape(-1,3,3),np.stack([a,c,d],-2).reshape(-1,3,3)]));names.append(name)
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def area(poly):return abs(sum(cross(a,b)for a,b in zip(poly,poly[1:]+poly[:1])))*.5 if len(poly)>2 else 0
def clip(poly,t):
 if cross(t[1]-t[0],t[2]-t[0])<0:t=t[::-1]
 for a,b in zip(t,np.roll(t,-1,axis=0)):
  if not poly:break
  e=b-a;o=[];p=poly[-1];pd=cross(e,p-a)
  for q in poly:
   qd=cross(e,q-a)
   if (qd>=-1e-10)!=(pd>=-1e-10):
    k=pd/(pd-qd);o.append(p+(q-p)*k)
   if qd>=-1e-10:o.append(q)
   p=q;pd=qd
  poly=o
 return poly
def h(t,p):
 a=t[0];u=t[1]-a;v=t[2]-a;n=np.cross(u,v);return float(a[1]-(n[0]*(p[0]-a[0])+n[2]*(p[1]-a[2]))/n[1])
def index(a,step=.35):
 z=collections.defaultdict(list)
 for k,t in enumerate(a):
  v=t[:,[0,2]];lo=np.floor(v.min(0)/step).astype(int);hi=np.floor(v.max(0)/step).astype(int)
  for x in range(lo[0],hi[0]+1):
   for y in range(lo[1],hi[1]+1):z[x,y].append(k)
 return z
result=[]
for i,A in enumerate(T):
 for j in range(i+1,len(T)):
  B=T[j];z=index(B);pairs=[];tested=0
  for ai,t in enumerate(A):
   p=t[:,[0,2]];lo=np.floor(p.min(0)/.35).astype(int);hi=np.floor(p.max(0)/.35).astype(int);c=set()
   for x in range(lo[0],hi[0]+1):
    for y in range(lo[1],hi[1]+1):c.update(z.get((x,y),[]))
   for bi in c:
    q=B[bi][:,[0,2]];tested+=1
    poly=clip(list(p),q);ar=area(poly)
    if ar>1e-8:
     diff=[h(t,x)-h(B[bi],x)for x in poly];pairs.append({'a':ai,'b':bi,'areaM2':ar,'heightDeltaRange':[min(diff),max(diff)],'centerXZ':np.mean(poly,axis=0).tolist()})
  result.append({'owners':[names[i],names[j]],'broadPairs':tested,'positiveAreaPairs':len(pairs),'totalAreaM2':sum(x['areaM2']for x in pairs),'pairs':pairs[:50]});print(result[-1]['owners'],tested,len(pairs),result[-1]['totalAreaM2'])
Path('south-r20/junction3-overlap.json').write_text(json.dumps(result,indent=2));assert all(x['positiveAreaPairs']==0 for x in result)
