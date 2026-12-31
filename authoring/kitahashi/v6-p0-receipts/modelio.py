import struct,json,gzip,math,copy,io,hashlib,os,sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation
HOME=Path(__file__).resolve().parent;SRC=HOME/'source';OUT=HOME/'ready';QA=HOME/'qa'
class GLB:
 def __init__(self,path):
  d=Path(path).read_bytes();assert d[:4]==b'glTF';n=struct.unpack_from('<I',d,12)[0];self.j=json.loads(d[20:20+n]);self.blob=d[28+n:];self.cache={};self.imcache={}
 def view(self,i):
  b=self.j['bufferViews'][i];start=b.get('byteOffset',0);return self.blob[start:start+b['byteLength']]
 def attr(self,i):
  if i in self.cache:return self.cache[i]
  a=self.j['accessors'][i]; typ={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']];d=np.dtype(typ);nc={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];b=self.j['bufferViews'][a['bufferView']];s=b.get('byteStride',d.itemsize*nc);v=np.ndarray((a['count'],nc),dtype=d,buffer=self.blob,offset=b.get('byteOffset',0)+a.get('byteOffset',0),strides=(s,d.itemsize)); 
  if a.get('normalized'):v=v.astype('f4')/np.iinfo(d).max
  self.cache[i]=v;return v
 def image(self,i):
  if i<0:return None
  if i in self.imcache:return self.imcache[i]
  im=Image.open(io.BytesIO(self.view(self.j['images'][i]['bufferView'])));self.imcache[i]=im;return im
 def meshes(self):
  j=self.j;out=[]
  def node(i,M,path):
   n=j['nodes'][i]
   if 'matrix' in n:mat=np.array(n['matrix']).reshape(4,4).T
   else:
    mat=np.eye(4);mat[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]));mat[:3,3]=n.get('translation',[0,0,0])
   m=M@mat; path2=path+[n.get('name','')]
   if 'mesh' in n:
    for p in j['meshes'][n['mesh']]['primitives']:
     if p.get('mode',4)!=4:continue
     a=p['attributes'];P=self.attr(a['POSITION'])@m[:3,:3].T+m[:3,3];idx=self.attr(p['indices']).reshape(-1,3).astype('int32') if 'indices' in p else np.arange(len(P)).reshape(-1,3); det=np.linalg.det(m[:3,:3])
     if det<0:idx=idx[:,[0,2,1]]
     if 'NORMAL' in a:
      N=self.attr(a['NORMAL'])@np.linalg.pinv(m[:3,:3]);N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
     else:
      N=np.zeros_like(P);face=np.cross(P[idx[:,1]]-P[idx[:,0]],P[idx[:,2]]-P[idx[:,0]]);np.add.at(N,idx.reshape(-1),np.repeat(face,3,axis=0));N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
     uv=self.attr(a['TEXCOORD_0']).astype('f4') if 'TEXCOORD_0' in a else np.zeros((len(P),2),'f4');col=self.attr(a['COLOR_0'])[:,:3] if 'COLOR_0' in a else None
     out.append(dict(P=P.astype('f4'),N=N.astype('f4'),uv=uv,col=col,I=idx,m=p.get('material',0),name='/'.join(path2[-3:]),parent='/'.join(path2[:-1])))
   for c in n.get('children',[]):node(c,m,path2)
  for i in j['scenes'][j.get('scene',0)]['nodes']:node(i,np.eye(4),[])
  return out
def bounds(ms):
 lo=np.min([x['P'].min(axis=0) for x in ms],axis=0);hi=np.max([x['P'].max(axis=0)for x in ms],axis=0);return lo,hi
def rmat(y):return Rotation.from_euler('y',y,degrees=True).as_matrix().astype('f4')
