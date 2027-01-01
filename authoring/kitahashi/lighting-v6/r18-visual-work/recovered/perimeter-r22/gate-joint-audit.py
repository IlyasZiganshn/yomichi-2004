import numpy as np,json,struct,collections
from pathlib import Path
exec(Path('garden-r21/source_exact_cross.py').read_text().split("p=Path('garden-r21/")[0])
def glb(path):
 raw=Path(path).read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);buf=raw[28+n:]
 def acc(i):
  a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];return np.frombuffer(buf,dtype='<f4'if a['componentType']==5126 else '<u4',count=a['count']*({'VEC3':3,'SCALAR':1}[a['type']]),offset=v['byteOffset']).reshape(-1,3)
 return np.concatenate([acc(q['attributes']['POSITION'])[acc(q['indices'])]for q in g['meshes'][0]['primitives']]).astype(float)
A=glb('perimeter-r22/residential-parcel-edges.glb');B=glb('garden-r21/west-private-frontage.glb');mn=B.min(1);mx=B.max(1);lo=B.min((0,1));hi=B.max((0,1));k0=np.flatnonzero(((A.min(1)<=hi)&(A.max(1)>=lo)).all(1));out=[]
for i in k0:
 a=A[i];k=np.flatnonzero(((mn<=a.max(0))&(mx>=a.min(0))).all(1))
 if not len(k):continue
 by={}
 for j,p in segment_triangles(a,B[k])+segment_triangles_reverse(a,B[k]):by.setdefault(j,[]).append(p)
 for j,v in by.items():
  if len(v)<2:continue
  t=np.array(v);length=float(np.linalg.norm(t[:,None]-t[None,:],axis=2).max())
  if length>.0005:out.append({'perimeterTriangle':int(i),'gateTriangle':int(k[j]),'lengthM':length,'center':t.mean(0).tolist()})
print('broad fence triangles near gate',len(k0),'strict overlaps',len(out));print(out[:8])
# Endpoint structural join overlap only, no duplicate posts; classify by 0.10m
# around exact two end posts before render review.
ends=np.array([[-39.75,17.65],[-34.55,17.65]])
bad=[q for q in out if np.min(np.linalg.norm(ends-np.array(q['center'])[[0,2]],axis=1))>.12]
Path('perimeter-r22/gate-joint-audit.json').write_text(json.dumps({'actualPairs':out,'unclassified':bad,'scope':'actual independent fence/gate structural joints at exact endpoint posts only; duplicate posts removed; must inspect actual rendered join'},indent=2))
assert not bad
