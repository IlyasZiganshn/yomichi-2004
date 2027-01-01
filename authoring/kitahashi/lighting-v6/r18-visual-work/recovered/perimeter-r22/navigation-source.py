"""Offline public reachability proof: only actual source ground and visible
collision geometry, plus modeled lot walls/closed gates. No ghost perimeter."""
import numpy as np,json,math,struct,collections,gzip,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt,label
# Grid cell centers at 0.10m. Fixed extent large enough to measure exterior
# leak, not an in-game boundary; exterior paths are explicitly tested.
lo=np.array([-47.,13.0]);hi=np.array([16.,61.]);pitch=.10;W,H=np.round((hi-lo)/pitch).astype(int);shape=(H,W);print('grid',W,H,flush=True)
def glb(path):
 r=Path(path).read_bytes();n=struct.unpack_from('<I',r,12)[0];g=json.loads(r[20:20+n]);b=r[28+n:]
 def acc(i):
  a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];return np.frombuffer(b,dtype='<f4'if a['componentType']==5126 else '<u4',count=a['count']*({'VEC3':3,'SCALAR':1}[a['type']]),offset=v['byteOffset']).reshape(-1,3)
 return np.concatenate([acc(q['attributes']['POSITION'])[acc(q['indices'])]for q in g['meshes'][0]['primitives']]).astype(float)
# Exact ground source triangle arrays from native and placed captures,
# plus the actual engineered road mesh top surfaces.
G=np.load('south-r20/ground-source.npz')['tri'];N=glb('south-r20/junction8-street-links.glb')
n=np.cross(N[:,1]-N[:,0],N[:,2]-N[:,0]);good=n[:,1]>.75*np.linalg.norm(n,axis=1)
T=np.concatenate([G,N[good]])
height=np.full(shape,-np.inf,dtype=np.float32)
for t in T:
 q=t[:,[0,2]];a=np.maximum(0,np.ceil((q.min(0)-lo)/pitch-.5).astype(int));b=np.minimum([W-1,H-1],np.floor((q.max(0)-lo)/pitch-.5).astype(int))
 if np.any(b<a):continue
 x=lo[0]+(np.arange(a[0],b[0]+1)+.5)*pitch;z=lo[1]+(np.arange(a[1],b[1]+1)+.5)*pitch;xx,zz=np.meshgrid(x,z);P=np.stack([xx-q[0,0],zz-q[0,1]],-1);u=q[1]-q[0];v=q[2]-q[0];den=u[0]*v[1]-u[1]*v[0]
 if abs(den)<1e-12:continue
 U=(P[...,0]*v[1]-P[...,1]*v[0])/den;V=(u[0]*P[...,1]-u[1]*P[...,0])/den;m=(U>=-1e-7)&(V>=-1e-7)&(U+V<=1+1e-7)
 y=t[0,1]+U*(t[1,1]-t[0,1])+V*(t[2,1]-t[0,1]);a0=height[a[1]:b[1]+1,a[0]:b[0]+1];a0[m]=np.maximum(a0[m],y[m])
ground=np.isfinite(height);print('source ground',int(ground.sum()),flush=True)
# Exact solid (non-foliage) source material flags from actual R20 physical capture.
s=np.memmap('r20-bake/night/mixed.f32','<f4','r').reshape(-1,12);fi=np.memmap('r20-bake/night/face-info.bin','u1','r').reshape(-1,76);mi=np.ndarray((len(fi),),dtype='<i4',buffer=fi,strides=(76,))
with Path('r20-bake/night/optical-materials.bin').open('rb')as f:
 magic,mats,img,nt=struct.unpack('<4I',f.read(16));assert magic==0x324d484b and nt==len(s);M=np.frombuffer(f.read(mats*248),dtype=np.dtype([('alpha','<i4'),('double','<i4'),('foliage','<i4'),('misc','u1',(236,))]))
validM=(M['foliage']==0)&np.isin(M['alpha'],[0,2,6]);assert mi.max()<mats
# Relocated Aoki shrub is not a sole physical barrier; foliage excluded by
# material flag. Tree trunks and visibly solid planters retained.
O=Image.new('1',(W,H));draw=ImageDraw.Draw(O)
def ij(p):return (p-lo)/pitch-.5
def clip(poly,y,lower):
 if not len(poly):return []
 o=[];a=poly[-1];ok=a[1]>=y if lower else a[1]<=y
 for b in poly:
  yes=b[1]>=y if lower else b[1]<=y
  if yes!=ok:o.append(a+(b-a)*(y-a[1])/(b[1]-a[1]))
  if yes:o.append(b)
  a=b;ok=yes
 return o
obst=0
for start in range(0,len(s),100000):
 t=np.array(s[start:start+100000,:9]).reshape(-1,3,3);mn=t.min(1);mx=t.max(1)
 k=np.flatnonzero((mn[:,0]<hi[0])&(mx[:,0]>lo[0])&(mn[:,2]<hi[1])&(mx[:,2]>lo[1])&(mn[:,1]<2.0)&(mx[:,1]>.02)&validM[mi[start:start+len(t)]])
 for tri in t[k]:
  c=tri[:,[0,2]].mean(0);x,z=np.floor((c-lo)/pitch).astype(int);x=int(np.clip(x,0,W-1));z=int(np.clip(z,0,H-1));g=float(height[z,x])
  if not np.isfinite(g):g=0.
  # A body blocker must extend at least 24cm above actual local ground.
  poly=clip(clip(list(tri),g+.24,True),g+1.6,False)
  if len(poly)<2:continue
  pp=[tuple(ij(p[[0,2]]))for p in poly]
  draw.polygon(pp,fill=1)if len(pp)>=3 else draw.line(pp,fill=1,width=1);obst+=1
