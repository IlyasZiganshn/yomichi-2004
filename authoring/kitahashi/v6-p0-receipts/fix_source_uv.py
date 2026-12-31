"""Repair genuinely missing source charts with authored same-material chart witnesses.
Only collapsed faces are modified. Restore congruent triangle chart if geometry matches;
otherwise metric local-plane projection into a known valid source triangle's physical chart,
uniform scale only to fit its exact boundaries (no unknown atlas texels, new materials or noise).
All original face positions/normals and all noncollapsed face-corner UVs remain exact.
UV derivatives in Yomichi build the tangent basis (these specific sources have no TANGENT).
Source data from repository-locked CC-BY asset proven already collapsed upstream.
"""
from pathlib import Path
import numpy as np, struct, json, hashlib, argparse
from scipy.spatial import cKDTree
from collections import defaultdict
P=argparse.ArgumentParser();P.add_argument('input',type=Path);P.add_argument('out',type=Path);a=P.parse_args()
D=a.input;O=a.out;O.mkdir(parents=True,exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest()
TARGET={'architecture/machiya.glb':[1,5],'architecture/inn.glb':[5]}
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
 if 'min'in q:q['min']=z.min(axis=0).tolist()
 if 'max'in q:q['max']=z.max(axis=0).tolist()
 j['accessors'].append(q);return len(j['accessors'])-1
def area2(z):
 u=z[:,1]-z[:,0];v=z[:,2]-z[:,0];return abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])/2
def canon(T):
 # Vertex order by opposite-edge length gives geometric correspondence invariant
 # under tile rotation or reflection. Local 2D uses the real edge lengths/angles.
 e=np.stack([np.linalg.norm(T[:,1]-T[:,2],axis=1),np.linalg.norm(T[:,2]-T[:,0],axis=1),np.linalg.norm(T[:,0]-T[:,1],axis=1)],1)
 perm=np.argsort(e,axis=1,kind='stable');ps=np.take_along_axis(T,perm[:,:,None],1);v=ps[:,1]-ps[:,0];w=ps[:,2]-ps[:,0];l=np.linalg.norm(v,axis=1);x=np.sum(v*w,axis=1)/np.maximum(l,1e-20);y=np.linalg.norm(np.cross(v,w),axis=1)/np.maximum(l,1e-20)
 S=np.zeros((len(T),3,2),'f8');S[:,1,0]=l;S[:,2,0]=x;S[:,2,1]=y
 return np.sort(e,axis=1),perm,S
