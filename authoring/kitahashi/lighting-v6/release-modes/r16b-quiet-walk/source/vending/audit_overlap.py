import numpy as np,json
from collections import Counter
def area2(a,b):return a[0]*b[1]-a[1]*b[0]
def cliparea(a,b):
 if area2(b[1]-b[0],b[2]-b[0])<0:b=b[[0,2,1]]
 out=list(a)
 for i in range(3):
  c=b[i];d=b[(i+1)%3]-c;old=out;out=[]
  if not old:return 0.
  p=old[-1];v=area2(d,p-c)
  for q in old:
   w=area2(d,q-c)
   if (v>=-1e-10)!=(w>=-1e-10):
    out.append(p+(q-p)*(v/(v-w)))
   if w>=-1e-10:out.append(q)
   p=q;v=w
 if len(out)<3:return 0.
 return abs(sum(area2(out[i],out[(i+1)%len(out)]) for i in range(len(out))))*.5
def overlap(a,m):
 p=a[:,:,:3].astype('float64');n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]
 dom=np.argmax(abs(n),axis=1);n*=np.sign(n[np.arange(len(n)),dom])[:,None]
 d=np.einsum('ij,ij->i',n,p[:,0]);keys=np.round(np.column_stack((n*10000,d*2000))).astype('int32')
 ids=np.lexsort(keys.T[::-1]);ks=keys[ids];splits=np.r_[0,np.nonzero(np.any(np.diff(ks,axis=0)!=0,axis=1))[0]+1,len(ks)]
 pairs=[];counts=Counter();checks=0;same=[]
 for lo,hi in zip(splits[:-1],splits[1:]):
  if hi-lo<2:continue
  idx=ids[lo:hi];axes=[k for k in range(3) if k!=dom[idx[0]]];q=p[idx][:,:,axes].copy();mn=q.min(1);mx=q.max(1)
  seq=np.argsort(mn[:,0]);active=[]
  for i in seq:
   active=[j for j in active if mx[j,0]>mn[i,0]+.0005]
   for j in active:
    if mx[i,1]<=mn[j,1]+.0005 or mx[j,1]<=mn[i,1]+.0005:continue
    I,J=idx[i],idx[j];checks+=1
    if np.max(abs((p[J]-p[I,0])@n[I]))>.0006:continue
    area=cliparea(q[i],q[j])
    if area>2e-6:
     mat=(int(m[I]),int(m[J]));counts[tuple(sorted(mat))]+=1
     pair=(float(area),int(I),int(J),mat,[float(x) for x in p[I].mean(0)])
     pairs.append(pair)
     if np.dot(a[I,0,3:6],a[J,0,3:6])>.99:same.append(pair)
   active.append(i)
 return {'checks':checks,'pairs':len(pairs),'sameFacePairs':len(same),'sameFaceLargest':sorted(same,reverse=True)[:20],'pairMaterials':{str(k):v for k,v in counts.items()},'largest':sorted(pairs,reverse=True)[:15]}

q=np.load('geometry-audit.npz');r=overlap(q['triangles'],q['materialIndices'])
print(json.dumps(r,indent=2));open('overlap.json','w').write(json.dumps(r,indent=2))