print('actual body-height source polygons',obst,flush=True)
sourceObs=np.array(O,dtype=bool)
# Actual new wall faces are represented by their conservative physical thickness,
# not by a naked virtual perimeter. Posts/gates included.
R=json.load(open('perimeter-r22/receipt.json'));F=json.load(open('garden-r21/receipt.json'))
def capsule(a,b,r):
 a=np.array(a);b=np.array(b);d=b-a
 if np.linalg.norm(d)>1e-6:
  d=d/np.linalg.norm(d);n=np.array([-d[1],d[0]])*r
  draw.polygon([tuple(ij(t))for t in [a+n,b+n,b-n,a-n]],fill=1)
 for c in [a,b]:
  x,z=ij(c);s=r/pitch;draw.ellipse([x-s,z-s,x+s,z+s],fill=1)
for q in R['proposedColliders']:capsule(q['a'],q['b'],q['radiusM'])
for q in R['postPositions']:capsule(q,q,.08)
for q in F['proposedColliders']:
 x,z,w,d,*_=q;capsule([x-w/2,z],[x+w/2,z],d/2)
physicalObs=np.array(O,dtype=bool);clearance=distance_transform_edt(~physicalObs)*pitch
# Circle body center must be at least R+half-cell projection from a visible
# surface. 0.21 actual radius, 0.05m raster tolerance, conservative for offline.
radius=.21;free=ground&(clearance>=radius+.03)
# Explicit topology check: new property line data defines only interior/
# exterior classification for offline test, NOT a fake collision boundary.
P=json.load(open('perimeter-r22/plan2.json'))['points'];poly=P+[[13.5,25.75],[-16,25.75]]
I=Image.new('1',(W,H));ImageDraw.Draw(I).polygon([tuple(ij(np.array(p)))for p in poly],fill=1);interior=np.array(I,dtype=bool)
# Old existing walk domain is an open interface, not meaningful exterior
# leakage; exclude that interface from this *offline* flood, without changing
# actual old core gameplay.
world=json.load(open('r20-visual/world.json'));cx=lo[0]+(np.arange(W)+.5)*pitch;cz=lo[1]+(np.arange(H)+.5)*pitch;xx,zz=np.meshgrid(cx,cz)
old=(xx>=-16)&(xx<=16)&(zz<=25.75)&(zz>=-44)
for a,b in zip(world['walkLoop'],world['walkLoop'][1:]):
 a,b=np.array(a),np.array(b);d=b-a;t=np.clip(((xx-a[0])*d[0]+(zz-a[1])*d[1])/(d@d),0,1);old|=(xx-a[0]-t*d[0])**2+(zz-a[1]-t*d[1])**2<3.65**2
for x,z,r in world['extraWalk']:old|=(xx-x)**2+(zz-z)**2<r*r
# 4-connected conservative first pass. Seed actual new route and old lane
# network, no synthetic waypoints allowed to establish physical reachability.
labs,num=label(free&~old);seeds=[[-41,26],[-24,55.5],[-18.8,28.85],[0,28.85],[10.5,28.9],[1.0,48.7]]
seedLabels=[]
for x,z in seeds:
 a,b=np.floor((np.array([x,z])-lo)/pitch).astype(int);seedLabels.append(int(labs[b,a]))
ls=sorted(set(x for x in seedLabels if x));reachable=np.isin(labs,ls);leak=reachable&~interior&~old
print('seed components',seedLabels,'reachable',reachable.sum(),'leak cells',leak.sum(),flush=True)
# Locate physical leakage for correction, not hide with mask.
boundary=interior ^ np.roll(interior,1,0)|interior ^ np.roll(interior,1,1)
# Parenthesize bit masks to match intent.
boundary=(interior^np.roll(interior,1,0))|(interior^np.roll(interior,1,1))
cross=reachable&boundary&~old
# For source boundary crossings only show free exterior-adjacent cells.
outsideNeighbor=(~interior&~old)|np.roll(~interior&~old,1,0)|np.roll(~interior&~old,-1,0)|np.roll(~interior&~old,1,1)|np.roll(~interior&~old,-1,1)
cross&=outsideNeighbor
pts=np.argwhere(cross)
report={'gridPitchM':pitch,'boundsXZ':[lo.tolist(),hi.tolist()],'groundCells':int(ground.sum()),'sourceObstaclePolygons':obst,'bodyRadiusM':radius,'minRasterClearanceM':radius+.03,'seedPoints':seeds,'seedLabels':seedLabels,'reachableCells':int(reachable.sum()),'exteriorLeakCells':int(leak.sum()),'boundaryCrossingPoints':[[float(cx[x]),float(cz[z])]for z,x in pts],'scope':'Offline actual source geometry and physical newly modeled barrier flood; not playable. No fake domain boundary used to restrict flood. Height-aware connected steps and ordinary movement must still pass.'}
Path('perimeter-r22/navigation-source-receipt.json').write_text(json.dumps(report,indent=2))
np.savez_compressed('perimeter-r22/navigation-source.npz',height=height,ground=ground,sourceObs=sourceObs,physicalObs=physicalObs,clearance=clearance,free=free,interior=interior,old=old,reachable=reachable,leak=leak,lo=lo,pitch=pitch)
im=np.zeros((H,W,3),np.uint8);im[:]=[38,40,42];im[ground]=[122,111,91];im[interior&ground]=[141,153,113];im[old]=[78,100,120];im[reachable]=[75,167,142];im[leak]=[235,90,70];im[physicalObs]=[95,43,37];im[cross]=[255,214,24]
I=Image.fromarray(im).resize((W*2,H*2),Image.Resampling.NEAREST);I.save('perimeter-r22/navigation-flood.png')
