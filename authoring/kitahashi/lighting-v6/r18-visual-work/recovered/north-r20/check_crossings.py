import numpy as np,json,struct,gzip,collections
from pathlib import Path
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

p=Path('north-r20/north-rain-detail.glb');r=p.read_bytes();n=struct.unpack_from('<I',r,12)[0];g=json.loads(r[20:20+n]);buf=r[28+n:]
def acc(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];return np.frombuffer(buf,dtype='<f4' if a['componentType']==5126 else '<u4',count=a['count']*({'VEC3':3,'SCALAR':1}[a['type']]),offset=v['byteOffset']).reshape(-1,3)
A=[];mat=[]
for p in g['meshes'][0]['primitives']:
 t=acc(p['attributes']['POSITION'])[acc(p['indices'])];A.append(t);mat.extend([p['material']]*len(t))
A=np.concatenate(A).astype(float);lo=A.min((0,1))-.001;hi=A.max((0,1))+.001
# full physically packed source includes the native exclusion mask, all placed models and static edge geometry
source=np.memmap('r19-bake/night/mixed.f32','<f4','r').reshape(-1,12)
B=[];idx=[]
for start in range(0,len(source),100000):
 t=np.array(source[start:start+100000,:9]).reshape(-1,3,3);k=np.where(((t.min(1)<=hi)&(t.max(1)>=lo)).all(1))[0]
 if len(k):B.append(t[k]);idx.extend((k+start).tolist())
B=np.concatenate(B).astype(float);idx=np.array(idx);mn=B.min(1);mx=B.max(1);out=[]
for j,a in enumerate(A):
 k=np.where(((mn<=a.max(0)+1e-7)&(mx>=a.min(0)-1e-7)).all(1))[0]
 if not len(k):continue
 by={}
 for i,p in segment_triangles(a,B[k])+segment_triangles_reverse(a,B[k]):by.setdefault(i,[]).append(p)
 for i,pts in by.items():
  if len(pts)<2:continue
  t=np.array(pts);length=float(np.linalg.norm(t[:,None]-t[None,:],axis=2).max())
  if length<.0005:continue
  p=t.mean(0);out.append({'newTri':j,'material':mat[j],'sourcePackedTri':int(idx[k[i]]),'lengthM':length,'center':p.tolist()})
out.sort(key=lambda x:-x['lengthM']);print('source triangles in AABB',len(B),'strict crossing pairs',len(out));print(json.dumps(out[:15],indent=2));Path('north-r20/source-crossings.json').write_text(json.dumps({'sourceCaptureInputDigest':json.load(open('r19-bake/night/capture-input.json'))['inputDigest'],'candidateTriangles':len(A),'sourceCandidates':len(B),'strictPairs':out,'scope':'strict noncoplanar intersections, require physical contact classification; not visual acceptance'},indent=2))
