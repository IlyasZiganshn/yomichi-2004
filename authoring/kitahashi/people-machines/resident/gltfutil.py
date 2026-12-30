from pathlib import Path
import numpy as np,json,struct
from scipy.spatial.transform import Rotation as Rot
D={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16};T={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
class GL:
 def __init__(self,p):
  b=Path(p).read_bytes();n=struct.unpack_from('<I',b,12)[0];self.g=json.loads(b[20:20+n]);self.raw=b[28+n:];self.nodes=self.g['nodes'];self.parent={c:i for i,j in enumerate(self.nodes) for c in j.get('children',[])}
 def buf(self,v):
  q=self.g['bufferViews'][v];o=q.get('byteOffset',0);return self.raw[o:o+q['byteLength']]
 def a(self,i):
  a=self.g['accessors'][i];v=self.g['bufferViews'][a['bufferView']];d=D[a['type']];t=np.dtype(T[a['componentType']]);o=v.get('byteOffset',0)+a.get('byteOffset',0);x=np.ndarray((a['count'],d),t,buffer=self.raw,offset=o,strides=(v.get('byteStride',d*t.itemsize),t.itemsize)).copy();return x
 def locals(self,overrides={}):
  L=[]
  for i,n in enumerate(self.nodes):
   if 'matrix'in n:q=np.array(n['matrix']).reshape(4,4).T
   else:
    ov=overrides.get(i,{});tr=ov.get('translation',n.get('translation',[0,0,0]));r=ov.get('rotation',n.get('rotation',[0,0,0,1]));s=ov.get('scale',n.get('scale',[1,1,1]));q=np.eye(4);q[:3,:3]=Rot.from_quat(r).as_matrix()@np.diag(s);q[:3,3]=tr
   L.append(q)
  return L
 def worlds(self,overrides={}):
  L=self.locals(overrides);W=[None]*len(L)
  def visit(i,par):
   W[i]=par@L[i]
   for c in self.nodes[i].get('children',[]):visit(c,W[i])
  for i in self.g['scenes'][self.g.get('scene',0)]['nodes']:visit(i,np.eye(4))
  return W
 def sample(self,anim,t):
  r={};sam=anim['samplers']
  for ch in anim['channels']:
   id=ch['target']['node'];tp=ch['target']['path'];s=sam[ch['sampler']];ts=self.a(s['input']).ravel();vals=self.a(s['output']);i=min(len(ts)-1,max(0,np.searchsorted(ts,t,'right')-1));j=min(i+1,len(ts)-1);f=0 if i==j else min(1,max(0,float((t-ts[i])/(ts[j]-ts[i]))));v,w=vals[i],vals[j]
   if tp=='rotation' and np.dot(v,w)<0:w=-w
   val=(1-f)*v+f*w
   if tp=='rotation':val=val/np.linalg.norm(val)
   r.setdefault(id,{})[tp]=val
  return self.worlds(r)
def matrix3(m):
 t=m[:3,:3];u,s,v=np.linalg.svd(t);return u@v
if __name__=='__main__':
 for p in ['source/resident-kana.glb','resident/ual.glb']:
  d=GL(p);s=d.g['skins'][0];ib=d.a(s['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1);bind=np.linalg.inv(ib);meshnode=[i for i,n in enumerate(d.nodes) if 'mesh'in n][0];w=d.worlds();mw=w[meshnode]
  print(p,'meshWorld',mw.round(2));pr=d.g['meshes'][0]['primitives'][0];pos=d.a(pr['attributes']['POSITION']);print('vertices',pos.min(0),pos.max(0),len(pos))
  for j,m in zip(s['joints'],bind):
   if any(x in d.nodes[j]['name'] for x in ['Hips','LeftArm','LeftUpLeg','LeftHand_','LeftFoot','Head_','DEF-hips','DEF-upper_arm.L','DEF-thigh.L','DEF-hand.L','DEF-foot.L','DEF-head']):print(d.nodes[j]['name'],m[:3,3].round(3),(mw@m)[:3,3].round(3))
