import json,struct,numpy as np,sys,math
from pathlib import Path
from scipy.spatial.transform import Rotation
DT={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'};DIM={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def read(p):
 raw=p.read_bytes();magic,ver,total,ln,tag=struct.unpack_from('<4sIIII',raw);assert (magic,ver,total,tag)==(b'glTF',2,len(raw),0x4e4f534a)
 j=json.loads(raw[20:20+ln]);n,btag=struct.unpack_from('<II',raw,20+ln);return j,bytearray(raw[28+ln:28+ln+n])
def acc(j,b,i):
 q=j['accessors'][i];dt=np.dtype(DT[q['componentType']]);n=q['count'];d=DIM[q['type']];v=j['bufferViews'][q['bufferView']]
 assert not q.get('sparse')
 return np.ndarray((n,d),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+q.get('byteOffset',0),strides=(v.get('byteStride',dt.itemsize*d),dt.itemsize)).copy()
def mat(n):
 if 'matrix'in n:return np.array(n['matrix']).reshape(4,4).T
 t=np.eye(4);t[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]));t[:3,3]=n.get('translation',[0,0,0]);return t
def inst(q):
 y=q.get('yaw',0)/2;s=q.get('scale',1);return mat({'translation':q.get('position',[0,0,0]),'rotation':[0,math.sin(y),0,math.cos(y)],'scale':[s]*3 if np.isscalar(s) else s})
def prims(j,b):
 def walk(n,M):
  o=j['nodes'][n];M=M@mat(o)
  for ch in o.get('children',[]):yield from walk(ch,M)
  if 'mesh' not in o:return
  me=o['mesh']
  for pi,q in enumerate(j['meshes'][me]['primitives']):
   assert q.get('mode',4)==4
   P=acc(j,b,q['attributes']['POSITION']);idx=acc(j,b,q['indices']).ravel().astype('i8') if 'indices' in q else np.arange(len(P));idx=idx.reshape(-1,3)
   T=(P@M[:3,:3].T+M[:3,3])[idx]
   yield n,me,pi,q,P,idx,T,M
 for i in j['scenes'][j.get('scene',0)]['nodes']:yield from walk(i,np.eye(4))
def cross(t):
 c=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);l=np.linalg.norm(c,axis=1);return c/np.maximum(l[:,None],1e-30),l*.5
if __name__=='__main__':
 root=Path('../v6-r2-geometry/imports')
 keys={'municipal-pole':0,'green-booth':.05,'nature-planter':0,'nature-potted-broadleaf':0,'hoshino-crt':0,'camera-asahi-h2':0,'camera-olympus-film':0,'hoshino-parcel':0,'ky-shop':0,'garden-bamboo-screen':.015}
 pl=json.load(open(root/'placements.json'));m={q['id']:q['url'] for q in pl['models']}
 for k,y in keys.items():
  j,b=read(root/m[k]);pp=list(prims(j,b));T=np.concatenate([p[6] for p in pp]);print('\n',k,'bounds',np.round(T.min(axis=(0,1)),6),np.round(T.max(axis=(0,1)),6),'prims',len(pp),'tris',len(T))
  begin=0
  for n,me,pi,q,P,I,T,M in pp:
   N,A=cross(T);v=T[:,:,1];h=(np.ptp(v,axis=1)<.0002)&(abs(N[:,1])>.98);planes=np.round(v[h].mean(axis=1),5);vv,ct=np.unique(planes,return_counts=True)
   near=abs(v-y).max(axis=1)<.002
   if near.any() or (k in ('green-booth','municipal-pole','ky-shop','garden-bamboo-screen') and len(vv)):
    print(' node',n,j['nodes'][n].get('name'),'mesh',me,'prim',pi,'mat',q.get('material'),'faces',begin,len(I),'bounds',np.round(T.min(axis=(0,1)),4),np.round(T.max(axis=(0,1)),4),'near',int(near.sum()),'up/down',int(np.sum(near&(N[:,1]>.98))),int(np.sum(near&(N[:,1]<-.98))),'area',round(A[near].sum(),6),'planes',list(zip(vv[:12],ct[:12])))
   begin+=len(I)
