"""Fold exact authored same-material metric chart across actual missing UV edge strips."""
from pathlib import Path
import argparse,struct,json,hashlib,math, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
P=argparse.ArgumentParser();P.add_argument('input',type=Path);P.add_argument('out',type=Path);a=P.parse_args()
D=a.input;O=a.out;O.mkdir(parents=True,exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest()
TARGET={'architecture/flowers.glb':('4dd7b2ebb119fd73109264d145358c4188439d392ac83e042c085b526a4432f1',1),'architecture/kyomanga.glb':('7a568993c3595f7aea1b0025341e04d1c363118277e1983d1b1343f8a0eba60e',4)}
DT={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'};DIM={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def read(p):
 raw=p.read_bytes();n=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+n]);blen,typ=struct.unpack_from('<II',raw,20+n);assert typ==0x004e4942;return raw,j,bytearray(raw[28+n:28+n+blen])
def ac(j,b,i):
 q=j['accessors'][i];v=j['bufferViews'][q['bufferView']];dt=np.dtype(DT[q['componentType']]);d=DIM[q['type']];assert not q.get('sparse')and v['buffer']==0
 return np.ndarray((q['count'],d),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+q.get('byteOffset',0),strides=(v.get('byteStride',d*dt.itemsize),dt.itemsize)).copy()
def pack(j,b):
 b.extend(b'\0'*(-len(b)%4));j['buffers'][0]['byteLength']=len(b);s=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode();s+=b' '*((-len(s))%4)
 return struct.pack('<4s4I',b'glTF',2,28+len(s)+len(b),len(s),0x4e4f534a)+s+struct.pack('<2I',len(b),0x004e4942)+b
def append(j,b,i,z,target,comp=None):
 q=dict(j['accessors'][i]);q['componentType']=q['componentType'] if comp is None else comp;z=np.ascontiguousarray(z,dtype=np.dtype(DT[q['componentType']]))
 b.extend(b'\0'*(-len(b)%4));off=len(b);bb=z.tobytes();b.extend(bb)
 q['bufferView']=len(j['bufferViews']);j['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(bb),'target':target});q.pop('byteOffset',None);q['count']=len(z)
 if 'min'in q:q['min']=z.min(0).tolist()
 if 'max'in q:q['max']=z.max(0).tolist()
 j['accessors'].append(q);return len(j['accessors'])-1
def area2(z):
 u=z[:,1]-z[:,0];v=z[:,2]-z[:,0];return abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])/2
def split_proof(j,b,oj,ob,p,orig,bad,origuv):
 ats=orig['attributes'];P0=ac(oj,ob,ats['POSITION']);I=ac(oj,ob,orig['indices']).reshape(-1,3).astype('i8');ix=np.flatnonzero(bad);uvid=origuv.reshape(-1,2);rowskey=np.empty(len(uvid),dtype=[('id','<i8'),('u','<f4'),('v','<f4')]);rowskey['id']=I[ix].ravel();rowskey['u']=uvid[:,0];rowskey['v']=uvid[:,1];unique,inverse=np.unique(rowskey,return_inverse=True);newI=I.copy();newI[ix]=inverse.reshape(-1,3)+len(P0);ref=np.unique(newI);remap=np.full(len(P0)+len(unique),-1,dtype='i8');remap[ref]=np.arange(len(ref));newI=remap[newI];atnew={}
 for name,aid in ats.items():
  V=ac(oj,ob,aid);extra=np.column_stack([unique['u'],unique['v']])if name=='TEXCOORD_0'else V[unique['id']];Vnew=np.concatenate([V,extra])[ref];atnew[name]=append(j,b,aid,Vnew,34962)
  if name!='TEXCOORD_0':assert np.array_equal(Vnew[newI],V[I])
  else:assert np.array_equal(Vnew[newI][~bad],V[I][~bad]) and np.array_equal(Vnew[newI][bad],origuv)
 p['attributes']=atnew;p['indices']=append(j,b,orig['indices'],newI.reshape(-1,1),34963,5123 if len(ref)<65535 else 5125)
 return {'sourceVertexCount':len(P0),'newVertexCount':len(ref),'newSplitVertices':len(unique)}

