import struct,gzip,json,numpy as np,pathlib,collections
root=pathlib.Path('r16-base/imports/architecture')
D={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2',5120:'i1'};DIM={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
class GLB:
 def __init__(self,file):
  x=gzip.decompress(pathlib.Path(file).read_bytes());l=struct.unpack_from('<I',x,12)[0];self.j=json.loads(x[20:20+l]);self.b=x[28+l:];self.raw=x
 def read(self,i):
  a=self.j['accessors'][i];v=self.j['bufferViews'][a['bufferView']];dim=DIM[a['type']];dt=np.dtype(D[a['componentType']]);off=v.get('byteOffset',0)+a.get('byteOffset',0);return np.ndarray((a['count'],dim),dtype=dt,buffer=self.b,offset=off,strides=(v.get('byteStride',dt.itemsize*dim),dt.itemsize)).copy()
 def faces(self,p):
  v=self.read(p['attributes']['POSITION']);i=self.read(p['indices']).reshape((-1,3)) if 'indices' in p else np.arange(len(v)).reshape(-1,3);return v,i
 def groups(self,p,amount=1):
  v,i=self.faces(p);w=np.rint(v*1e5).astype(np.int64); u,ind=np.unique(w,axis=0,return_inverse=True); edges=ind[i];pa=np.arange(len(u))
  def find(x):
   while pa[x]!=x:pa[x]=pa[pa[x]];x=pa[x]
   return x
  for a,b,c in edges:
   x,y,z=find(a),find(b),find(c);pa[y]=x;pa[z]=x
  g=collections.defaultdict(list)
  for idx,e in enumerate(edges):g[find(e[0])].append(idx)
  out=[]
  for ids in g.values():
   P=v[i[ids]].reshape(-1,3);out.append((len(ids),P.min(0),P.max(0),ids))
  return sorted(out,key=lambda a:-a[0])
if __name__=='__main__':
 for n in ['aki-arakawa','aki-hinata','aki-imai','aki-moriyama','aki-nakatani','aki-tada','machiya']:
  gl=GLB(root/(n+'.glb.gz'));print('\nMODEL',n)
  for pi,p in enumerate(gl.j['meshes'][0]['primitives']):
   m=gl.j['materials'][p['material']]['name'];v,i=gl.faces(p);print(pi,m,'tris',len(i),'bounds',np.round(v.min(0),3),np.round(v.max(0),3),'contact',p['attributes'].get('_YOMI_LIGHT_UV'))
   if any(s.lower() in m.lower() for s in ['glass','roof','clad','upper','lower','gutter','stucco','plaster','Base1','doorbase','sash']):
    groups=gl.groups(p); print('   GROUPS',len(groups));
    for count,lo,hi,ids in groups[:14]:print('   ',count,np.round(lo,3),np.round(hi,3))
