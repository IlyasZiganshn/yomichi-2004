import struct,gzip,json,sys,numpy as np
from pathlib import Path
def readglb(file):
 b=gzip.decompress(Path('../r16-base/imports/architecture/'+file+'.glb.gz').read_bytes());n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n]);return j,b[28+n:]
def read(j,data,i):
 a=j['accessors'][i];bv=j['bufferViews'][a['bufferView']];dim={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];dt=np.dtype({5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]);return np.ndarray((a['count'],dim),dtype=dt,buffer=data,offset=bv.get('byteOffset',0)+a.get('byteOffset',0),strides=(bv.get('byteStride',dt.itemsize*dim),dt.itemsize)).copy()
def tridata(j,data,p):
 v=read(j,data,p['attributes']['POSITION']);ind=(read(j,data,p['indices']) if 'indices' in p else np.arange(len(v))).reshape(-1,3);t=v[ind].astype(float);no=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);ar=np.linalg.norm(no,axis=1)*.5;n=no/np.maximum(1e-12,ar*2)[:,None];return v,ind,t,n,ar
if __name__=='__main__':
 for fn in sys.argv[1:]:
  model,prim=fn.split(':');j,d=readglb(model);p=j['meshes'][0]['primitives'][int(prim)];v,ind,t,n,ar=tridata(j,d,p);planes=np.column_stack([n,np.einsum('ij,ij->i',n,t[:,0,:])]);group={}
  for i,a in enumerate(planes):
   if ar[i]>1e-8:
    k=tuple(np.round(a,2));group.setdefault(k,[]).append(i)
  print(fn,j['materials'][p['material']]['name'])
  for k,ids in sorted(group.items(),key=lambda a:-sum(ar[a[1]]))[:30]:
   T=t[ids];print(k,len(ids),round(sum(ar[ids]),3),np.round(np.min(T.reshape(-1,3),axis=0),3),np.round(np.max(T.reshape(-1,3),axis=0),3))
