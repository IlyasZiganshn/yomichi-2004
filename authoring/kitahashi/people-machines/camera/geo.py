from pathlib import Path
import numpy as np, json, struct
class Doc:
 def __init__(self,path):
  header=open(path,'rb');head=header.read(20);n=struct.unpack_from('<I',head,12)[0];self.g=json.loads(header.read(n));header.close();self.raw=np.memmap(path,mode='r',offset=28+n,dtype='u1');self.world={};self.nodes=self.g['nodes'];self.parent={k:i for i,n in enumerate(self.nodes) for k in n.get('children',[])}
 def attr(self,i):
  a=self.g['accessors'][i];v=self.g['bufferViews'][a['bufferView']];t=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2',5120:'i1'}[a['componentType']]);d={'VEC3':3,'VEC4':4,'VEC2':2,'SCALAR':1}[a['type']];return np.ndarray((a['count'],d),t,buffer=self.raw,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',d*t.itemsize),t.itemsize))
 def matrix(self,i):
  if i in self.world:return self.world[i]
  n=self.nodes[i];
  if 'matrix'in n:m=np.asarray(n['matrix']).reshape(4,4).T
  else:
   x,y,z,w=n.get('rotation',[0,0,0,1]);m=np.eye(4);m[:3,:3]=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])@np.diag(n.get('scale',[1,1,1]));m[:3,3]=n.get('translation',[0,0,0]);
  self.world[i]= self.matrix(self.parent[i])@m if i in self.parent else m;return self.world[i]
 def prims(self):
  for i,n in enumerate(self.nodes):
   if 'mesh'not in n:continue
   for p in self.g['meshes'][n['mesh']]['primitives']:yield i,n['name'],p
 def pos(self,i,p):
  a=p['attributes'];m=self.matrix(i).astype('f4');return self.attr(a['POSITION'])@m[:3,:3].T+m[:3,3]
 def im(self,i):
  v=self.g['bufferViews'][self.g['images'][i]['bufferView']];st=v.get('byteOffset',0);return self.raw[st:st+v['byteLength']].tobytes()
if __name__=='__main__':
 import sys
 for f in sys.argv[1:]:
  d=Doc(Path(f));print('\n',Path(f).stem);lo=np.full(3,np.inf);hi=-lo
  for i,n,p in d.prims():
   P=d.pos(i,p);l,h=P.min(0),P.max(0);lo=np.minimum(lo,l);hi=np.maximum(hi,h);print(n,'m',p['material'],(h-l).round(2).tolist(),((h+l)/2).round(2).tolist())
  print('full',lo.round(3).tolist(),hi.round(3).tolist())
