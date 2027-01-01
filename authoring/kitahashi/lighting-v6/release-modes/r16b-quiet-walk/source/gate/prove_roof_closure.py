import sys,json,gzip,struct,math,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,'../commerce-r16');from detail_inspect import tridata,read
def load(file):
 b=gzip.decompress(Path(file).read_bytes());z=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+z]),b[28+z:]
old,oldB=load('out/kyoto-gate.glb.gz');new,newB=load('roof-fix/kyoto-gate.glb.gz');oldP=old['meshes'][0]['primitives'][7];newP=new['meshes'][0]['primitives'][7];assert oldP==newP and old['materials'][oldP['material']]==new['materials'][newP['material']]
for i in list(oldP['attributes'].values())+[oldP['indices']]:assert np.array_equal(read(old,oldB,i),read(new,newB,i))
def cam_ray(px,py):
 yaw=1.5685;pitch=.1;F=np.array([math.sin(yaw)*math.cos(pitch),math.sin(pitch),-math.cos(yaw)*math.cos(pitch)]);R=np.cross(F,[0,1,0]);R/=np.linalg.norm(R);U=np.cross(R,F);d=F+((px+.5)/640*2-1)*math.tan(math.radians(66)/2)*640/400*R+(1-(py+.5)/400*2)*math.tan(math.radians(66)/2)*U;return d/np.linalg.norm(d)
o=np.array([10.6,1.605,23.95])-np.array([17.395,0,23.74])
def hit(j,b,d,frontonly=True):
 hits=[]
 for i,p in enumerate(j['meshes'][0]['primitives']):
  m=j['materials'][p['material']]
  if m.get('alphaMode','OPAQUE')!='OPAQUE':continue
  _,I,t,N,A=tridata(j,b,p)
  if frontonly and not m.get('doubleSided'):valid=(N@d)<-1e-7
  else:valid=np.ones(len(t),bool)
  x=t[:,0];e1=t[:,1]-x;e2=t[:,2]-x;P=np.cross(np.tile(d,(len(t),1)),e2);D=np.sum(e1*P,axis=1);di=np.divide(1,D,out=np.zeros_like(D),where=abs(D)>1e-9);u=np.sum((o-x)*P,axis=1)*di;Q=np.cross(o-x,e1);v=Q@d*di;R=np.sum(e2*Q,axis=1)*di;sel=np.where(valid&(u>=0)&(v>=0)&((u+v)<=1)&(R>.01)&(abs(D)>1e-9))[0]
  if len(sel):
   k=sel[np.argmin(R[sel])];hits.append(dict(primitive=i,triangle=int(k),material=m['name'],distance=float(R[k]),point=(o+d*R[k]).tolist(),normal=N[k].tolist()))
 return min(hits,key=lambda x:x['distance']) if hits else None
rays=[(550,71),(554,67),(560,63),(566,60),(570,57),(578,52),(584,49),(590,46),(597,42),(602,39),(560,69),(582,57),(590,61)]
out=[]
for px,py in rays:
 d=cam_ray(px,py);a=hit(old,oldB,d);b=hit(new,newB,d)
 out.append(dict(pixel=[px,py],oldFirstActualFrontFace=a,newFirstActualFrontFace=b))
 print((px,py),'before',None if not a else (a['primitive'],a['material'],round(a['distance'],4)),'after',None if not b else (b['primitive'],b['material'],round(b['distance'],4)))
r=json.load(open('roof-fix/receipt.json'));newids={q['primitive']for q in r['components']};attached=0
# New rafter batch starts with exactly 576 triangles (24 rafters each side,
# 12 triangles each), before underside construction faces are appended.
pi=next(q['primitive']for q in r['components'] if 'actual pitched rafter attached to deck underside' in q['tags'])
_,_,T,N,A=tridata(new,newB,new['meshes'][0]['primitives'][pi]);t=T[:576];z=t[:,:,2];y=t[:,:,1];roof=4.0194+(6.585-4.0194)*np.where(z<=7.9,(z-3.515)/(7.9-3.515),(12.665-z)/(12.665-7.9))-.09
residual=abs(y-roof);attached=int(np.sum(residual<2e-6));assert attached>=576*3//2-10
output={'glass48Exact':True,'firstFaceRays':out,'actualRafterContactVertices':attached,'rafterVertexInstances':int(residual.size),'rafterContactToleranceMetres':2e-6,'newPrimitiveIDs':sorted(newids),'oldPrimaryRawSha256':hashlib.sha256(gzip.decompress(Path('out/kyoto-gate.glb.gz').read_bytes())).hexdigest(),'newRawSha256':hashlib.sha256(gzip.decompress(Path('roof-fix/kyoto-gate.glb.gz').read_bytes())).hexdigest()}
Path('roof-fix/roof-proof.json').write_text(json.dumps(output,indent=2)+'\n')
print('actual rafter contact vertices',attached,residual.size,'glass exact')
