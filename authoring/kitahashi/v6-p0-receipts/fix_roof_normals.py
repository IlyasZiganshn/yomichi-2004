"""Exact final Nakatani/Weaver float roof normals, direction-only correction.
Source GLBs never modified; no new vectors, faces, UVs or images."""
import argparse,struct,json,hashlib
from pathlib import Path
import numpy as np
P=argparse.ArgumentParser();P.add_argument('input',type=Path);P.add_argument('out',type=Path);a=P.parse_args();D=a.input;O=a.out;O.mkdir(parents=True,exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
targets={'architecture/aki-nakatani.glb':'62afa8f8f13dbd9c750b9a13a6fc50e5fe5a5157e4330be8f40ee238a65ceb6c','architecture/aki-weaver.glb':'1ebb2dd4dc580ec86446d950b3b6382a9af02758789ef57633a273ac2fb6549e'}
rows=[]
for rel,expected in targets.items():
 raw=(D/rel).read_bytes();assert sha(raw)==expected;n=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+n]);blen,tag=struct.unpack_from('<II',raw,20+n);assert tag==0x004e4942;b=bytearray(raw[28+n:28+n+blen]);before=b.copy();orig=json.loads(json.dumps(j))
 pr=j['meshes'][0]['primitives'][0];na=pr['attributes']['NORMAL'];q=j['accessors'][na];v=j['bufferViews'][q['bufferView']];assert q['componentType']==5126 and q['type']=='VEC3'and not q.get('sparse')
 assert all(na not in p['attributes'].values() or p is pr for m in j['meshes']for p in m['primitives'])
 base=v.get('byteOffset',0)+q.get('byteOffset',0);stride=v.get('byteStride',12);N=np.ndarray((q['count'],3),dtype='<f4',buffer=b,offset=base,strides=(stride,4));old=N.copy().astype('f8');norm=np.linalg.norm(old,axis=1);assert norm.min()>1e-8;bad=abs(norm-1)>1e-6;N[bad]=(old[bad]/norm[bad,None]).astype('f4');new=N.astype('f8');newlen=np.linalg.norm(new,axis=1);dot=np.sum(old*new,axis=1)/(norm*newlen);assert abs(newlen-1).max()<2e-6 and dot.min()>.999999999999
 # Byte proof: only modified NORMAL component's indexed bytes may differ;
 # all other accessors, texture images and primitive indices remain verbatim.
 changed=np.flatnonzero(np.frombuffer(before,'u1')!=np.frombuffer(b,'u1'));allowed=np.zeros(len(b),bool)
 for i in np.flatnonzero(bad):allowed[base+i*stride:base+i*stride+12]=True
 assert np.all(allowed[changed]);assert np.array_equal(N[~bad],old[~bad].astype('f4'))
 if 'min'in q:q['min']=N.min(0).tolist()
 if 'max'in q:q['max']=N.max(0).tolist()
 for key in j:
  if key!='accessors':assert j[key]==orig[key]
 for i,x in enumerate(j['accessors']):
  if i!=na:assert x==orig['accessors'][i]
 t=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode();t+=b' '*((-len(t))%4);result=struct.pack('<4s4I',b'glTF',2,28+len(t)+len(b),len(t),0x4e4f534a)+t+struct.pack('<2I',len(b),0x004e4942)+b
 f=O/rel;f.parent.mkdir(exist_ok=True,parents=True);f.write_bytes(result)
 row={'path':rel,'inputSha256':expected,'outputSha256':sha(result),'normalAccessor':na,'normalVertexCount':len(N),'normalizedNonzero':int(bad.sum()),'beforeHardNonunitPoint001':int((abs(norm-1)>.001).sum()),'beforeMaxUnitResidual':float(abs(norm-1).max()),'afterMaxUnitResidual':float(abs(newlen-1).max()),'maxDirectionOneMinusDot':float(max(0,1-dot.min())),'onlyNormalComponentByteDiff':True,'changedBytes':len(changed),'sourceFacesPositionsUvTexturesMaterialsExact':True};rows.append(row);print(row,flush=True)
(O/'roof-normal-correction-receipt.json').write_text(json.dumps(rows,indent=2))
