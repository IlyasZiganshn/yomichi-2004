from cross_owner import *
from collections import Counter
def accessor(d,b,a):
 v=d['accessors'][a];w=d['bufferViews'][v['bufferView']];t={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2',5120:'i1'}[v['componentType']];size={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[v['type']];off=w.get('byteOffset',0)+v.get('byteOffset',0);stride=w.get('byteStride',np.dtype(t).itemsize*size)
 return np.ndarray((v['count'],size),dtype=t,buffer=b,offset=off,strides=(stride,np.dtype(t).itemsize))
def triangles(idx,lo,hi):
 i=instances[idx];d,b=read(i['model']);m=imatrix(i);T=[];M=[]
 for l,p in walk(d):
  a=d['accessors'][p['attributes']['POSITION']];c=transform(corners(a['min'],a['max']),m@l)
  if np.any(c.min(0)>hi+.0001) or np.any(c.max(0)<lo-.0001):continue
  pos=transform(accessor(d,b,p['attributes']['POSITION']),m@l)
  ix=accessor(d,b,p['indices']).reshape(-1,3) if 'indices' in p else np.arange(len(pos)).reshape(-1,3)
  t=pos[ix];w=(t.min(1)<hi+.0001).all(1)&(t.max(1)>lo-.0001).all(1)
  t=t[w];mat=d['materials'][p['material']] if p.get('material',-1)>=0 else {};label=mat.get('name','?')
  if mat.get('alphaMode') in ('MASK','BLEND'):label+=' ['+mat['alphaMode']+']'
  if len(t):T.append(t);M.extend([label]*len(t))
 return np.concatenate(T) if T else np.zeros((0,3,3)),np.array(M)
def cross(a,b):return np.cross(a,b)
def segment_triangles(a,B): # 3 directed edges a vs each B using signed plane and barycentric intersection
 E=np.roll(a,-1,axis=0)-a;u=B[:,1]-B[:,0];v=B[:,2]-B[:,0]
 n=np.cross(u,v);n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-12)
 V0=B[:,0]
 allpts=[]
 for p,e in zip(a,E):
  # sign crossing with strict epsilon, so seam touches not counted
  d0=np.einsum('ij,ij->i',p-V0,n);den=n@e;d1=d0+den
  mask=(d0*d1<0)&(abs(den)>1e-9)
  ids=np.where(mask)[0]
  if not len(ids):continue
  t=-d0[ids]/den[ids];P=p+t[:,None]*e
  q=P-V0[ids];U=u[ids];V=v[ids];uv=np.einsum('ij,ij->i',U,V);uu=np.sum(U*U,axis=1);vv=np.sum(V*V,axis=1);qu=np.sum(q*U,axis=1);qv=np.sum(q*V,axis=1);D=uu*vv-uv**2
  s=(vv*qu-uv*qv)/np.maximum(D,1e-16);r=(uu*qv-uv*qu)/np.maximum(D,1e-16)
  valid=(s>=-1e-7)&(r>=-1e-7)&(s+r<=1+1e-7)&(D>1e-15)
  for j,point in zip(ids[valid],P[valid]):allpts.append((j,point))
 return allpts
def segment_triangles_reverse(a,B): # edges B vs triangle a
 u=a[1]-a[0];v=a[2]-a[0];n=np.cross(u,v);n/=max(np.linalg.norm(n),1e-12)
 E=np.roll(B,-1,axis=1)-B;d0=(B-a[0])@n;den=E@n;d1=d0+den
 ids,edge=np.where((d0*d1<0)&(abs(den)>1e-9))
 if not len(ids):return []
 p=B[ids,edge]+(-d0[ids,edge]/den[ids,edge])[:,None]*E[ids,edge]
 q=p-a[0];uv=u@v;uu=u@u;vv=v@v;D=uu*vv-uv**2
 if D<1e-15:return []
 s=(vv*(q@u)-uv*(q@v))/D;r=(uu*(q@v)-uv*(q@u))/D
 valid=(s>=-1e-7)&(r>=-1e-7)&(s+r<=1+1e-7)
 return list(zip(ids[valid],p[valid]))
def inspect(row):
 lo,hi=np.array(row['lo']),np.array(row['hi']);A,am=triangles(row['a'],lo,hi);B,bm=triangles(row['b'],lo,hi);mn=B.min(1) if len(B) else np.empty((0,3));mx=B.max(1) if len(B) else np.empty((0,3));pairs=[];counts=Counter()
 for j,a in enumerate(A):
  ll=a.min(0);hh=a.max(0);k=np.where(((mn<=hh+1e-7)&(mx>=ll-1e-7)).all(1))[0]
  if not len(k):continue
  cr=segment_triangles(a,B[k])+segment_triangles_reverse(a,B[k])
  by={}
  for b,p in cr:by.setdefault(b,[]).append(p)
  for b,pts in by.items():
   if len(pts)<2:continue
   pts=np.array(pts);length=max(np.linalg.norm(pts[:,None]-pts[None,:],axis=2).ravel())
   if length<.0005:continue
   counts[(am[j],bm[k[b]])]+=1
   pairs.append((float(length),str(am[j]),str(bm[k[b]]),pts.mean(0).tolist()))
 pairs.sort(reverse=True)
 return {**row,'triA':len(A),'triB':len(B),'strictCrossingPairs':len(pairs),'materialCounts':[(*k,v)for k,v in counts.most_common()],'largest':pairs[:20]}
if __name__=='__main__':
 rows=json.loads(Path('architect-10/cross/obb.json').read_text());out=[]
 for row in rows:
  if row['idB'].startswith(('nature-','garden-','district-road')):continue
  r=inspect(row);out.append(r);print(r['a'],r['b'],r['idA'],r['idB'],r['triA'],r['triB'],r['strictCrossingPairs'],r['largest'][:2],flush=True)
 Path('architect-10/cross/tri.json').write_text(json.dumps(out,indent=2))
