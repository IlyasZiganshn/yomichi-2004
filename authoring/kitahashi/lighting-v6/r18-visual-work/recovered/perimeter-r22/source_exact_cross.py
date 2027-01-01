import numpy as np,json,struct,collections,math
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

p=Path('perimeter-r22/residential-parcel-edges.glb');r=p.read_bytes();n=struct.unpack_from('<I',r,12)[0];g=json.loads(r[20:20+n]);buf=r[28+n:]
def acc(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];return np.frombuffer(buf,dtype='<f4' if a['componentType']==5126 else '<u4',count=a['count']*({'VEC3':3,'SCALAR':1}[a['type']]),offset=v['byteOffset']).reshape(-1,3)
A=[];mat=[]
for p in g['meshes'][0]['primitives']:
 t=acc(p['attributes']['POSITION'])[acc(p['indices'])];A.append(t);mat.extend([p['material']]*len(t))
A=np.concatenate(A).astype(float);lo=A.min((0,1))-.001;hi=A.max((0,1))+.001
source=np.memmap('r20-bake/night/mixed.f32','<f4','r').reshape(-1,12);B=[];idx=[]
# Source physical capture includes exact visible native+placed+edge mesh.
move=json.load(open("south-r20/shrub-relocation.json"));s0,s1=move["sourceTriangleRange"];delta=np.array(move["delta"]);
for start in range(0,len(source),100000):
 t=np.array(source[start:start+100000,:9]).reshape(-1,3,3);a0=max(0,s0-start);a1=min(len(t),s1-start);
 if a0<a1:t[a0:a1]+=delta
 k=np.where(((t.min(1)<=hi)&(t.max(1)>=lo)).all(1))[0]
 if len(k):B.append(t[k]);idx.extend((k+start).tolist())
B=np.concatenate(B).astype(float);idx=np.array(idx);mn=B.min(1);mx=B.max(1);cells=collections.defaultdict(list);step=.5
for k,t in enumerate(B):
 lo=np.floor(mn[k,[0,2]]/step).astype(int);hi=np.floor(mx[k,[0,2]]/step).astype(int)
 for x in range(lo[0],hi[0]+1):
  for z in range(lo[1],hi[1]+1):cells[x,z].append(k)
out=[];tested=0
for j,a in enumerate(A):
 ll=a.min(0);hh=a.max(0);lo=np.floor(ll[[0,2]]/step).astype(int);hi=np.floor(hh[[0,2]]/step).astype(int);s=set()
 for x in range(lo[0],hi[0]+1):
  for z in range(lo[1],hi[1]+1):s.update(cells.get((x,z),[]))
 k=np.array(sorted(s),int)
 if not len(k):continue
 k=k[((mn[k]<=hh+1e-7)&(mx[k]>=ll-1e-7)).all(1)]
 if not len(k):continue
 tested+=len(k);by={}
 for i,p in segment_triangles(a,B[k])+segment_triangles_reverse(a,B[k]):by.setdefault(i,[]).append(p)
 na=np.cross(a[1]-a[0],a[2]-a[0]);nay=abs(na[1])/np.linalg.norm(na)
 for i,pts in by.items():
  if len(pts)<2:continue
  t=np.array(pts);length=float(np.linalg.norm(t[:,None]-t[None,:],axis=2).max())
  if length<.0005:continue
  q=B[k[i]];nb=np.cross(q[1]-q[0],q[2]-q[0]);nby=abs(nb[1])/max(np.linalg.norm(nb),1e-12)
  out.append({'newTri':j,'material':mat[j],'newSurface':'top'if nay>.75 else 'return','sourcePackedTri':int(idx[k[i]]),'sourceUpNormal':float(nby),'lengthM':length,'center':t.mean(0).tolist()})
out.sort(key=lambda x:-x['lengthM']);count=collections.Counter((x['newSurface'],'source-ground'if x['sourceUpNormal']>.7 else 'source-vertical')for x in out);report={'sourceCaptureInputDigest':json.load(open('r20-bake/night/capture-input.json'))['inputDigest'],'candidateTriangles':len(A),'sourceCandidates':len(B),'broadPairs':tested,'strictPairs':out,'counts':[(list(k),v)for k,v in count.items()],'scope':'strict source intersection; only buried low side-return/source-ground contact expected; top or vertical collision requires correction before release.'};print({k:v for k,v in report.items()if k!='strictPairs'});print('top examples',[x for x in out if x['newSurface']=='top'][:5]);Path('perimeter-r22/source-crossings.json').write_text(json.dumps(report,indent=2))
