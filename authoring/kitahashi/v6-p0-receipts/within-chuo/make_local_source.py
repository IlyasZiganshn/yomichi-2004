"""Exact source-local extraction, same nine owner/material groups as QA."""
from pathlib import Path
import numpy as np,json,struct,hashlib
R=Path('v6-authored/imports');D=Path('transport-v6/chuo-repair');P=D/'local-source';P.mkdir(exist_ok=True)
raw=(R/'architecture/chuo-open.glb').read_bytes();assert hashlib.sha256(raw).hexdigest()=='e429964cc2d3f364745a732f0c81505924b50483c68e54148e45551e888416c8'
n=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+n]);b=raw[28+n:];assert j['nodes']==[{'mesh':0}]
T=np.dtype([('xyz','<f4',(3,3)),('owner','<u4'),('material','<u4'),('face','<u4'),('flags','<u4')]);DT={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
def ac(i):
 a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];t=np.dtype(DT[a['componentType']]);return np.ndarray((a['count'],n),dtype=t,buffer=b,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',t.itemsize*n),t.itemsize))
rows=[];pr=[];start=0
for pi,p in enumerate(j['meshes'][0]['primitives']):
 mat=p['material'];m=j['materials'][mat];I=ac(p['indices']).reshape(-1,3);V=ac(p['attributes']['POSITION']);q=np.zeros(len(I),T);q['xyz']=V[I];q['material']=mat;q['face']=np.arange(start,start+len(I),dtype='u4');q['flags']={'OPAQUE':0,'MASK':1,'BLEND':2}[m.get('alphaMode','OPAQUE')]|(4*bool(m.get('doubleSided',False)));pr.append(dict(model='arch-chuo',node=0,mesh=0,primitive=pi,material=mat,firstFace=start,faces=len(I)));start+=len(I);rows.append(q)
np.concatenate(rows).tofile(P/'world-triangles.bin')
(P/'extraction.json').write_text(json.dumps({'owners':[{'model':'arch-chuo'}],'materials':[{'index':i,'label':m['name'],'doubleSided':m.get('doubleSided',False)}for i,m in enumerate(j['materials'])],'primitives':pr,'scope':'Actual source local vertices, identical world metric translation and no transform (node identity, placement scale1 yaw0); avoids f32 world-loss.'},indent=2))
