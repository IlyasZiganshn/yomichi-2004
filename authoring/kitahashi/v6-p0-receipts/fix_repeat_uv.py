"""Restore proven collapsed UVs on known repeatable measured materials only.
Chuo authoring uses documented metric 1.35m timber / 1.4m plaster/tile.
Hoshino repair.py projects all ceiling faces from x/z / 1.75m; add the lost
vertical dimension on actual rim, pinned to documented lower ceiling y=3.145.
Kyomanga concrete is repeated authored material rather than photo atlas;
copy physically adjacent coplanar valid face's metric affine chart per patch.
No image/material edits, no position/normal/face-order edits, all nonbad UV exact.
"""
from pathlib import Path
import argparse,struct,json,hashlib, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
P=argparse.ArgumentParser();P.add_argument('input',type=Path);P.add_argument('out',type=Path);a=P.parse_args()
D=a.input;O=a.out;O.mkdir(parents=True,exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest()
TARGET={'architecture/chuo-open.glb':('61d33ba53a4735a586e81a78ce4a0e2d2a3e4ca0a7db3ae1f3b2da3d258cee27',[0,1,2]),'architecture/aki-hoshino.glb':('e61601282a61948787dffbcfce724d7b6347b5eb715351af783bd27767519c12',[13]),'architecture/kyomanga.glb':('1029d2d01bf00b8dc4fa741b37fe8d58699be4a7cfc827e4a8e897df6bbe4054',[1])}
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
rows=[]
for rel,(expected,ids) in TARGET.items():
 raw,j,b=read(D/rel);assert sha(raw)==expected,rel;oj=json.loads(json.dumps(j));ob=b.copy();rep=[]
 for pi in ids:
  p=j['meshes'][0]['primitives'][pi];orig=oj['meshes'][0]['primitives'][pi];at=orig['attributes'];assert 'TANGENT'not in at and 'TEXCOORD_1'not in at and not orig.get('targets')
  P0=ac(oj,ob,at['POSITION']).astype('f8');U0=ac(oj,ob,at['TEXCOORD_0']).astype('f8');I=ac(oj,ob,orig['indices']).reshape(-1,3).astype('i8');T=P0[I];U=U0[I];cross=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);A=np.linalg.norm(cross,axis=1)/2;N=cross/np.maximum(2*A[:,None],1e-20);UA=area2(U);bad=(UA<=1e-12)&(A>1e-10);ix=np.flatnonzero(bad);axis=abs(N[ix]).argmax(1);t=T[ix];old=U[ix].copy();fix=old.copy();extra={}
  mat=j['materials'][p['material']];assert mat['pbrMetallicRoughness']['baseColorTexture'];sam=j['samplers'][j['textures'][mat['pbrMetallicRoughness']['baseColorTexture']['index']].get('sampler',0)];assert sam.get('wrapS',10497)==10497 and sam.get('wrapT',10497)==10497
  if 'chuo' in rel:
   period=1.35 if pi==0 else 1.4;span=np.ptp(old,axis=1);zero=span.max(1)<1e-9;M=[(2,1),(0,2),(0,1)];groups={}
   for k in range(len(ix)):
    ax=axis[k];coords=M[ax];metric=t[k][:,coords]/period;metric[:,1]*=-1
    if zero[k]:fix[k]=metric;continue
    const=int(span[k].argmin());var=1-const;assert span[k,const]<1e-8
    # Original UV retained on the surviving coordinate. Missing direction is
    # the metric axis minimally correlated with surviving original mapping.
    d=metric-metric.mean(0);v=old[k,:,var]-old[k,:,var].mean();corr=abs(d.T@v)/np.maximum(1e-20,np.linalg.norm(d,axis=0)*np.linalg.norm(v));missing=int(corr.argmin());w=metric[:,missing]
    # If projection axis unexpectedly correlates due bevel geometry, choose
    # the physical axis which yields the larger nonzero UV determinant.
    cand=[]
    for z in [0,1]:
     y=old[k].copy();y[:,const]+=metric[:,z]-metric[:,z].mean();cand.append(float(area2(y[None])[0]))
    if cand[missing]<max(cand)*.25:missing=int(np.argmax(cand));w=metric[:,missing]
    key=(ax,round(float(t[k,:,ax].mean()),5),const,round(float(old[k,:,const].mean()),5),missing)
    groups.setdefault(key,[]).append((k,w))
   for group in groups.values():
    anchor=min(float(w.min())for _,w in group)
    for k,w in group:
     const=int(span[k].argmin());fix[k,:,const]+=w-anchor
   extra={'authoringPeriodM':period,'allZeroRestored':int(zero.sum()),'rankOneChartRestored':int((~zero).sum()),'connectedCoplanarPhaseGroups':len(groups),'basis':'original adapt.py metric X/Y/Z chart axes on actual dominant surface normal; existing surviving UV coordinate retained on edges'}
  elif 'hoshino' in rel:
   assert np.all(axis!=1) and abs(t[:,:,1].min()-3.145)<1e-5;assert np.allclose(old,t[:,:,[0,2]]/1.75,atol=2e-5)
   for k,ax in enumerate(axis):
    lost=0 if ax==0 else 1;fix[k,:,lost]+=(t[k,:,1]-3.145)/1.75
   extra={'authoringPeriodM':1.75,'ceilingSeamY':3.145,'basis':'authoring repair.py actual xz map, retain surviving horizontal UV, add metric vertical y at bottom seam; no change to ceiling face'}
  else:
   # All 14 missing side-wall triangles lie on west X plane. Select a
   # coplanar good chart by original UV compatibility and physical proximity.
   good=np.flatnonzero((UA>1e-10)&(A>1e-5)&(abs(N[:,0])>.999));assert np.all(axis==0)
   # Connected affected faces by welded position; keep each patch coherent.
   _,weld=np.unique(np.round(P0,5),axis=0,return_inverse=True);btri=weld[I[ix]];edges=np.concatenate([btri[:,[0,1]],btri[:,[1,2]],btri[:,[2,0]]]);E=coo_matrix((np.ones(len(edges)),(edges[:,0],edges[:,1])),shape=(weld.max()+1,weld.max()+1));_,lab=connected_components(E,directed=False);fl=lab[btri[:,0]];refs=[]
   for l in np.unique(fl):
    group=np.flatnonzero(fl==l);tg=t[group];cg=tg.mean((0,1));norm=N[ix[group]].mean(0);gs=good[(abs(T[good].mean(1)[:,0]-cg[0])<.002)&(N[good]@norm>.999)];assert len(gs)
    # Fit each actual adjacent valid chart's affine UV in real Z/Y plane.
    matrices=[];scores=[]
    for i in gs:
     G=np.c_[T[i,:,2],T[i,:,1],np.ones(3)];J=np.linalg.solve(G,U[i]);pred=np.c_[tg.reshape(-1,3)[:,2],tg.reshape(-1,3)[:,1],np.ones(len(group)*3)]@J
     # Tile period wrapped UV mismatch: integer phase is equivalent for repeat.
     delta=pred-old[group].reshape(-1,2);delta-=np.round(delta);e=float(np.mean(delta*delta));sp=float(np.linalg.norm(T[i].mean(0)-cg));density=np.sqrt(UA[i]/A[i]);scores.append(e+.001*sp+.02*abs(density-.5748978));matrices.append(J)
    wi=int(np.argmin(scores));chosen=int(gs[wi]);J=matrices[wi];pts=tg.reshape(-1,3);fix[group]=(np.c_[pts[:,2],pts[:,1],np.ones(len(pts))]@J).reshape(-1,3,2)
    refs.append({'sourceValidFace':chosen,'repairedFaces':ix[group].tolist(),'originalUvDensityPerM':float(np.sqrt(UA[chosen]/A[chosen])),'metricAffineZY':J.tolist()})
   extra={'basis':'actual same-facing coplanar valid source metric chart, repeat UV equivalent phase and coherent welded patches','references':refs,'sourceMedianUvDensityPerM':.5748978}
  fix=fix.astype('f4');assert np.all(area2(fix.astype('f8'))>1e-12)
  counts=split_proof(j,b,oj,ob,p,orig,bad,fix);r={'primitive':pi,'material':mat['name'],'repairedFaces':len(ix),'localM2':float(A[bad].sum()),'allFacePositionNormalsAndOrderExact':True,'unaffectedUvFaceCornersExact':True,'repairedSourceFaceIndices':ix.tolist(),'minNewUvArea':float(area2(fix.astype('f8')).min()),**counts,**extra};rep.append(r);print(rel,pi,{k:v for k,v in r.items()if k not in ['repairedSourceFaceIndices','references']},flush=True)
 for k in ['materials','textures','images','samplers','nodes','scenes']:assert j[k]==oj[k]
 assert b[:len(ob)]==ob
 for pi,p in enumerate(j['meshes'][0]['primitives']):
  if pi not in ids:assert p==oj['meshes'][0]['primitives'][pi]
 new=pack(j,b);dst=O/rel;dst.parent.mkdir(exist_ok=True,parents=True);dst.write_bytes(new);rows.append({'path':rel,'inputSha256':sha(raw),'outputSha256':sha(new),'sourceBytes':len(raw),'outputBytes':len(new),'sourceImagesMaterialsExact':True,'primitives':rep})
(O/'repeat-uv-receipt.json').write_text(json.dumps(rows,indent=2));print('PASS')
