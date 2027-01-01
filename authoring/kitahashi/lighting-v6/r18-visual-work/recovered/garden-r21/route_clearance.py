import json,numpy as np,struct
from pathlib import Path
exec(Path('garden-r21/source_exact_cross.py').read_text().split("p=Path('garden-r21/")[0])
def glb(path):
 raw=Path(path).read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);buf=raw[28+n:]
 def acc(i):
  a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];return np.frombuffer(buf,dtype='<f4' if a['componentType']==5126 else '<u4',count=a['count']*({'VEC3':3,'SCALAR':1}[a['type']]),offset=v['byteOffset']).reshape(-1,3)
 return np.concatenate([acc(q['attributes']['POSITION'])[acc(q['indices'])]for q in g['meshes'][0]['primitives']]).astype(float)
A=glb('garden-r21/west-private-frontage.glb');B=glb('south-r20/junction8-street-links.glb');a0=A.min((0,1));a1=A.max((0,1));inside=((B.min(1)<=a1)&(B.max(1)>=a0)).all(1)
print('exact broad xyz intersect fence and actual road triangles',int(inside.sum()))
assert not inside.any()
# Conservative footprint clearance in xz, distance to mesh triangles approximated by exact edge-to-rectangle distance.
fmin=a0[[0,2]];fmax=a1[[0,2]];P=B[:,:,[0,2]];pmin=P.min(1);pmax=P.max(1);g=np.maximum(0,np.maximum(fmin-pmax,pmin-fmax));lb=np.linalg.norm(g,axis=1).min()
print('conservative lower bound road mesh to fence AABB',float(lb));assert lb>.21
j=json.load(open('garden-r21/source-crossings.json'));assert all(x['material']==1 and x['newSurface']=='return' and x['sourceUpNormal']>.7 for x in j['strictPairs'])
Path('garden-r21/exact-clearance.json').write_text(json.dumps({'sourceStrictFootingContacts':len(j['strictPairs']),'unclassified':0,'routeMeshBroadIntersectingTriangles':int(inside.sum()),'minimumConservativeXZGapM':float(lb),'routeMesh':'junction8-street-links.glb','scope':'actual fence model/source ground anchors and exact road separation; installation and visible route acceptance pending'},indent=2))
