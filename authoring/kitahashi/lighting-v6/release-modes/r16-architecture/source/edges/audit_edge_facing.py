import gzip,struct,json,hashlib,numpy as np
from pathlib import Path
from collections import Counter
raw=gzip.open('edge-scene.bin.gz').read();old=gzip.open('../r16-base/edge-scene.bin.gz').read()
magic,N,st,O=struct.unpack_from('<4sIII',raw);v=np.frombuffer(raw,dtype='<f4',offset=16).reshape(-1,3,16)
r=json.load(open('edge-layout.json'))['r16'];start,end=r['originalHouseRangeTriangles'];s=start;t=O//3
A=v[start:start+r['newOpaqueHouseTriangles']];G=v[t:]
B=np.concatenate([A,G]);P=B[:,:,:3].astype('float64');uv=B[:,:,6:8].astype('float64')
areas=np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1)*.5
uvarea=np.abs(np.cross(uv[:,1]-uv[:,0],uv[:,2]-uv[:,0]))*.5
norm=np.linalg.norm(B[:,:,3:6],axis=2)
assert raw[16:16+start*3*64]==old[12:12+start*3*64]
assert raw[16+(start+len(A))*3*64:16+O*64]==old[12+end*3*64:]
# exact triangle geometric duplicates, order/winding-free within new geometry
order=np.lexsort((P[:,:,2],P[:,:,1],P[:,:,0]),axis=1)
canonical=np.take_along_axis(P,order[:,:,None],axis=1).astype('<f4').copy()
u=np.unique(canonical.reshape(len(B),9).view('V36').ravel())
assert np.isfinite(B).all()
print('geometry',len(B),'areas min',areas.min(),'uv min',uvarea.min(),'normal maxerror',abs(norm-1).max(),'duplicates',len(B)-len(u),flush=True)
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
def overlap(a):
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
     mat=(int(a[I,0,11]),int(a[J,0,11]));counts[tuple(sorted(mat))]+=1
     pair=(float(area),int(I),int(J),mat,[float(x) for x in p[I].mean(0)])
     pairs.append(pair)
     if np.dot(a[I,0,3:6],a[J,0,3:6])>.99:same.append(pair)
   active.append(i)
 return {'checks':checks,'pairs':len(pairs),'sameFacePairs':len(same),'sameFaceLargest':sorted(same,reverse=True)[:20],'pairMaterials':{str(k):v for k,v in counts.items()},'largest':sorted(pairs,reverse=True)[:15]}
report=[]
s=0;g=0
for h in r['reconstructedHouses']:
 o=h['opaqueTriangles'];k=h['glassTriangles'];arr=np.concatenate((A[s:s+o],G[g:g+k]));s+=o;g+=k
 q=overlap(arr);q.update({'id':h['id'],'name':h['name'],'parts':h['parts'],'openingCountPerFacade':h['openingCountPerFacade'],'opaqueTriangles':o,'glassTriangles':k})
 report.append(q);print(h['id'],'overlap',q['pairs'],'largest',q['sameFacePairs'],q['sameFaceLargest'][:1],flush=True)
stats={'newTriangles':len(B),'exactTrianglesDuplicates':len(B)-len(u),'degenerate3D':int(sum(areas<1e-8)),'degenerateUV':int(sum(uvarea<1e-8)),'minArea':float(areas.min()),'minUVArea':float(uvarea.min()),'maximumNormalUnitError':float(abs(norm-1).max()),'oldPrefixAndSuffixExact':True,'method':'Within each house all nearly same-plane triangle pairs, quantized n 1e-4, d 0.5mm; 0.5mm AABB margins, exact 2D convex clipping >2mm². Intentional hidden carpentry contacts require review. Does not assert whole-world no overlap.','perHouse':report}
Path('edge-audit-facing.json').write_text(json.dumps(stats,indent=2));print('complete',sum(q['pairs'] for q in report),flush=True)
