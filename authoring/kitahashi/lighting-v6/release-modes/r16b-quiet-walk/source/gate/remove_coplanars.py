"""Exact new-surface coplanar union cleanup. Preserve unchanged old source
geometry; subtract overlapping area from lower priority generated face,
interpolating all original attributes. No source-bound/glass mutation."""
import sys,json,gzip,struct,hashlib,collections
from pathlib import Path
import numpy as np
sys.path.insert(0,'../commerce-r16')
from detail_inspect import read,tridata
P=Path('out');f=P/'kyoto-gate.glb.gz';raw=gzip.decompress(f.read_bytes());n=struct.unpack_from('<I',raw,12)[0];J=json.loads(raw[20:20+n]);B=bytearray(raw[28+n:]);oldB=bytes(B)
r=json.load(open(P/'receipt.json'));audit=json.load(open(P/'geometry-audit.json'))['gate'];rows={x['primitive']:x for x in r['components']};pr=J['meshes'][0]['primitives'];new=set(rows)
def pri(i,k):
 if i not in new:return (100,-i,-k)
 name=J['materials'][pr[i]['material']]['name']
 p=5 if 'plaster' in name else 7 if 'skirt' in name else 9 if 'sash' in name else 8
 return (p,-i,-k)
ts={}
for i in set([v['a'][0] for v in audit['examples']]+[v['b'][0] for v in audit['examples']]):
 _,ind,t,n,ar=tridata(J,oldB,pr[i]);ts[i]=(ind,t,n,ar)
block=collections.defaultdict(list)
for v in audit['examples']:
 a=tuple(v['a']);b=tuple(v['b'])
 # actual geometric union: keep higher priority physical finish, subtract
 # overlap from lower one. Retained original surface always highest.
 if pri(*a)>pri(*b):a,b=b,a
 if a[0] not in new:raise RuntimeError(('source mutation',a,b))
 block[a].append(b)
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def clip(poly,a,b,axes,side):
 out=[];V=b-a
 for i in range(len(poly)):
  p=poly[i];q=poly[(i+1)%len(poly)];s=cross(V,p[list(axes)]-a)*side;t=cross(V,q[list(axes)]-a)*side
  if s>=-1e-10:out.append(p)
  if (s>1e-10 and t< -1e-10)or(s< -1e-10 and t>1e-10):out.append(p+(q-p)*s/(s-t))
 z=[]
 for x in out:
  if not z or np.linalg.norm(x[:3]-z[-1][:3])>1e-7:z.append(x)
 if len(z)>1 and np.linalg.norm(z[0][:3]-z[-1][:3])<1e-7:z.pop()
 return np.asarray(z)
def area(q):
 if len(q)<3:return 0
 p=q[:,:3];return np.linalg.norm(np.sum(np.cross(p,np.roll(p,-1,axis=0)),axis=0))*.5
def diff(poly,tri,axes):
 q=tri[:,axes]
 if cross(q[1]-q[0],q[2]-q[0])<0:q=q[::-1]
 inner=poly;out=[]
 for k in range(3):
  outside=clip(inner,q[k],q[(k+1)%3],axes,-1)
  if area(outside)>1e-9:out.append(outside)
  inner=clip(inner,q[k],q[(k+1)%3],axes,1)
  if len(inner)<3:return [poly] # no positive intersection
 if area(inner)<1e-10:return [poly]
 return out
def acc(A,ct,target):
 A=np.ascontiguousarray(A);D=A.shape[-1]if A.ndim==2 else 1;B.extend(b'\0'*((-len(B))%4));off=len(B);B.extend(A.tobytes());i=len(J['bufferViews']);J['bufferViews'].append(dict(buffer=0,byteOffset=off,byteLength=A.nbytes,target=target));a=len(J['accessors']);v=dict(bufferView=i,componentType=ct,count=len(A),type={1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4'}[D]);
 if D==3:v.update(min=A.min(0).tolist(),max=A.max(0).tolist())
 J['accessors'].append(v);return a
corrected=[]
for i in sorted(set(k[0] for k in block)):
 P0=pr[i];I,T,N,Ar=ts[i];attrs=P0['attributes'];aa=np.concatenate([read(J,oldB,attrs[k])[I].astype('f8') for k in ['POSITION','NORMAL','TEXCOORD_0','TANGENT']],axis=2)
 faces=[];changed=0
 for k,q in enumerate(aa):
  bl=block.get((i,k))
  if not bl:faces.append(q);continue
  changed+=1;axis=int(np.argmax(np.abs(N[k])));axes=[x for x in range(3)if x!=axis];parts=[q]
  for b in bl:
   other=ts[b[0]][1][b[1]];parts=[v for p in parts for v in diff(p,other,axes)]
   if not parts:break
  for p in parts:
   for z in range(1,len(p)-1):
    a=p[[0,z,z+1]];A=area(a);uv=a[:,6:8];u=uv[1]-uv[0];v=uv[2]-uv[0]
    if A<1e-8 or abs(cross(u,v))<1e-9:continue
    faces.append(a)
 V=np.concatenate(faces).astype('<f4');nn=V[:,3:6];nn/=np.linalg.norm(nn,axis=1)[:,None];tg=V[:,8:11];tg-=nn*np.sum(nn*tg,axis=1)[:,None];tg/=np.linalg.norm(tg,axis=1)[:,None];V[:,11]=np.sign(V[:,11]);
 P0['attributes']={k:acc(V[:,s:t].copy(),5126,34962)for k,s,t in [('POSITION',0,3),('NORMAL',3,6),('TEXCOORD_0',6,8),('TANGENT',8,12)]}
 P0['indices']=acc(np.arange(len(V),dtype='<u4'),5125,34963)
 oldn=rows[i]['triangles'];rows[i]['triangles']=len(V)//3
 corrected.append(dict(primitive=i,affectedTriangles=changed,before=oldn,after=len(V)//3))
 B.extend(b'\0'*((-len(B))%4))
J['buffers'][0]['byteLength']=len(B);z=json.dumps(J,separators=(',',':'),ensure_ascii=False).encode();z+=b' '*((-len(z))%4)
raw=struct.pack('<4sII',b'glTF',2,12+8+len(z)+8+len(B))+struct.pack('<I4s',len(z),b'JSON')+z+struct.pack('<I4s',len(B),b'BIN\0')+B
f.write_bytes(gzip.compress(raw,compresslevel=9,mtime=0));(P/'kyoto-gate.glb').write_bytes(raw)
r.update(rawSha256=hashlib.sha256(raw).hexdigest(),gzipSha256=hashlib.sha256(f.read_bytes()).hexdigest(),gzipBytes=f.stat().st_size,rawBytes=len(raw),newTriangles=sum(J['accessors'][q['indices']]['count']//3 for q in pr),coplanarUnionCleanup=r.get('coplanarUnionCleanup',[])+corrected)
(P/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');(P/'receipts.json').write_text(json.dumps({'gate':r},indent=2)+'\n');print('cleaned',len(block),'triangles',len(corrected),'primitives',r['newTriangles'],r['rawSha256'],flush=True)
