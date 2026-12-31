"""Apply a strict supplemental native geometry receipt after R5+terrain.
Verifies exact per-face original binary bytes including attributes; supports source vertex
order swaps for physical winding and changed quantized normals. No count/ID/other edits.
Usage: INPUT_SCENE.GZ RECIPE.JSON AUTHORING/KITAHASHI/MANIFESTS OUTPUT_SCENE.GZ
"""
import gzip,json,hashlib,sys
from pathlib import Path
import numpy as np
scene,receipt,manifests,out=map(Path,sys.argv[1:]);assert scene.resolve()!=out.resolve()and not out.exists()
r=json.loads(receipt.read_text());ids=np.frombuffer(gzip.decompress((manifests/'ids.u16.gz').read_bytes()),'<u2');names=json.loads((manifests/'names.json').read_text())
data=bytearray(gzip.decompress(scene.read_bytes()));sha=lambda b:hashlib.sha256(b).hexdigest();dt=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')]);v=np.frombuffer(data,dt).reshape(-1,3)
assert len(v)==len(ids)==r['canonical_face_count']
for row in r['changes']:
 i=row['face'];n=row['semantic_id'];assert ids[i]==n and names[n]==row['semantic'],(i,n)
 assert sha(v[i].tobytes())==row['before_sha256'],(i,row['semantic'],'original attributes differ')
 order=row['permutation'];assert sorted(order)==[0,1,2]
 vv=v[i][order].copy();vv['p']=np.asarray(row['after'],'f4');vv['n']=np.asarray(row['after_normal'],'i1')
 v[i]=vv
with out.open('wb')as f:
 with gzip.GzipFile(fileobj=f,compresslevel=6,mtime=0,filename='',mode='wb')as z:z.write(data)
print('Applied',len(r['changes']),'validated canonical faces; scene SHA256',sha(data))
