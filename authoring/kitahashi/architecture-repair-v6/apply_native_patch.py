"""Apply exact geometry receipt to newly assembled compatible source. Stable canonical triangle IDs and semantic names verified.
Usage: python apply_native_patch.py INPUT_SCENE.GZ RECIPE.JSON AUTHORING/KITAHASHI/MANIFESTS OUTPUT_SCENE.GZ
"""
import gzip,json,hashlib,sys
from pathlib import Path
import numpy as np
scene,receipt,manifests,out=map(Path,sys.argv[1:]);assert scene.resolve()!=out.resolve()and not out.exists();r=json.loads(receipt.read_text());ids=np.frombuffer(gzip.decompress((manifests/'ids.u16.gz').read_bytes()),'<u2');names=json.loads((manifests/'names.json').read_text());data=bytearray(gzip.decompress(scene.read_bytes()));dt=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')]);v=np.frombuffer(data,dt).reshape(-1,3);assert len(v)==len(ids)==r['canonical_face_count'];live=gone=0
for row in r['changes']:
 i=row['face'];n=row['semantic_id'];assert ids[i]==n and names[n]==row['semantic'],(i,n)
 if v['flag'][i,0]==-1:gone+=1;continue
 assert int(v['flag'][i,0])==row['before_flag'] and np.array_equal(v['p'][i],np.array(row['before'],'f4')),(i,row['semantic'])
 if row['after'] is None:v['flag'][i]=-1;v['p'][i]=[0,-12,0]
 else:v['p'][i]=np.asarray(row['after'],'f4')
 live+=1
with out.open('wb')as f:
 with gzip.GzipFile(fileobj=f,compresslevel=6,mtime=0,filename='',mode='wb')as z:z.write(data)
print('Applied',live,'validated canonical faces; previously retired',gone,'scene SHA256',hashlib.sha256(data).hexdigest())
