from pathlib import Path
import numpy as np,json,struct,gzip,sys
from scipy.spatial.transform import Rotation

def loadkit(kit):
 sys.path.insert(0,str((kit/'native').resolve()));from pack_mixed import av,mat;return av,mat

def readmesh(path,kit):
 av,mat=loadkit(kit);buf=path.read_bytes();buf=gzip.decompress(buf)if path.suffix=='.gz'else buf;n=struct.unpack_from('<I',buf,12)[0];j=json.loads(buf[20:20+n]);b=memoryview(buf)[28+n:];out=[]
 def walk(i,parent):
  node=j['nodes'][i];M=parent@mat(node)
  for v in node.get('children',[]):walk(v,M)
  for pr in j['meshes'][node['mesh']]['primitives']if 'mesh'in node else[]:
   a=av(j,b,pr['attributes']['POSITION']);idx=av(j,b,pr['indices']).reshape(-1,3);a=a@M[:3,:3].T+M[:3,3];out.append((a[idx],j['materials'][pr['material']].get('name','')if 'material'in pr else ''))
 for i in j['scenes'][j.get('scene',0)]['nodes']:walk(i,np.eye(4));
 return out

def transform(geom,row,kit):
 _,mat=loadkit(kit);sc=row.get('scale',1);ya=row.get('yaw',0)/2;M=mat(row)if'matrix'in row else mat(dict(translation=row['position'],scale=[sc]*3 if np.isscalar(sc)else sc,rotation=row.get('quaternion',[0,np.sin(ya),0,np.cos(ya)])));return [(v@M[:3,:3].T+M[:3,3],k)for v,k in geom]

def cut(t,h):
 out=[]
 for i,j in [(0,1),(1,2),(2,0)]:
  a=t[:,i];d=t[:,j]-a;ok=(a[:,1]-h)*(t[:,j,1]-h)<0;a=a[ok];d=d[ok];out.extend((a+d*((h-a[:,1])/d[:,1])[:,None]).tolist())
 return np.asarray(out).reshape(-1,3)

def enclosure(t,lo,hi):
 # Exact vertices of polygons after clipping each woody triangle to one Y slab.
 v=t.reshape(-1,3);qq=np.concatenate([v[(v[:,1]>=lo)&(v[:,1]<=hi)],cut(t,lo),cut(t,hi)]);assert len(qq)>0;return qq

def highest(t,x,z):
 a=t[:,0];u=t[:,1]-a;v=t[:,2]-a;den=u[:,0]*v[:,2]-u[:,2]*v[:,0];den[abs(den)<1e-10]=np.nan;X=x-a[:,0];Z=z-a[:,2];s=(X*v[:,2]-Z*v[:,0])/den;r=(u[:,0]*Z-u[:,2]*X)/den;ok=(s>=0)&(r>=0)&(s+r<=1);return float(np.nanmax(a[ok,1]+s[ok]*u[ok,1]+r[ok]*v[ok,1]))if ok.any()else None

def quat(yaw,tilt):return (Rotation.from_rotvec([0,0,-tilt])*Rotation.from_rotvec([0,yaw,0])).as_quat().round(10).tolist()