# Physical unfold: actual adjacent valid material chart gradients in metres,
# rotate each planar bad patch onto source plane about real shared edge. This
# preserves source seam coordinate where two faces meet and texel density.
from scipy.spatial.transform import Rotation
rows=[]
for rel,(expected,pi) in TARGET.items():
 raw,j,b=read(D/rel);assert sha(raw)==expected,(rel,sha(raw));oj=json.loads(json.dumps(j));ob=b.copy();p=j['meshes'][0]['primitives'][pi];orig=oj['meshes'][0]['primitives'][pi];at=orig['attributes'];assert 'TANGENT'not in at and 'TEXCOORD_1'not in at
 P0=ac(oj,ob,at['POSITION']).astype('f8');U0=ac(oj,ob,at['TEXCOORD_0']).astype('f8');I=ac(oj,ob,orig['indices']).reshape(-1,3).astype('i8');T=P0[I];U=U0[I];c=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);A=np.linalg.norm(c,axis=1)/2;N=c/np.maximum(2*A[:,None],1e-20);UA=area2(U);bad=(UA<=1e-12)&(A>1e-10);good=(UA>1e-10)&(A>1e-8);ii=np.flatnonzero(bad);gg=np.flatnonzero(good);center=T.mean(1);old=U[ii];fix=old.copy()
 mat=j['materials'][p['material']];sam=j['samplers'][j['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']].get('sampler',0)];assert sam.get('wrapS',10497)==10497 and sam.get('wrapT',10497)==10497
 # Weld geometry only for adjacency. Separate coplanar bad patches by common
 # actual edge and normal rather than indiscriminately joining an entire box.
 _,weld=np.unique(np.round(P0,5),axis=0,return_inverse=True);wi=weld[I];edges={}
 for i in range(len(I)):
  for k in range(3):edges.setdefault(tuple(sorted((int(wi[i,k]),int(wi[i,(k+1)%3])))),[]).append(i)
 parents={int(i):int(i)for i in ii}
 def find(i):
  while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
  return i
 for edge,ts in edges.items():
  for i in ts:
   if i not in parents:continue
   for z in ts:
    if z not in parents or i==z:continue
    if np.dot(N[i],N[z])>.9995 and abs(np.dot(N[i],center[z]-center[i]))<1e-4:parents[find(i)]=find(z)
 patches={}
 for i in ii:patches.setdefault(find(int(i)),[]).append(int(i))
 index={v:k for k,v in enumerate(ii)};recs=[]
 for faceids in patches.values():
  f=np.asarray(faceids,int);nf=N[f].mean(0);nf/=np.linalg.norm(nf);pts=T[f];cg=pts.mean((0,1));refs={}
  for i in f:
   for k in range(3):
    e=tuple(sorted((int(wi[i,k]),int(wi[i,(k+1)%3]))))
    for z in edges[e]:
     if good[z]:refs[z]=(int(i),k,float(np.linalg.norm(T[i,k]-T[i,(k+1)%3])))
  if refs:
   # Exact longest common seam is strongest source witness, then closest
   # actual physical chart center. Choice deterministic.
   g=max(refs,key=lambda x:(refs[x][2],-float(np.linalg.norm(center[x]-cg)),-x));fi,k,shared=refs[g];anchor=(T[fi,k]+T[fi,(k+1)%3])/2;edge=T[fi,(k+1)%3]-T[fi,k];edge/=np.linalg.norm(edge);seam=True
  else:
   # Nearest valid source chart on physically nearest plane, not arbitrary atlas.
   dis=np.abs(np.sum(N[gg]*(cg-center[gg]),axis=1));dist=np.linalg.norm(center[gg]-cg,axis=1);g=int(gg[np.argmin(dis+.2*dist)]);anchor=cg-np.dot(cg-center[g],N[g])*N[g];edge=None;shared=0.;seam=False
  ng=N[g].copy()
  if np.dot(ng,nf)<0:ng=-ng
  rotaxis=np.cross(nf,ng);cs=float(np.clip(np.dot(nf,ng),-1,1));sn=float(np.linalg.norm(rotaxis))
  if sn<1e-9:R=np.eye(3)
  else:R=Rotation.from_rotvec((rotaxis/sn)*math.atan2(sn,cs)).as_matrix()
  # Reference affine map from actual physical metre tangent to authored UV.
  E=T[g,1:]-T[g,0];Q=U[g,1:]-U[g,0];G=E.T@np.linalg.inv(E@E.T)@Q
  moved=(pts-anchor)@R.T+anchor;out=(moved-T[g,0])@G+U[g,0]
  # Every original adjacent seam point stays at its exact source coordinate
  # where rotation about the physical fold is applicable.
  assert np.all(area2(out)>1e-11),(rel,faceids,area2(out))
  for k,i in enumerate(f):fix[index[int(i)]]=out[k]
  recs.append({'repairedFaces':faceids,'adjacentValidSourceFace':int(g),'actualSharedEdge':seam,'sharedEdgeM':shared,'sourceGradientUvPerM':np.linalg.norm(G,axis=0).tolist(),'foldAngleRad':float(math.atan2(sn,cs))})
 fix=fix.astype('f4');assert np.all(area2(fix.astype('f8'))>1e-12);cnt=split_proof(j,b,oj,ob,p,orig,bad,fix)
 for k in ('materials','textures','images','nodes','samplers','scenes'):assert j[k]==oj[k]
 assert b[:len(ob)]==ob
 for pi0,p0 in enumerate(j['meshes'][0]['primitives']):
  if pi0!=pi:assert p0==oj['meshes'][0]['primitives'][pi0]
 new=pack(j,b);dst=O/rel;dst.parent.mkdir(exist_ok=True,parents=True);dst.write_bytes(new)
 rep={'path':rel,'inputSha256':expected,'outputSha256':sha(new),'repairedPrimitive':pi,'repairedFaces':len(ii),'sourceAreaM2':float(A[bad].sum()),'newMinUVArea':float(area2(fix.astype('f8')).min()),'actualSharedEdgePatches':sum(x['actualSharedEdge']for x in recs),'patchCount':len(recs),'allPositionNormalAndFaceOrderExact':True,'unaffectedUvAndSourceImagesMaterialsExact':True,'patches':recs,**cnt};rows.append(rep);print(rel,{k:v for k,v in rep.items()if k!='patches'},flush=True)
(O/'folded-edge-uv-receipt.json').write_text(json.dumps(rows,indent=2))
