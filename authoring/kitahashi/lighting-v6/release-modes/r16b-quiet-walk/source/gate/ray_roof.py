import numpy as np, math, json,struct,gzip,sys
from pathlib import Path
sys.path.insert(0,'../commerce-r16')
from detail_inspect import read,tridata
ROOT=Path('../r16-b')
P=json.load(open(ROOT/'imports/placements.json'));M={q['id']:q for q in P['models']}
def load(path):
 b=gzip.decompress(path.read_bytes());l=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+l]),b[28+l:]
def hit(o,d,T):
 a=T[:,0];e1=T[:,1]-a;e2=T[:,2]-a;p=np.cross(np.tile(d,(len(T),1)),e2);D=np.sum(e1*p,axis=1);valid=np.abs(D)>1e-10;di=np.divide(1.,D,out=np.zeros_like(D),where=valid);q=o-a;u=np.sum(q*p,axis=1)*di;qq=np.cross(q,e1);v=qq@d*di;t=np.sum(e2*qq,axis=1)*di
 ok=valid&(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)&(t>.01);x=np.where(ok)[0]
 if not len(x):return None
 i=x[np.argmin(t[x])];return float(t[i]),int(i)
def rot(i):
 if 'quaternion' in i:
  x,y,z,w=i['quaternion'];return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
 y=i.get('yaw',0);return np.array([[math.cos(y),0,math.sin(y)],[0,1,0],[-math.sin(y),0,math.cos(y)]])
def cam_ray(px,py):
 yaw=1.5685;pitch=.1;cp=math.cos(pitch);F=np.array([math.sin(yaw)*cp,math.sin(pitch),-math.cos(yaw)*cp]);R=np.cross(F,[0,1,0]);R/=np.linalg.norm(R);U=np.cross(R,F);q=F+((px+.5)/640*2-1)*math.tan(math.radians(66)/2)*640/400*R+(1-(py+.5)/400*2)*math.tan(math.radians(66)/2)*U;return q/np.linalg.norm(q)
def walk_ray(px,py,y):
 o=np.array([10.60+y*math.sin(1.5685),1.605,23.95-y*math.cos(1.5685)]);d=cam_ray(px,py);return o,d
rays=[(px,py) for px,py in [(550,71),(554,67),(560,63),(566,60),(570,57),(578,52),(584,49),(590,46),(597,42),(602,39),(606,36),(613,31),(620,27),(560,69),(582,57),(590,61),(560,79),(572,88),(588,78),(612,101),(620,99),(605,72),(595,72)]]
origins={r:walk_ray(*r,0.)for r in rays}
matches={r:[]for r in rays}
for i in P['instances']:
 x,y,z=i['position']; # preserve all near start models
 if not (4<x<36 and 11<z<38):continue
 m=M[i['model']];p=ROOT/'imports'/m['url'].split('?')[0];j,b=load(p)
 if len(j.get('nodes',[]))!=1:continue
 sc=i.get('scale',[1,1,1]);sc=[sc]*3 if isinstance(sc,(int,float)) else sc;mat=rot(i)@np.diag(sc);off=np.array(i['position'])
 for pi,g in enumerate(j['meshes'][0]['primitives']):
  v,ind,t,n,ar=tridata(j,b,g);T=t@mat.T+off
  nm=j['materials'][g['material']]['name']
  if not len(T):continue
  m0=T.reshape(-1,3).min(0);m1=T.reshape(-1,3).max(0)
  for k,(o,d) in origins.items():
   # bbox intersection slab
   t0=(m0-o)/d;t1=(m1-o)/d
   if max(np.min([t0,t1],0))>min(np.max([t0,t1],0)) or min(np.max([t0,t1],0))<=0:continue
   a=hit(o,d,T)
   if a:
    dist,ti=a;pos=o+d*dist; matches[k].append((dist,i['model'],i.get('label',i.get('landmark')),pi,nm,ti,np.round(pos,4).tolist(),np.round((pos-off)@np.linalg.inv(mat).T,4).tolist()))
# static baked world triangle positions
raw=gzip.decompress((ROOT/'scene.bin.gz').read_bytes());doc=json.load(open(ROOT/'world.json'))
print('world scene',len(raw),doc['vertexBytes'],doc['stride'])
T=np.ndarray((doc['tris']*3,3),dtype='<f4',buffer=raw,offset=0,strides=(28,4)).reshape(-1,3,3).astype('f8')
# filter spatial near
ok=(T[:,:,0].max(1)>10)&(T[:,:,0].min(1)<45)&(T[:,:,2].max(1)>23)&(T[:,:,2].min(1)<36)
TT=T[ok];ids=np.where(ok)[0]
for k,(o,d) in origins.items():
 a=hit(o,d,TT)
 if a:
  dist,ti=a;pos=o+d*dist;matches[k].append((dist,'static-scene','static',None,None,int(ids[ti]),np.round(pos,4).tolist(),None))
for k,v in matches.items():
 v.sort(key=lambda a:a[0]);print(k,v[:2])
Path('roof-screen-ray.json').write_text(json.dumps({str(k):v[:3] for k,v in matches.items()},indent=2)+'\n')
