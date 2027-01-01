"""Source-only overlay. Preserve rendered triangle order and all indexed non-normal attributes exactly.
Nonzero normals are normalized without changing direction. Referenced zero normals derive from
actual oriented incident triangle normals, not arbitrary substitutes. Truly unreferenced zero
vertices are removed by lossless index/value compaction; there are no incident faces to infer.
Never modify input; exact per-model hashes/name receipts for downstream source rebake.
"""
from pathlib import Path
import numpy as np,struct,json,hashlib,argparse
P=argparse.ArgumentParser();P.add_argument('source_assets',type=Path);P.add_argument('indexclean',type=Path);P.add_argument('out',type=Path);a=P.parse_args();d=a.source_assets;out=a.out;out.mkdir(parents=True,exist_ok=True)
DT={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'};DIM={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4};sha=lambda b:hashlib.sha256(b).hexdigest()
targets=[('architecture/aki-imai.glb',a.indexclean/'aki-imai.glb'),('architecture/aki-tada.glb',a.indexclean/'aki-tada.glb'),('architecture/chuo-open.glb',a.indexclean/'chuo-open.glb'),('architecture/aki-kikuya.glb',d/'architecture/aki-kikuya.glb'),('courtyard/climbing-ivy.glb',d/'courtyard/climbing-ivy.glb'),('courtyard/summer-wisteria.glb',d/'courtyard/summer-wisteria.glb'),('district/hoshino-twin-fluorescent.glb',d/'district/hoshino-twin-fluorescent.glb'),('infra/power-lines.glb',d/'infra/power-lines.glb')]
def read(p):
 raw=p.read_bytes();n=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+n]);blen,typ=struct.unpack_from('<II',raw,20+n);assert typ==0x004e4942;return raw,j,bytearray(raw[28+n:28+n+blen])
def ac(j,b,i):
 q=j['accessors'][i];v=j['bufferViews'][q['bufferView']];dt=np.dtype(DT[q['componentType']]);d=DIM[q['type']];assert not q.get('sparse')and v['buffer']==0
 return np.ndarray((q['count'],d),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+q.get('byteOffset',0),strides=(v.get('byteStride',d*dt.itemsize),dt.itemsize))
def pack(j,b):
 while len(b)%4:b.append(0)
 j['buffers'][0]['byteLength']=len(b);s=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode();s+=b' '*((-len(s))%4)
 return struct.pack('<4s4I',b'glTF',2,28+len(s)+len(b),len(s),0x4e4f534a)+s+struct.pack('<2I',len(b),0x004e4942)+b