rows=[]
for rel,primids in TARGET.items():
 raw,j,b=read(D/rel);oj=json.loads(json.dumps(j));ob=b.copy();reports=[]
 for pi,p in enumerate(j['meshes'][0]['primitives']):
  if pi not in primids:continue
  orig=oj['meshes'][0]['primitives'][pi];ats=orig['attributes'];assert 'TANGENT'not in ats and 'TEXCOORD_1'not in ats and not orig.get('targets')
  P0=ac(oj,ob,ats['POSITION']);U=ac(oj,ob,ats['TEXCOORD_0']);I=ac(oj,ob,orig['indices']).reshape(-1,3).astype('i8');T=P0[I].astype('f8');z=U[I].astype('f8');c=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);A=np.linalg.norm(c,axis=1)/2;N=c/np.maximum(2*A[:,None],1e-20);U2=area2(z);bad=(U2<=1e-12)&(A>1e-10);good=(U2>1e-10)&(A>1e-9)
  ix=np.flatnonzero(bad);ok=np.flatnonzero(good);center=T.mean(1);desc,order,L=canon(T);zc=np.take_along_axis(z,order[:,:,None],1);tree=cKDTree(desc[ok]);dist,near=tree.query(desc[ix],k=min(48,len(ok)));cand=ok[near]
  # Geometry descriptor metric distance dominates. Very close shapes prefer
  # same actual surface orientation and physically closest source tile.
  delta=np.linalg.norm(center[cand]-center[ix,None,:],axis=2);nd=np.sum(N[cand]*N[ix,None,:],axis=2);normed=dist/np.maximum(np.linalg.norm(desc[ix],axis=1)[:,None],.001)
  score=normed+.002*np.minimum(delta,10)+.006*(1-nd)
  # Exact geometric counterparts get priority over nearby nonidentical triangles.
  exactCandidates=dist<=.0001;useExact=exactCandidates.any(1);score[useExact]=np.where(exactCandidates[useExact],score[useExact],1e9);choice=cand[np.arange(len(ix)),score.argmin(1)];err=np.linalg.norm(desc[ix]-desc[choice],axis=1)
  exact=err<=.0001;fixed=np.empty((len(ix),3,2),'f8');shrink=np.ones(len(ix));fixed[exact]=zc[choice[exact]]
  # Metric chart continuation for noncongruent triangles: same local actual
  # tangent axes as source face, one uniform scale (no stretching to random atlas).
  if (~exact).any():
   rr=choice[~exact];ss=ix[~exact];ref=L[rr];local=L[ss];sc=local-local.mean(1)[:,None,:];rc=ref.mean(1)
   M=np.stack([ref[:,1]-ref[:,0],ref[:,2]-ref[:,0]],axis=1);inv=np.linalg.inv(M);bary0=(sc@inv);bary=np.concatenate([-bary0.sum(2,keepdims=True),bary0],axis=2);mn=bary.min((1,2));fit=np.minimum(1.,.32/np.maximum(-mn,1e-20));shrink[~exact]=fit
   points=rc[:,None,:]+sc*fit[:,None,None];bary2=(points-ref[:,:1])@inv;weights=np.concatenate([1-bary2.sum(2,keepdims=True),bary2],axis=2);assert weights.min()>=-.00001 and weights.max()<=1.00001
   fixed[~exact]=weights@zc[rr]
  # Return to exact original corner order.
  origuv=np.empty_like(fixed);np.put_along_axis(origuv,order[ix,:,None],fixed,axis=1);origuv=origuv.astype('f4');assert np.all(area2(origuv.astype('f8'))>1e-12)
  # Use new vertices only where original missing UV requires split. Deduplicate
  # exact (source vertex id, new U, new V) tuples; retain polygon order.
  uvid=origuv.reshape(-1,2);rowskey=np.empty(len(uvid),dtype=[('id','<i8'),('u','<f4'),('v','<f4')]);rowskey['id']=I[ix].ravel();rowskey['u']=uvid[:,0];rowskey['v']=uvid[:,1];unique,inverse=np.unique(rowskey,return_inverse=True)
  oldI=I.copy();newI=I.copy();newI[ix]=inverse.reshape(-1,3)+len(P0);ref=np.unique(newI);remap=np.full(len(P0)+len(unique),-1,dtype='i8');remap[ref]=np.arange(len(ref));newI=remap[newI]
  atnew={}
  for name,aid in ats.items():
   V=ac(oj,ob,aid)
   extra=np.column_stack([unique['u'],unique['v']])if name=='TEXCOORD_0' else V[unique['id']]
   Vnew=np.concatenate([V,extra])[ref];atnew[name]=append(j,b,aid,Vnew,34962)
   if name!='TEXCOORD_0':assert np.array_equal(Vnew[newI],V[oldI])
   else:assert np.array_equal(Vnew[newI][~bad],V[oldI][~bad]) and np.array_equal(Vnew[newI][bad],origuv)
  p['attributes']=atnew;p['indices']=append(j,b,orig['indices'],newI.reshape(-1,1),34963,5123 if len(ref)<65535 else 5125)
  rep={'primitive':pi,'material':j['materials'][p['material']]['name'],'triangleCount':len(I),'repairedMissingFaces':len(ix),'surfaceAreaLocalM2':float(A[bad].sum()),'congruentGeometryChartFaces':int(exact.sum()),'metricSameMaterialChartFaces':int((~exact).sum()),'chartMetricFitScaleMin':float(shrink.min()),'chartMetricFitScaleP01':float(np.percentile(shrink,1)),'chartMetricFitScaleMedian':float(np.median(shrink)),'sourceGeometryDescriptorErrorM':np.percentile(err,[0,50,90,99,100]).tolist(),'allFacesPositionNormalAndOrderExact':True,'unaffectedUvFaceCornersExact':True,'newMinUvArea':float(area2(origuv.astype('f8')).min()),'sourceVertexCount':len(P0),'newVertexCount':len(ref),'newSplitVertices':len(unique),'chartReferenceFaceIndices':choice.tolist(),'repairedSourceFaceIndices':ix.tolist()}
  reports.append(rep);print(rel,pi, {k:v for k,v in rep.items()if 'Indices'not in k},flush=True)
 # Original scene/material and texture data is identical; only new primitive UV/accessor binding.
 for key in ('materials','images','textures','samplers','nodes','scenes'):assert j.get(key)==oj.get(key)
 assert b[:len(ob)]==ob
 # Verify all primitives untouched except explicit target.
 for pi,p in enumerate(j['meshes'][0]['primitives']):
  if pi not in primids:assert p==oj['meshes'][0]['primitives'][pi]
 new=pack(j,b);dst=O/rel;dst.parent.mkdir(exist_ok=True,parents=True);dst.write_bytes(new)
 rows.append({'path':rel,'inputSha256':sha(raw),'outputSha256':sha(new),'sourceBytes':len(raw),'outputBytes':len(new),'sourceTextureAndMaterialExact':True,'primitives':reports})
(O/'uv-correction-receipt.json').write_text(json.dumps(rows,indent=2));print('PASS exact unaffected geometry, all source materials/textures unchanged',flush=True)