def remap(j,b,i,z,target):
 q=j['accessors'][i];z=np.ascontiguousarray(z,dtype=np.dtype(DT[q['componentType']]))
 pad=(-len(b))%4;b.extend(b'\0'*pad);off=len(b);bb=z.tobytes();b.extend(bb)
 q['bufferView']=len(j['bufferViews']);j['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(bb),'target':target});q.pop('byteOffset',None);q['count']=len(z)
 if 'min'in q:q['min']=z.min(axis=0).tolist()
 if 'max'in q:q['max']=z.max(axis=0).tolist()
def idx(j,b,p):
 return ac(j,b,p['indices']).ravel().astype('i8')if 'indices'in p else np.arange(j['accessors'][p['attributes']['POSITION']]['count'],dtype='i8')
rows=[]
for rel,p in targets:
 raw,j,b=read(p);origSha=sha(raw)
 oldj=json.loads(json.dumps(j));oldb=b.copy()
 uses={}
 allp=[pr for me in j.get('meshes',[])for pr in me['primitives']]
 for pi,pr in enumerate(allp):
  assert pr.get('mode',4)==4 and not pr.get('targets')
  for n,i in list(pr['attributes'].items())+([('INDICES',pr['indices'])]if 'indices'in pr else []):uses.setdefault(i,[]).append((pi,n))
 report={'path':rel,'inputSha256':origSha,'inputBytes':len(raw),'compactedOrphans':0,'normalizedNonzero':0,'recomputedReferencedZero':0,'removedEmptyArrays':[],'primitives':[]}
 for pi,pr in enumerate(allp):
  at=pr['attributes'];normalId=at.get('NORMAL')
  if normalId is None:continue
  n0=ac(j,b,normalId).copy();assert n0.dtype==np.dtype('<f4')
  P0=ac(j,b,at['POSITION']).copy();ix=idx(j,b,pr);tri=ix.reshape(-1,3);assert len(P0)==len(n0) and ix.min()>=0 and ix.max()<len(P0)
  length=np.linalg.norm(n0.astype('f8'),axis=1);zero=length<1e-10
  ref=np.zeros(len(P0),bool);ref[ix]=True
  # Actual incident orientation, with largest nondegenerate face fallback when sums cancel.
  if np.any(zero&ref):
   t=P0[tri].astype('f8');f=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);fa=np.linalg.norm(f,axis=1);summed=np.zeros_like(P0,dtype='f8');best=np.zeros_like(P0,dtype='f8');bestlen=np.zeros(len(P0))
   for k in range(3):
    np.add.at(summed,tri[:,k],f)
   for q in np.flatnonzero(zero&ref):
    ii=np.flatnonzero((tri==q).any(1)&(fa>1e-14));assert len(ii),'zero normal has no actual nondegenerate incident face'
    v=summed[q];m=np.linalg.norm(v)
    if m<1e-14:v=f[ii[np.argmax(fa[ii])]];m=np.linalg.norm(v)
    n0[q]=v/m
   report['recomputedReferencedZero']+=int((zero&ref).sum())
  # Do not invent normals for orphan vertices: compact untouched referenced vertex values.
  compact=bool(np.any(zero&~ref))
  report['compactedOrphans']+=int((~ref).sum())if compact else 0
  newLength=np.linalg.norm(n0.astype('f8'),axis=1);normMask=(newLength>1e-10)&(abs(newLength-1)>1e-6)
  report['normalizedNonzero']+=int(normMask.sum());n0[normMask]=n0[normMask]/newLength[normMask,None]
  if compact:
   assert all(len(uses[i])==1 for i in at.values()) and 'indices'in pr and len(uses[pr['indices']])==1,'shared accessor needs coordinated compaction'
   rem=np.full(len(P0),-1,dtype='i8');rem[ref]=np.arange(ref.sum());newix=rem[ix]
   vals={i:(n0 if i==normalId else ac(j,b,i).copy())[ref]for i in at.values()};idxType=ac(j,b,pr['indices']).dtype
   for i,z in vals.items():remap(j,b,i,z,34962)
   remap(j,b,pr['indices'],newix.reshape(-1,1).astype(idxType),34963)
  else:
   assert not np.any(zero&~ref)
   ac(j,b,normalId)[:]=n0
   q=j['accessors'][normalId]
   if 'min'in q:q['min']=n0.min(0).tolist()
   if 'max'in q:q['max']=n0.max(0).tolist()
  report['primitives'].append({'primitive':pi,'oldVertexCount':len(P0),'newVertexCount':int(ref.sum())if compact else len(P0),'faces':len(ix)//3,'zeroUnreferenced':int((zero&~ref).sum()),'zeroReferenced':int((zero&ref).sum())})
 for k in ('images','textures','samplers'):
  if k in j and not j[k]:del j[k];report['removedEmptyArrays'].append(k)
 # Proof face-indexed arrays match exactly before and after, preserving triangle order, UV and other attrs.
 nowp=[pr for me in j.get('meshes',[])for pr in me['primitives']];wasp=[pr for me in oldj.get('meshes',[])for pr in me['primitives']]
 assert len(nowp)==len(wasp);referenced=0;maxAngleErr=0.;maxNormErr=0.
 for po,pn in zip(wasp,nowp):
  io=idx(oldj,oldb,po);inn=idx(j,b,pn);assert len(io)==len(inn)
  assert po.get('material')==pn.get('material') and set(po['attributes'])==set(pn['attributes'])
  for n,i in po['attributes'].items():
   ao=ac(oldj,oldb,i)[io];an=ac(j,b,pn['attributes'][n])[inn]
   if n!='NORMAL':assert np.array_equal(ao,an),f'{rel} altered indexed {n} data'
   else:
    oldlen=np.linalg.norm(ao.astype('f8'),axis=1);newlen=np.linalg.norm(an.astype('f8'),axis=1);nz=oldlen>1e-8
    assert np.all(np.abs(newlen-1)<=2e-6)
    if nz.any():
     dot=np.sum(ao[nz]*an[nz],axis=1)/(oldlen[nz]*newlen[nz]);maxAngleErr=max(maxAngleErr,float(np.max(1-np.clip(dot,-1,1))));assert np.min(dot)>.999999
    maxNormErr=max(maxNormErr,float(np.max(abs(newlen-1))))
  referenced+=len(io)
 # Materials and geometry meaning exact except explicitly removed empty vectors and normals/compaction metadata.
 for k in ('materials','nodes','meshes','scenes'):
  if k!='meshes':assert oldj.get(k)==j.get(k)
 corrected=pack(j,b);dst=out/rel;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(corrected);report.update(outputSha256=sha(corrected),outputBytes=len(corrected),referencedVertexAttributeTuples=referenced,faceVertexOrderAndNonNormalAttributesExact=True,normalDirectionMaxOneMinusDot=maxAngleErr,normalUnitMaxResidual=maxNormErr)
 rows.append(report);print(rel,report['normalizedNonzero'],report['compactedOrphans'],report['removedEmptyArrays'],report['outputSha256'],flush=True)
(out/'source-correction-receipt.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
