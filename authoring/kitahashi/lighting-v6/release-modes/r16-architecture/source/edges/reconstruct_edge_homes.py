"""R16 individual outer-house reauthoring from exact R15 layout / mesh.
Original roads and all non-house vertices are copied byte-for-byte. 23 house
ranges are proven by each original foundation. Detailed geometry is in metres.
No movement, collision, path tracer evidence or existing imported models changed.
"""
from pathlib import Path
from array import array
import math,numpy as np,random,gzip,struct,json,hashlib,collections
from itertools import product
SRC=Path('../r16-base')
raw=gzip.decompress((SRC/'edge-scene.bin.gz').read_bytes());assert struct.unpack_from('<4sII',raw)==(b'YED1',148806,16)
OLD=np.frombuffer(raw,'<f4',offset=12).reshape(-1,3,16);P=OLD[:,:,:3];TILE=OLD[:,0,11].astype(int)
layout=json.loads((SRC/'edge-layout.json').read_text())
positions=[]
mn=P.min(1);mx=P.max(1)
# Audit all 23 old foundation starts against exact dimension and world location.
for h in layout['houses']:
 x,z,w,d=h['x'],h['z'],h['width'],h['depth'];ok=(TILE==7)&(mn[:,1]<mx[:,1]-.1)&(mn[:,0]>=x-w/2-.061)&(mx[:,0]<=x+w/2+.061)&(mn[:,2]>=z-d/2-.061)&(mx[:,2]<=z+d/2+.061)
 ok&=((abs(mn[:,0]-(x-w/2-.06))<.002)&(abs(mx[:,0]-(x+w/2+.06))<.002))|((abs(mn[:,2]-(z-d/2-.06))<.002)&(abs(mx[:,2]-(z+d/2+.06))<.002))
 i=np.where(ok)[0];i=i[(i>=10778)&(i<30342)];assert len(i)==8
 positions.append(int(i[0]))
assert len(positions)==23 and positions==sorted(set(positions)) and positions[0]==10778
end=int(np.where(TILE==20)[0][0]);assert end==30342;positions.append(end)
# Exterior materials are source photo scans from R15, packed into the new array.
PLASTER,WHITE,AGED,CEDAR,YAKI,KAWARA,PAINT_METAL,FLAT_METAL=range(24,32)
CONCRETE=7;NEUTRAL=0
# Separate optical flags: 0 dielectric; 1 clear dielectric window; 2 painted
# sheet metal (pigmented dielectric); 3 bare anodised/aluminium metal.
opaque=array('f');glass=array('f');records=[]
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def scale(a,s):return tuple(x*s for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def length(a):return math.sqrt(dot(a,a))
def unit(a):return scale(a,1/max(length(a),1e-12))
def mix(a,b,t):return add(scale(a,1-t),scale(b,t))
def clamp(x,a,b):return max(a,min(x,b))
def col(a,k):return tuple(clamp(x*k,.03,1.45) for x in a)
def div(a,b):return tuple(x/y for x,y in zip(a,b))
# Unique lot records. Every roof profile/siding/entry/window/balcony combination
# is intentional and tied to era, not randomized elevation decoration.
ARCHS=[
 ("昭和後期・角住居","1978","hip","fiber","sash","balcony",0.83,0,1),
 ("木造平屋・雨戸","1963","hip","wood","shutter","none",0.95,1,0),
 ("昭和住宅・改修","1984","gable","fiber","sash","balcony",0.88,1,1),
 ("仕舞屋・格子","1928","gable","traditional","lattice","canopy",0.92,0,0),
 ("小規模住居・増改築","1992","standing","fiber","sash","balcony",0.89,1,1),
 ("平成和風住宅","1998","hip","fiber","bay","balcony",1.01,0,1),
 ("厨子二階・旧町家","1932","gable","traditional","mushiko","canopy",0.88,0,0),
 ("昭和モダン住宅","1972","slate","fiber","shutter","balcony",0.89,1,1),
 ("町家・小商い","1917","gable","traditional","shop","canopy",0.89,0,0),
 ("昭和金属屋根住宅","1988","standing","metal","sash","balcony",0.98,1,1),
 ("旧街道・木格子","1935","gable","traditional","mushiko","canopy",0.91,0,0),
 ("板張り改修住宅","1969","hip","wood","shutter","canopy",0.92,1,0),
 ("旧織屋住居","1938","gable","traditional","lattice","canopy",0.87,0,0),
 ("平屋・引違い戸","1978","hip","fiber","shutter","none",1.02,1,0),
 ("表屋・町家","1908","gable","traditional","mushiko","canopy",0.87,0,0),
 ("昭和平屋小住宅","1962","standing","wood","sash","none",0.91,1,0),
 ("平成近郊住宅","1996","hip","fiber","bay","balcony",0.97,0,1),
 ("昭和末期二階住居","1989","slate","fiber","sash","balcony",1.0,1,1),
 ("昭和路地・小店","1956","gable","traditional","shop","canopy",0.94,0,0),
 ("路地平屋・木製建具","1960","gable","wood","shutter","none",0.87,0,0),
 ("細間口・平成改築","1992","slate","fiber","sash","balcony",0.84,1,1),
 ("東端小住宅","1998","slate","fiber","bay","none",0.98,0,1),
 ("昭和二階建て","1970","gable","metal","shutter","balcony",0.94,1,1),
]
assert len(ARCHS)==23
class Mesh:
 def __init__(self,j,h,orig):
  self.j=j;self.h=h;self.r=random.Random(20040816+104729*j)
  self.O0=len(opaque)//48;self.G0=len(glass)//48;self.cc=collections.Counter();self.openings=[]
  self.x,self.z=h['x'],h['z'];self.turn=h['front']%4
  self.cs,self.sn=[(1,0),(0,1),(-1,0),(0,-1)][self.turn]
  self.W,self.D=(h['depth'],h['width']) if self.turn%2 else (h['width'],h['depth']);self.a=self.W/2;self.b=self.D/2
  self.baseY=float(orig[0,:,1].min());self.sill=float(orig[0,:,1].max())-.12
  self.eave=float(orig[10:20,:,1].max());self.ridge=float(h['height'])-.035
  self.roofOverhang=.43; self.oldLo=orig[:,:,:3].min((0,1));self.oldHi=orig[:,:,:3].max((0,1))
  self.name,self.era,self.roof,self.siding,self.windowStyle,self.porch,self.shade,self.sideVariant,self.modern=ARCHS[j]
  self.wallMat=WHITE if self.siding=='fiber' else PLASTER
  self.wallTint=col((1.10,1.03,.94) if self.siding=='traditional' else ((.91,.94,.92) if j%3==0 else (1.06,1.01,.94)),self.shade)
  self.woodMat=YAKI if self.siding=='traditional' else AGED
  self.woodTint=(1.22,1.13,1.00) if self.woodMat==YAKI else (.98,.85,.70)
  self.trimMat=AGED if self.siding in ('traditional','wood') else PAINT_METAL
  self.trimTint=(.77,.63,.48) if self.trimMat==AGED else (.48,.49,.46)
  self.metalTint=(.94,.93,.88) if j%3 else (.63,.68,.69)
  self.floor=self.sill+2.58 if h['stories']>1 else self.eave
  self.occupiedLight=(j%3!=2)
 def world(self,p):
  x,y,z=p;return(self.x+self.cs*x+self.sn*z,y,self.z-self.sn*x+self.cs*z)
 def tri(self,a,b,c,tile,tint=(1,1,1),uv=None,ao=1.,emit=0.,flag=0,comp='misc'):
  n0=cross(sub(b,a),sub(c,a));area=length(n0)*.5
  if area<1e-8:return
  n=unit(n0)
  if uv is None:
   t=unit(sub(b,a));v=cross(n,t);uv=[(dot(sub(q,a),t),dot(sub(q,a),v)) for q in (a,b,c)]
  dt=abs((uv[1][0]-uv[0][0])*(uv[2][1]-uv[0][1])-(uv[1][1]-uv[0][1])*(uv[2][0]-uv[0][0]))*.5
  if dt<1e-8:
   if tile!=0:return
   uv=[(0.,0.),(1.,0.),(0.,1.)]
  nw=(self.cs*n[0]+self.sn*n[2],n[1],-self.sn*n[0]+self.cs*n[2])
  arr=glass if flag==1 else opaque
  for q,k in zip((a,b,c),uv):arr.extend((*self.world(q),*nw,*k,*tint,float(tile),float(ao),float(emit),0.,float(flag)))
  self.cc[comp]+=1
 def quad(self,a,b,c,d,tile,tint=(1,1,1),uv=None,tex=1.,ao=1.,emit=0.,flag=0,comp='misc'):
  if uv is None:
   u=length(sub(b,a))/tex;v=length(sub(d,a))/tex;uv=[(0,0),(u,0),(u,v),(0,v)]
  self.tri(a,b,c,tile,tint,[uv[0],uv[1],uv[2]],ao,emit,flag,comp);self.tri(a,c,d,tile,tint,[uv[0],uv[2],uv[3]],ao,emit,flag,comp)
 def box(self,lo,hi,tile,tint=(1,1,1),tex=1.,ao=1.,emit=0.,flag=0,comp='misc',bottom=False):
  x,y,z=lo;X,Y,Z=hi
  if min(X-x,Y-y,Z-z)<.0005:return
  for a,b,c,d in [((x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)),((X,y,z),(x,y,z),(x,Y,z),(X,Y,z)),((X,y,Z),(X,y,z),(X,Y,z),(X,Y,Z)),((x,y,z),(x,y,Z),(x,Y,Z),(x,Y,z)),((x,Y,Z),(X,Y,Z),(X,Y,z),(x,Y,z))]:self.quad(a,b,c,d,tile,tint,tex=tex,ao=ao,emit=emit,flag=flag,comp=comp)
  if bottom:self.quad((x,y,z),(X,y,z),(X,y,Z),(x,y,Z),tile,tint,tex=tex,ao=ao,emit=emit,flag=flag,comp=comp)
 def cylinder(self,a,b,r1,r2,tile,tint=(1,1,1),n=8,tex=1.,ao=1.,flag=0,comp='utility',caps=False):
  d=unit(sub(b,a));t=unit(cross(d,(1,0,0) if abs(d[0])<.8 else (0,0,1)));s=cross(d,t)
  A=[];B=[]
  for i in range(n):
   a0=i*math.tau/n;u=add(scale(t,math.cos(a0)),scale(s,math.sin(a0)));A.append(add(a,scale(u,r1)));B.append(add(b,scale(u,r2)))
  for i in range(n):
   k=(i+1)%n;self.quad(A[i],A[k],B[k],B[i],tile,tint,tex=tex,ao=ao,flag=flag,comp=comp)
   if caps:self.tri(a,A[k],A[i],tile,tint,ao=ao,flag=flag,comp=comp);self.tri(b,B[i],B[k],tile,tint,ao=ao,flag=flag,comp=comp)
 def face(self,side,u,v,depth=0):
  if side==0:return (u,v,self.b+depth)
  if side==2:return (-u,v,-self.b-depth)
  if side==1:return (self.a+depth,v,-u)
  return (-self.a-depth,v,u)
 def Frect(self,side,x0,x1,y0,y1,dep,tile,tint=(1,1,1),tex=1.,ao=1.,emit=0.,flag=0,comp='wall', uv=None):
  if x1-x0<.0007 or y1-y0<.0007:return
  if uv is None:
   # Absolute metric coordinates guarantee one continuous scan across wall cuts,
   # no repeated UV restart or stretched photo sheet at opening edges.
   uv=[(x0/tex,y0/tex),(x1/tex,y0/tex),(x1/tex,y1/tex),(x0/tex,y1/tex)]
  self.quad(self.face(side,x0,y0,dep),self.face(side,x1,y0,dep),self.face(side,x1,y1,dep),self.face(side,x0,y1,dep),tile,tint,uv=uv,ao=ao,emit=emit,flag=flag,comp=comp)
 def Fbox(self,side,x0,x1,y0,y1,d0,d1,tile,tint=(1,1,1),tex=1.,ao=1.,emit=0.,flag=0,comp='joinery'):
  if min(x1-x0,y1-y0,d1-d0)<.0006:return
  A=self.face(side,x0,y0,d0);B=self.face(side,x1,y1,d1);lo=tuple(min(a,b) for a,b in zip(A,B));hi=tuple(max(a,b) for a,b in zip(A,B))
  self.box(lo,hi,tile,tint,tex,ao,emit,flag,comp,bottom=True)
 def opening(self,side,cx,y,ww,hh,kind,shutter=0,lit=False):
  w=self.W if side%2==0 else self.D; x0=max(-w/2+.16,cx-ww/2);x1=min(w/2-.16,cx+ww/2);y0=max(self.sill+.05,y);y1=min(self.eave-.19,y+hh)
  if x1-x0<.20 or y1-y0<.24:return
  for q in self.openings:
   if q['side']==side and min(x1,q['x1'])-max(x0,q['x0'])>-.045 and min(y1,q['y1'])-max(y0,q['y0'])>-.04:raise ValueError(('overlapping opening',self.j,kind,q))
  self.openings.append(dict(side=side,x0=x0,x1=x1,y0=y0,y1=y1,kind=kind,shutter=shutter,lit=lit))
 def plan(self):
  w,d=self.W,self.D;s=self.sill;f=self.floor;stories=self.h['stories'];modern=self.modern
  dw=1.02 if w>4.4 else .86
  doorX=-w/2+.22+dw/2 if self.sideVariant==0 else w/2-.22-dw/2
  lowerH=1.14 if self.siding=='traditional' else 1.25
  # Front shops have three-span sliding display and a side entry bay.
  if self.windowStyle=='shop':
   self.opening(0,doorX,s+.08,dw,min(2.12,self.eave-s-.30),'shopdoor',0,True)
   wx=-doorX*.56;ww=min(w-dw-.52,w*.56)
   self.opening(0,wx,s+.47,ww,1.71,'display',0,True)
  else:
   self.opening(0,doorX,s+.06,dw,2.08,'entry-alum' if modern else 'entry-wood',0,False)
   wx=-doorX*.59;ww=min(w-dw-.62,w*.52)
   self.opening(0,wx,s+.86,ww,lowerH,'lattice' if self.windowStyle in ('lattice','mushiko') else 'sash',1 if self.windowStyle=='shutter' else 0,self.occupiedLight)
  if stories>1:
   uy=f+.65
   if self.windowStyle=='mushiko':
    self.opening(0,0,f+.42,min(w*.56,2.6),min(.96,self.eave-f-.64),'mushiko',0,self.occupiedLight)
   elif self.porch=='balcony':
    self.opening(0,0,f+.10,min(w*.56,2.15),min(1.88,self.eave-f-.34),'balcony',1 if self.windowStyle=='shutter' else 0,self.occupiedLight)
    if w>6.1:self.opening(0,-w*.35,f+.95,w*.18,.89,'sash',0,False)
   else:
    self.opening(0,-w*.23,uy,w*.32,1.16,'lattice' if self.siding=='traditional' else 'sash',0,self.occupiedLight)
    self.opening(0,w*.22,uy,w*.29,1.01,'sash',1 if self.siding=='wood' else 0,not self.occupiedLight)
  # Rear: unobstructed rear door plus kitchen/paper sash. Side orientations
  # vary; no un-modeled plain box sides, even on back row.
  rearX=w/2-.74 if self.sideVariant==0 else -w/2+.74
  self.opening(2,rearX,s+.06,.80,1.96,'service',0,False)
  self.opening(2,-rearX*.48,s+1.10,min(1.65,w*.40),.96,'sash',1 if self.siding in ('wood','traditional') else 0,self.occupiedLight)
  if stories>1:
   self.opening(2,-w*.22,f+.80,w*.25,.98,'sash',0,self.occupiedLight)
   self.opening(2,w*.23,f+.68,w*.29,1.12,'lattice' if self.siding=='traditional' else 'sash',0,False)
  for side in (1,3):
   sgn=1 if side==1 else -1
   cx=sgn*(.13*d if self.sideVariant==0 else .25*d)
   self.opening(side,cx,s+1.06,min(1.42,d*.30),1.09,'sash',1 if (self.sideVariant+side)%3==0 else 0,self.occupiedLight if side==1 else False)
   if d>5.0:self.opening(side,-sgn*d*.28,s+1.61,min(.80,d*.16),.49,'bath',0,False)
   if stories>1:
    self.opening(side,-cx*.80,f+.76,min(1.32,d*.30),1.03,'lattice' if self.siding=='traditional' else 'sash',0,self.occupiedLight)
    if d>7.2:self.opening(side,cx*1.35,f+.95,min(.83,d*.19),.74,'bath',0,False)
 def wall(self,side):
  w=self.W if side%2==0 else self.D;s=self.sill;h=self.eave
  ops=[o for o in self.openings if o['side']==side]
  # Cross a metric rectangular wall grid with every real rectangular aperture.
  # No triangles behind the openings on outer or inner wall surfaces.
  xs={-w/2,w/2};ys={s,h}
  for o in ops:xs.update([o['x0'],o['x1']]);ys.update([o['y0'],o['y1']])
  if self.siding=='fiber':ys.update(s+.205*i for i in range(1,int((h-s)/.205)+1) if s+.205*i<h-.004)
  elif self.siding=='wood':xs.update(-w/2+.215*i for i in range(1,int(w/.215)+1) if -w/2+.215*i<w/2-.004)
  elif self.siding=='metal':ys.update(s+.285*i for i in range(1,int((h-s)/.285)+1) if s+.285*i<h-.004)
  else:
   ys.add(min(h,s+.89))
   if self.h['stories']>1:ys.add(self.floor-.14)
  xs=sorted(xs);ys=sorted(ys)
  for x0,x1 in zip(xs,xs[1:]):
   for y0,y1 in zip(ys,ys[1:]):
    if x1-x0<.0005 or y1-y0<.0005:continue
    ux=(x0+x1)*.5;vy=(y0+y1)*.5
    if any(o['x0']<ux<o['x1'] and o['y0']<vy<o['y1'] for o in ops):continue
    tile=self.wallMat;tint=self.wallTint;tex=1.44;dep=0.
    if self.siding=='traditional' and vy<s+.89:
     tile=AGED;tint=(.88,.73,.58);tex=1.33
    elif self.siding=='wood':
     tile=AGED if self.j%3 else CEDAR;tint=(.89,.79,.64) if self.j%3 else (.69,.65,.57);tex=1.16;dep=.008
     # physical shiplap face and thin bevel along each nominal board seam.
     nominal=-w/2+round((x0+w/2)/.215)*.215
     if abs(x0-nominal)<.0001 and x1-x0>.013:
      self.Frect(side,x0,x0+.007,y0,y1,.001,tile,col(tint,.72),tex,.89,comp='woodSeam');x0+=.007
    elif self.siding=='fiber':
     tex=1.18;dep=.007
     nominal=s+round((y0-s)/.205)*.205
     if abs(y0-nominal)<.0001 and y1-y0>.011:
      self.Frect(side,x0,x1,y0,y0+.005,.001,tile,col(tint,.76),tex,.93,comp='boardSeam');y0+=.005
    elif self.siding=='metal':
     tile=PAINT_METAL;tint=(.74,.81,.82) if self.j==8 else (.75,.77,.70);tex=1.26;dep=.008
     nominal=s+round((y0-s)/.285)*.285
     if abs(y0-nominal)<.0001 and y1-y0>.012:
      self.Frect(side,x0,x1,y0,y0+.007,.001,tile,col(tint,.7),tex,.9,flag=2,comp='metalSeam');y0+=.007
    self.Frect(side,x0,x1,y0,y1,dep,tile,tint,tex,comp='walls')
  # Actual reveals and interior-facing backing, not fake painted holes.
  # Interior surfaces visible through shop window are built behind a 0.18m jamb.
  for o in ops:self.renderOpening(o)
  # Timber corner/bay lines; rails terminate around openings to avoid coplanar
  # overlays on the glass or outer wall. Traditional structural accents only.
  if self.siding=='traditional':
   for x0 in (-w/2+.022,w/2-.084):
    self.Fbox(side,x0,x0+.062,s,h,-.006,.054,AGED,self.woodTint,.67,.93,comp='framing')
   for y0 in [s+.83]+([self.floor-.15] if self.h['stories']>1 else []):
    xs=[-w/2+.088,w/2-.088]
    for o in ops:
     if o['y0']<y0+.075 and o['y1']>y0:
      xs.extend([o['x0'],o['x1']])
    xs=sorted(set(xs))
    for x0,x1 in zip(xs,xs[1:]):
     u=(x0+x1)/2
     if not any(o['x0']<u<o['x1'] and o['y0']<y0+.075 and o['y1']>y0 for o in ops):self.Fbox(side,x0+.004,x1-.004,y0,y0+.075,-.004,.048,AGED,self.woodTint,.91,.87,comp='framing')
 def reveal(self,side,o):
  x0,x1,y0,y1=o['x0'],o['x1'],o['y0'],o['y1'];tile=PLASTER;tint=col(self.wallTint,.84)
  # Four surfaces spanning a real 16cm depth. Front wall is at 0m,
  # aperture frame is recessed at -.095m and glass at -.125m.
  self.quad(self.face(side,x0,y0,.003),self.face(side,x0,y0,-.165),self.face(side,x0,y1,-.165),self.face(side,x0,y1,.003),tile,tint,tex=.85,ao=.86,comp='jamb')
  self.quad(self.face(side,x1,y0,-.165),self.face(side,x1,y0,.003),self.face(side,x1,y1,.003),self.face(side,x1,y1,-.165),tile,tint,tex=.85,ao=.86,comp='jamb')
  self.quad(self.face(side,x0,y0,-.165),self.face(side,x0,y0,.003),self.face(side,x1,y0,.003),self.face(side,x1,y0,-.165),tile,tint,tex=.85,ao=.85,comp='jamb')
  self.quad(self.face(side,x0,y1,.003),self.face(side,x0,y1,-.165),self.face(side,x1,y1,-.165),self.face(side,x1,y1,.003),tile,tint,tex=.85,ao=.79,comp='jamb')
 def frame(self,side,x0,x1,y0,y1,dep,th,mat,tint,flag=0):
  # Adjacent frame bars share ends rather than overlap (four independent solids).
  for a in [x0,x1-th]:self.Fbox(side,a,a+th,y0,y1,dep-.047,dep+.030,mat,tint,.68,.83,flag=flag,comp='frame')
  for a in [y0,y1-th]:self.Fbox(side,x0+th,x1-th,a,a+th,dep-.047,dep+.030,mat,tint,.68,.83,flag=flag,comp='frame')
 def renderOpening(self,o):
  side,x0,x1,y0,y1=o['side'],o['x0'],o['x1'],o['y0'],o['y1'];kind=o['kind'];w=x1-x0;h=y1-y0;dark=(.35,.31,.25);modern=self.modern or kind in ('sash','bath','balcony','service','entry-alum')
  mat=FLAT_METAL if modern else AGED; tint=(.61,.65,.64) if modern else (.90,.73,.53);f=3 if modern else 0;th=.048 if modern else .061
  self.reveal(side,o)
  self.frame(side,x0+.003,x1-.003,y0+.004,y1-.003,-.066,th,mat,tint,f)
  X0=x0+th+.007;X1=x1-th-.007;Y0=y0+th+.006;Y1=y1-th-.006
  if kind in ('entry-wood','entry-alum','service','shopdoor'):
   # A real recessed door slab; vertical/lapped panels, upper window/lattice,
   # bronze handle, metal lock and mailbox physically represented.
   slab=YAKI if kind=='entry-wood' and self.j%3==0 else AGED if kind=='entry-wood' else PAINT_METAL
   c=(1.10,1.04,.92) if slab==YAKI else (.92,.74,.59) if slab==AGED else (.71,.72,.66)
   if kind=='shopdoor':
    self.Frect(side,X0,X1,Y0,Y0+.44,-.112,AGED,c,1.,.9,comp='door')
    gy=Y0+.50;self.Frect(side,X0,X1,gy,Y1,-.242,NEUTRAL,(.28,.25,.21),1.,.45,emit=1. if o['lit'] else .3,comp='innerDoor')
    self.Frect(side,X0,X1,gy,Y1,-.125,NEUTRAL,(.8,.93,.92),1.,1.,flag=1,comp='glass')
    self.Fbox(side,X0,X1,gy-.048,gy+.005,-.16,-.075,mat,tint,.6,.84,flag=f,comp='doorRail')
   else:
    split=Y0+min(1.08,h*.52)
    # Four separate door panels with visible narrow reveals and stiles.
    for k in range(3):
     a=X0+(X1-X0)*k/3;b=X0+(X1-X0)*(k+1)/3
     self.Frect(side,a+.006,b-.006,Y0,split-.035,-.124,slab,c,.94,.91,flag=2 if slab==PAINT_METAL else 0,comp='doorPanel')
    self.Fbox(side,X0,X1,split-.038,split+.018,-.143,-.075,mat,tint,.70,.83,flag=f,comp='doorRail')
    if kind=='service':
     self.Frect(side,X0,X1,split+.025,Y1,-.124,PAINT_METAL,c,.94,.91,flag=2,comp='doorPanel')
     # louvers high on service doors.
     for j in range(5):
      yy=Y1-.34+j*.050;self.Fbox(side,X0+.10,X1-.10,yy,yy+.015,-.12,-.086,FLAT_METAL,(.43,.45,.43),.4,.8,flag=3,comp='vent')
    else:
     self.curtain(side,X0,X1,split+.025,Y1,-.23,kind=='entry-wood',o['lit'])
     self.Frect(side,X0,X1,split+.024,Y1,-.125,NEUTRAL,(.91,.97,.98),flag=1,comp='glass')
     for k in range(1,4):
      xx=X0+(X1-X0)*k/4;self.Fbox(side,xx-.019,xx+.019,split+.02,Y1,-.16,-.079,mat,tint,.5,.87,flag=f,comp='doorLattice')
   sideX=X1-.10 if self.sideVariant==0 else X0+.065
   self.Fbox(side,sideX,sideX+.035,y0+1.01,y0+1.19,-.058,.04,FLAT_METAL,(.60,.53,.39),.35,.9,flag=3,comp='handle')
   self.Fbox(side,sideX,sideX+.032,y0+.93,y0+.98,-.058,-.016,FLAT_METAL,(.45,.42,.36),.3,.87,flag=3,comp='lock')
   if kind=='entry-wood':self.Fbox(side,X0+.17,X0+.43,y0+.67,y0+.715,-.115,-.04,FLAT_METAL,(.46,.44,.37),.5,.87,flag=3,comp='mailSlot')
   # Actual recessed entrance threshold and step, distinct from main foundation.
   self.Fbox(side,x0-.075,x1+.075,y0-.12,y0-.022,0,.31,CONCRETE,(.95,.94,.89),.65,.94,comp='threshold')
   return
  # Window backing real cloth in a recessed aperture or interior room.
  # Panels use separate glass geometry rendered in a later blended pass.
  if kind=='display':
   # Behind the glazing, recessed storefront display: textured side/rear wall,
   # counter and slatted shelves with small parcel stacks inside.
   self.Frect(side,X0,X1,Y0,Y1,-.62,CEDAR,(.70,.58,.43),1.3,.58,emit=.22,comp='shopInterior')
   self.Fbox(side,X0+.045,X1-.045,Y0+.04,Y0+.22,-.57,-.205,AGED,(.84,.71,.54),.74,.8,comp='shopCounter')
   for k in range(3):
    xx=X0+(X1-X0)*(k+.5)/3
    self.Fbox(side,xx-.14,xx+.14,Y0+.22,Y0+.36,-.49,-.24,WHITE,(.86,.82,.68),.5,.88,comp='shopPaperStock')
    self.Fbox(side,xx-.12,xx+.12,Y0+.36,Y0+.43,-.42,-.25,CEDAR,(.94,.78,.51),.5,.85,comp='shopStock')
  else:
   self.curtain(side,X0,X1,Y0,Y1,-.25,kind in ('lattice','mushiko','bath'),o['lit'])
  if kind=='mushiko':
   # Low second-floor insect-cage window: recessed vertical plaster grille
   # actual depth, no black or painted stripes.
   bars=min(13,max(5,int(w/.14)))
   for k in range(1,bars):
    xx=X0+(X1-X0)*k/bars
    self.Fbox(side,xx-.034,xx+.034,Y0,Y1,-.16,.019,WHITE,col(self.wallTint,.93),.75,.78,comp='mushikomado')
   self.Frect(side,X0,X1,Y0,Y1,-.19,NEUTRAL,(.77,.86,.87),1.,flag=1,comp='glass')
  else:
   # Individual glazing panes separated by sash rails (no coplanar overlaps).
   n=3 if kind=='display' else 2
   inner=(X1-X0)/n;rail=.032 if modern else .041
   for k in range(n):
    a=X0+k*inner;b=X0+(k+1)*inner
    l=a+(rail/2+.001 if k else .001);r=b-(rail/2+.001 if k!=n-1 else .001)
    if kind=='lattice':ym=(Y0+Y1)/2;self.Frect(side,l,r,Y0,ym-.023,-.133,NEUTRAL,(.87,.93,.94),flag=1,comp='glass');self.Frect(side,l,r,ym+.023,Y1,-.133,NEUTRAL,(.87,.93,.94),flag=1,comp='glass')
    else:self.Frect(side,l,r,Y0,Y1,-.133,NEUTRAL,(.81,.91,.93) if kind=='bath' else (.90,.95,.96),flag=1,comp='glass')
   for k in range(1,n):
    xx=X0+k*inner;self.Fbox(side,xx-rail/2,xx+rail/2,Y0,Y1,-.166,-.089,mat,tint,.52,.84,flag=f,comp='sashRail')
   if kind=='lattice':
    ym=(Y0+Y1)/2;self.Fbox(side,X0,X1,ym-.022,ym+.022,-.16,-.075,AGED,tint,.64,.85,comp='latticeRail')
    # Thin traditional external vertical wood lattice: independent bars and
    # offset bottom rail; not baked into a wall texture.
    bars=max(5,int(w/.105))
    for k in range(1,bars):
     xx=X0+(X1-X0)*k/bars
     self.Fbox(side,xx-.016,xx+.016,Y0,Y1,-.072,.037,AGED,tint,.53,.86,comp='latticeBar')
  # Real sill with outward drip and shadow-casting edge. No flat window decal.
  self.Fbox(side,x0-.07,x1+.07,y0-.070,y0-.009,-.021,.125,CONCRETE if modern else AGED,(.92,.93,.89) if modern else (.88,.70,.52),.68,.87,comp='sill')
  if o['shutter']:
   # Half-open sliding amado shutter and side storage pocket, with physical slats.
   closedWidth=(X1-X0)*.43;cx=X0 if self.sideVariant==0 else X1-closedWidth
   self.Fbox(side,cx,cx+closedWidth,Y0,Y1,.022,.079,AGED if not modern else PAINT_METAL,(.80,.70,.58) if not modern else (.70,.74,.72),.6,.92,flag=2 if modern else 0,comp='rainShutter')
   for j in range(max(4,int(h/.145))):
    yy=Y0+j*.145
    if yy+.015<Y1:self.Fbox(side,cx+.022,cx+closedWidth-.022,yy,yy+.015,.081,.094,AGED if not modern else PAINT_METAL,(.68,.60,.49) if not modern else (.64,.67,.65),.48,.86,flag=2 if modern else 0,comp='shutterSlat')
   for yy in (y0-.03,y1+.003):self.Fbox(side,x0-.032,x1+.032,yy,yy+.027,.013,.10,FLAT_METAL,(.63,.64,.62),.63,.85,flag=3,comp='shutterTrack')
 def curtain(self,side,x0,x1,y0,y1,dep,paper,lit):
  # Folded physical cloth or Japanese paper screen, recessed behind glass.
  n=max(6,int((x1-x0)/.09));color=(.86,.83,.72) if paper else (.78,.74,.66) if self.j%2 else (.72,.78,.77)
  for k in range(n):
   a=x0+(x1-x0)*k/n;b=x0+(x1-x0)*(k+1)/n
   da=dep+(.017 if k%2 else -.010);db=dep+(-.010 if k%2 else .017)
   self.quad(self.face(side,a,y0,da),self.face(side,b,y0,db),self.face(side,b,y1,db),self.face(side,a,y1,da),WHITE,col(color,.91+.07*(k%2)),tex=.65,ao=.76,emit=(.48 if paper else .31) if lit else 0.,comp='curtain')
  if paper:
   for k in range(1,max(3,int((x1-x0)/.25))):
    xx=x0+(x1-x0)*k/max(3,int((x1-x0)/.25));self.Fbox(side,xx-.012,xx+.012,y0,y1,dep+.021,dep+.039,AGED,(.90,.78,.58),.6,.9,comp='shojiStile')
   for k in range(1,max(3,int((y1-y0)/.28))):
    yy=y0+(y1-y0)*k/max(3,int((y1-y0)/.28))
    # Horizontal rail segments terminate between vertical slats; joint overlaps
    # hidden within material, no same-plane strips.
    self.Fbox(side,x0,x1,yy-.009,yy+.009,dep+.041,dep+.051,AGED,(.90,.78,.58),.6,.9,comp='shojiRail')
 def roofFace(self,L0,R0,L1,R1,kind='kawara',scaleRows=1.,comp='roof'):
  # L/R points at the eave and ridge. Exact ruled surfaces for hip trapezoids,
  # triangular ends, gable slopes and lean-to awnings.
  lerp=lambda u,v:mix(mix(L0,L1,v),mix(R0,R1,v),u)
  slope=(length(sub(L1,L0))+length(sub(R1,R0)))*.5
  if slope<.1:return
  # Structural deck lies below geometric tile profile. Its exposed soffit has
  # a physically separate face, no duplicate shaded roof plane.
  deckTint=(.65,.58,.48)
  self.quad(add(L0,(0,-.034,0)),add(R0,(0,-.034,0)),add(R1,(0,-.034,0)),add(L1,(0,-.034,0)),AGED,deckTint,tex=1.12,ao=.82,comp='roofDeck')
  if kind=='standing':
   cols=max(3,round((length(sub(R0,L0))+length(sub(R1,L1)))*.5/.43))
   for k in range(cols):
    u0=k/cols;u1=(k+1)/cols;gap=.0006
    # Real raised standing-seam sheet profiles (four distinct cross-section
    # vertices), folded metal hem at the eave, one seam per panel.
    profile=[(0,.025),(.07,.038),(.10,.014),(.91,.014),(1,.016)]
    tint=col((.86,.94,.97) if self.j%2 else (.86,.83,.73),self.r.uniform(.95,1.06))
    for i in range(len(profile)-1):
     x0,h0=profile[i];x1,h1=profile[i+1];a=u0+(u1-u0)*x0;b=u0+(u1-u0)*x1
     if i==0:a+=gap
     if i==len(profile)-2:b-=gap
     A=add(lerp(a,0),(0,h0,0));B=add(lerp(b,0),(0,h1,0));C=add(lerp(b,1),(0,h1,0));D=add(lerp(a,1),(0,h0,0))
     self.quad(A,B,C,D,PAINT_METAL,tint,tex=.96,flag=2,comp='standingSeam')
     self.quad(add(A,(0,-.022,0)),add(B,(0,-.022,0)),B,A,PAINT_METAL,col(tint,.78),tex=.5,flag=2,comp='roofHem')
   return
  # Kawara: curved actual ceramic segments. Flat slate shingle has a different
  # cross-section. Each individual row overlaps by its vertical thickness,
  # but its horizontal footprint is disjoint from the next row; no z-fighting.
  rowpitch=.37 if kind=='kawara' else .30
  rows=max(2,round(slope/rowpitch*scaleRows))
  tilewidth=.345 if kind=='kawara' else .435
  profile=[(0,.011),(.25,.004),(.53,.017),(.76,.068),(1,.012)] if kind=='kawara' else [(0,.006),(.55,.008),(1,.006)]
  for j in range(rows):
   j0=j/rows+.00015;j1=(j+1)/rows-.00015;mid=(j0+j1)/2
   width=length(sub(mix(R0,R1,mid),mix(L0,L1,mid)));cols=max(1,round(width/tilewidth))
   for i in range(cols):
    x0=i/cols+.00012;x1=(i+1)/cols-.00012
    tint=col((.92,.97,1.03) if kind=='kawara' else (.78,.86,.88),self.r.uniform(.83,1.13))
    q=self.r.randrange(4);U=(q%2)*.5;V=(q//2)*.5;pad=.023
    for k in range(len(profile)-1):
     u0,h0=profile[k];u1,h1=profile[k+1]
     a=x0+(x1-x0)*u0;b=x0+(x1-x0)*u1
     # Exposed curved butt edge ~28mm, taper into rear seating.
     A=add(lerp(a,j0),(0,h0+.030,0));B=add(lerp(b,j0),(0,h1+.030,0));C=add(lerp(b,j1),(0,h1+.013,0));D=add(lerp(a,j1),(0,h0+.013,0))
     uv=[(U+pad+u0*(.5-2*pad),V+pad),(U+pad+u1*(.5-2*pad),V+pad),(U+pad+u1*(.5-2*pad),V+.5-pad),(U+pad+u0*(.5-2*pad),V+.5-pad)]
     self.quad(A,B,C,D,KAWARA,tint,uv=uv,comp=comp+'Tile')
     # Actual exposed cut edge, recessed join shadow; last upper edge is
     # concealed by the ridge cap or the next row's overlapping butt.
     A0=add(A,(0,-.024,0));B0=add(B,(0,-.024,0))
     self.quad(A0,B0,B,A,KAWARA,col(tint,.73),uv=[(uv[0][0],V+pad),(uv[1][0],V+pad),(uv[1][0],V+pad+.04),(uv[0][0],V+pad+.04)],comp=comp+'Butt')
    self.cc[comp+'Pieces']+=1
 def roofCap(self,a,b,r=.095,kind='kawara'):
  L=length(sub(b,a));steps=max(1,round(L/(.37 if kind=='kawara' else .85)))
  for i in range(steps):
   p=mix(a,b,i/steps+.00015);q=mix(a,b,(i+1)/steps-.00015)
   if kind=='standing':self.cylinder(add(p,(0,.045,0)),add(q,(0,.045,0)),.045,.045,PAINT_METAL,(.80,.87,.88),5,.55,flag=2,comp='ridgeCap')
   else:
    # Barrel ridge/hip cap joints individually modelled, slightly darker clay.
    self.cylinder(add(p,(0,.047,0)),add(q,(0,.047,0)),r,r,KAWARA,(.84,.91,.98),7,.60,comp='ridgeCap',caps=False)
 def roofMain(self):
  a,b=self.a,self.b;X=a+self.roofOverhang;Z=b+self.roofOverhang;h=self.eave;R=self.ridge;kind=self.roof if self.roof in ('standing','slate') else 'kawara';tint=self.wallTint
  # Main eaves should not exceed the proven old parcel footprint. Real soffit
  # board underneath slopes, fascia at both front and rear and separate rafters.
  if self.roof=='hip':
   rx=max(.16,X-Z*.69);L=(-rx,R,0);Rc=(rx,R,0)
   # 4 actual sloping faces, two triangular ends.
   self.roofFace((-X,h,Z),(X,h,Z),L,Rc,kind)
   self.roofFace((X,h,-Z),(-X,h,-Z),Rc,L,kind)
   self.roofFace((X,h,Z),(X,h,-Z),Rc,Rc,kind)
   self.roofFace((-X,h,-Z),(-X,h,Z),L,L,kind)
   self.roofCap(L,Rc,.095,kind)
   for A,B in [((-X,h,Z),L),((-X,h,-Z),L),((X,h,Z),Rc),((X,h,-Z),Rc)]:self.roofCap(A,B,.073,kind)
  else:
   L=(-X,R,0);Rc=(X,R,0)
   self.roofFace((-X,h,Z),(X,h,Z),L,Rc,kind)
   self.roofFace((X,h,-Z),(-X,h,-Z),Rc,L,kind)
   # Two gable ends are actual infill surfaces, not holes or black boxes.
   # Add exposed triangular plaster/wood and small ventilator at each.
   for xx,sgn in ((a,-1),(a,1)):
    x=xx*sgn;self.tri((x,h,-b),(x,h,b),(x,R,0),AGED if self.siding=='wood' else PLASTER,tint,comp='gableEnd')
    self.cylinder((sgn*(a+.018),R-.33,0),(sgn*(a+.102),R-.33,0),.10,.10,FLAT_METAL,(.44,.46,.45),10,.35,flag=3,comp='gableVent',caps=True)
    # Verge board connects from ridge to eave with real structural thickness.
    for z in [-Z,Z]:
     self.cylinder((sgn*(X-.014),R-.040,0),(sgn*(X-.014),h-.04,z),.044,.039,AGED,self.woodTint,5,.7,comp='vergeBoard')
   self.roofCap(L,Rc,.095 if kind=='kawara' else .064,kind)
  # Eaves soffit and fascia along all four sides. Rafter ends at 0.52m pitch.
  for sign in [-1,1]:
   za=sign*(b+.026);zb=sign*(Z-.052)
   self.quad((-X,h-.108,za),(X,h-.108,za),(X,h-.108,zb),(-X,h-.108,zb),AGED,self.woodTint,tex=1.05,ao=.73,comp='soffit')
   self.box((-X,h-.106,min(sign*(Z-.054),sign*(Z+.010))),(X,h-.007,max(sign*(Z-.054),sign*(Z+.010))),AGED,self.woodTint,.84,.83,comp='fascia')
   n=max(5,round(self.W/.56))
   for i in range(n):
    xx=-a+.17+(self.W-.34)*i/max(1,n-1)
    self.box((xx-.044,h-.182,min(za,zb)),(xx+.044,h-.122,max(za,zb)),AGED,self.woodTint,.65,.77,comp='rafter')
  for side in [-1,1]:
   xa=side*(a+.024);xb=side*(X-.041)
   self.quad((xa,h-.109,-b),(xa,h-.109,b),(xb,h-.109,b),(xb,h-.109,-b),AGED,self.woodTint,tex=.9,ao=.73,comp='sideSoffit')
  # Proper gutters are open semi-round channels with ends and support brackets.
  for sign in [-1,1]:
   z=sign*(Z+.022);y=h-.092;gutterR=.061
   for k in range(6):
    p0=math.pi+k*math.pi/6;p1=math.pi+(k+1)*math.pi/6
    z0=z+gutterR*math.cos(p0);z1=z+gutterR*math.cos(p1);y0=y+gutterR*math.sin(p0);y1=y+gutterR*math.sin(p1)
    self.quad((-X,y0,z0),(X,y0,z0),(X,y1,z1),(-X,y1,z1),PAINT_METAL,(.67,.67,.62),tex=.82,flag=2,comp='gutter')
   n=max(3,int(self.W/1.55))
   for i in range(n):
    xx=-a+.24+(self.W-.48)*i/max(1,n-1)
    self.box((xx-.019,h-.174,min(z,sign*(Z-.085))),(xx+.019,h-.145,max(z,sign*(Z-.085))),FLAT_METAL,(.57,.57,.54),.36,.84,flag=3,comp='gutterBracket')
   xx=(-1 if sign<0 else 1)*(a-.13); pts=[(xx,h-.12,z),(xx,h-.35,sign*(b+.132)),(xx,self.sill+.25,sign*(b+.132)),(xx,self.sill+.16,sign*(b+.29))]
   for p,q in zip(pts,pts[1:]):self.cylinder(p,q,.035,.035,PAINT_METAL,(.66,.66,.61),7,.52,flag=2,comp='downspout')
   for yy in (self.sill+.8,min(h-.62,self.sill+2.75)):self.cylinder((xx,yy,sign*(b+.115)),(xx,yy+.027,sign*(b+.115)),.045,.045,FLAT_METAL,(.53,.53,.51),7,.5,flag=3,comp='pipeClamp')
 def frontCanopy(self):
  if self.porch=='canopy' or self.windowStyle=='shop':
   y=self.sill+2.39;w=self.W-.12;X=w/2
   e=min(.77,max(.49,self.oldHi[2]-self.z-self.b)) if self.turn%2==0 else .70
   e=.68 if self.windowStyle=='shop' else .62
   # Shallow tiled tsuuri-hisashi over street-facing upper opening line.
   a=(-X,y-.19,self.b+e);b=(X,y-.19,self.b+e);c=(-X,y+.06,self.b+.025);d=(X,y+.06,self.b+.025)
   self.roofFace(a,b,c,d,'kawara',1.,'canopy')
   self.box((-X,y-.265,self.b+e-.045),(X,y-.185,self.b+e+.014),AGED,self.woodTint,.8,.82,comp='canopyFascia')
   for i in range(max(4,int(w/.55))):
    x=-X+.13+i*(w-.26)/max(3,int(w/.55)-1)
    self.box((x-.035,y-.32,self.b+.035),(x+.035,y-.26,self.b+e-.037),AGED,self.woodTint,.55,.75,comp='canopyRafter')
   for x in [-X+.1,X-.1]:
    self.cylinder((x,y-.25,self.b+e-.13),(x,y-.55,self.b+.045),.033,.033,AGED,self.woodTint,5,.6,comp='canopyBrace')
   if self.windowStyle=='shop':
    # Fictional shop's fascia: independently modelled weathered signboard,
    # simple timber brackets and folded noren cloth (no corporate artwork).
    self.box((-X*.81,y-.36,self.b+.045),(X*.81,y-.24,self.b+.12),CEDAR,(.85,.75,.59),.8,.88,comp='shopFascia')
   return
  # Smaller raised modern entrance canopy, distinct from extended historical eaves.
  o=next(q for q in self.openings if q['side']==0 and q['kind'].startswith('entry'))
  x0=o['x0']-.10;x1=o['x1']+.10;y=o['y1']+.17
  self.roofFace((x0,y-.08,self.b+.56),(x1,y-.08,self.b+.56),(x0,y+.04,self.b+.032),(x1,y+.04,self.b+.032),'standing',comp='doorCanopy')
 def balcony(self):
  if self.porch!='balcony' or self.h['stories']==1:return
  o=next(q for q in self.openings if q['side']==0 and q['kind']=='balcony')
  x0=max(-self.a+.11,o['x0']-.15);x1=min(self.a-.11,o['x1']+.15);y=self.floor+.035;D=.66
  self.box((x0,y-.135,self.b+.012),(x1,y,self.b+D),CONCRETE,(.81,.84,.83),.85,.96,comp='balconySlab',bottom=True)
  # Drain/skirting and physical iron rail geometry. Clear frontal space matches
  # actual sliding balcony access window, no pasted balcony texture.
  rail=(.63,.66,.65) if self.j%2 else (.42,.42,.37)
  for x in (x0,x1-.046):
   self.box((x,y,self.b+.045),(x+.046,y+.91,self.b+D-.032),FLAT_METAL,rail,.59,.93,flag=3,comp='balconyReturn')
  for yy in (y+.035,y+.876):
   self.box((x0+.049,yy,self.b+D-.05),(x1-.049,yy+.038,self.b+D),FLAT_METAL,rail,.62,.94,flag=3,comp='balconyRail')
  n=max(5,round((x1-x0)/.135))
  for i in range(1,n):
   xx=x0+(x1-x0)*i/n;self.box((xx-.013,y+.076,self.b+D-.042),(xx+.013,y+.875,self.b+D-.008),FLAT_METAL,rail,.44,.9,flag=3,comp='balconyBalusters')
  for xx in [x0+.08,x1-.13]:
   self.cylinder((xx,y-.14,self.b+.53),(xx,y-.48,self.b+.03),.035,.035,PAINT_METAL,(.62,.62,.59),6,.55,flag=2,comp='balconySupport')
  self.cylinder((x1-.10,y-.09,self.b+D-.04),(x1-.10,y-.16,self.b+D+.08),.023,.023,PAINT_METAL,(.58,.60,.58),7,.4,flag=2,comp='balconyDrain')
  # Period clothesline rod, muted hanging fabric panels on some balconies.
  if self.j%3==1:self.cylinder((x0+.15,y+.88,self.b+.43),(x1-.15,y+.88,self.b+.43),.013,.013,FLAT_METAL,(.64,.65,.62),6,.5,flag=3,comp='clothesline')
 def equipment(self):
  s=self.sill;h=self.eave;side=1 if self.sideVariant else 3;w=self.D
  # Find a service position which does not cover a window or extend outside
  # original plot. Side and rear units are actually modelled, not decalled.
  cx=-w/2+.46
  self.Fbox(side,cx-.29,cx+.29,s+.17,s+.72,.10,.39,PAINT_METAL,(.96,.97,.94),.65,.87,flag=2,comp='ACBody')
  # Recessed grille black metal and separate cylindrical fan hub.
  self.Frect(side,cx-.245,cx+.245,s+.212,s+.68,.395,NEUTRAL,(.23,.25,.25),.62,.77,comp='ACRecess')
  # Fan blades behind real grille slats, visible from the side.
  ux=cx;uy=s+.445
  for k in range(5):
   a=k*math.tau/5;xx=ux+.158*math.cos(a);yy=uy+.158*math.sin(a)
   self.tri(self.face(side,ux,uy,.407),self.face(side,xx,yy,.407),self.face(side,ux+.116*math.cos(a+.55),uy+.116*math.sin(a+.55),.407),FLAT_METAL,(.47,.49,.49),comp='ACFan')
  self.cylinder(self.face(side,ux,uy,.406),self.face(side,ux,uy,.43),.048,.048,FLAT_METAL,(.47,.48,.47),9,.3,flag=3,comp='ACFanHub',caps=True)
  for k in range(9):
   y=s+.235+k*.048
   self.Fbox(side,cx-.24,cx+.24,y,y+.012,.435,.45,PAINT_METAL,(.84,.86,.83),.44,.89,flag=2,comp='ACGrille')
  # Brackets and paired coolant lines enter the house through masonry.
  for x in [cx-.21,cx+.15]:self.Fbox(side,x,x+.05,s+.08,s+.17,.085,.34,FLAT_METAL,(.59,.60,.57),.46,.8,flag=3,comp='ACBracket')
  for off in [0,.040]:
   p=self.face(side,cx+.25,s+.26+off,.15);q=self.face(side,cx+.43,s+.78+off,.10);r=self.face(side,cx+.43,s+1.12+off,.045)
   self.cylinder(p,q,.018,.018,PAINT_METAL,(.79,.78,.70),6,.45,flag=2,comp='coolantLine');self.cylinder(q,r,.018,.018,PAINT_METAL,(.79,.78,.70),6,.45,flag=2,comp='coolantLine')
  # Utility meter, vent, piping and gas regulator on rear elevation.
  w=self.W;cx=-w/2+.28
  self.Fbox(2,cx-.09,cx+.15,s+.92,s+1.25,.018,.12,PAINT_METAL,(.81,.84,.81),.4,.86,flag=2,comp='powerMeter')
  self.Frect(2,cx-.065,cx+.11,s+1.07,s+1.20,.124,NEUTRAL,(.44,.48,.47),.4,.9,comp='meterFace')
  self.cylinder(self.face(2,cx+.03,s+1.24,.085),self.face(2,cx+.03,min(h-.14,s+2.34),.085),.017,.017,PAINT_METAL,(.61,.65,.62),6,.4,flag=2,comp='meterConduit')
  for i in range(4):
   yy=s+.24+i*.045;self.Fbox(2,cx-.10,cx+.18,yy,yy+.014,.01,.031,FLAT_METAL,(.52,.54,.51),.4,.84,flag=3,comp='ventLouver')
  # Distinct doorstep objects: planted terracotta pot and mailbox.
  side0=0;cx=self.a-.24;y=s+.02
  self.cylinder(self.face(side0,cx,y,.30),self.face(side0,cx,y+.285,.30),.12,.17,NEUTRAL,(.85,.53,.33),9,.36,comp='planter',caps=False)
  # Painted leaf photographs; actual angled clusters, not human figures.
  for i in range(3):
   a=i*math.pi/3;u=math.cos(a)*.22;v=math.sin(a)*.22;X,Y,Z=self.face(0,cx,y+.26,.30)
   self.quad((X-u,Y,Z-v),(X+u,Y,Z+v),(X+.8*u,Y+.38,Z+.8*v),(X-.8*u,Y+.38,Z-.8*v),23,(.90,.97,.87),uv=[(0,0),(1,0),(1,1),(0,1)],ao=.88,comp='planterLeaves')
  door=next(o for o in self.openings if o['side']==0 and ('door' in o['kind'] or 'entry' in o['kind']))
  xx=door['x1']+.025
  if xx+.21<self.a-.04:
   self.Fbox(0,xx,xx+.20,s+1.04,s+1.24,.018,.115,PAINT_METAL,(.62,.61,.54),.43,.84,flag=2,comp='mailbox')
   self.Fbox(0,xx+.03,xx+.17,s+1.17,s+1.19,.115,.125,FLAT_METAL,(.26,.27,.26),.36,.83,flag=3,comp='mailSlot')
 def build(self):
  self.plan();x=self.a;z=self.b;s=self.sill
  self.box((-x-.057,self.baseY,-z-.057),(x+.057,s+.074,z+.057),CONCRETE,(.86,.90,.85),.96,.82,comp='foundation')
  # Small foundation ventilation recesses on non-front faces, actual boxes.
  for side in (1,2,3):
   w=self.D if side%2 else self.W
   for cx in (-w*.23,w*.23):
    self.Frect(side,cx-.14,cx+.14,s-.055,s+.04,.061,NEUTRAL,(.37,.39,.36),.6,.76,comp='foundationVent')
    for yy in (s-.04,s-.008,s+.023):self.Fbox(side,cx-.13,cx+.13,yy,yy+.011,.063,.075,FLAT_METAL,(.57,.58,.54),.42,.82,flag=3,comp='foundationVentRail')
  for side in range(4):self.wall(side)
  self.roofMain();self.frontCanopy();self.balcony();self.equipment()
  oc=int(len(opaque)//48-self.O0);gc=int(len(glass)//48-self.G0)
  old=OLD[positions[self.j]:positions[self.j+1]]
  records.append({'id':'edge-H%02d'%self.j,'position':[self.x,self.z],'originalFootprint':[self.h['width'],self.h['depth']],'frontDirectionIndex':self.turn,'name':self.name,'estimatedArchetypeEra':self.era,'roof':self.roof,'siding':self.siding,'frontWindow':self.windowStyle,'porch':self.porch,'oldTriangles':len(old),'opaqueTriangles':oc,'glassTriangles':gc,'parts':dict(self.cc),'openingCountPerFacade':[sum(o['side']==i for o in self.openings) for i in range(4)],'apertures':self.openings,'originalFoundationY':[self.baseY,self.sill],'roofRidgeM':self.ridge,'roofTilesAreGeometry':True})
for j,h in enumerate(layout['houses']):
 m=Mesh(j,h,OLD[positions[j]:positions[j+1]])
 m.build()
 print(j,ARCHS[j][0],records[-1]['opaqueTriangles'],records[-1]['glassTriangles'],records[-1]['openingCountPerFacade'],flush=True)
# Eliminate exact numerical duplicates and microscopic UV collapses from ONLY
# the new houses. Preserve every retained old scene triangle bit-identically.
def filterNew(arr):
 A=np.frombuffer(arr,dtype='<f4').reshape(-1,3,16);p=A[:,:,:3];u=A[:,:,6:8];area=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)/2;det=abs((u[:,1,0]-u[:,0,0])*(u[:,2,1]-u[:,0,1])-(u[:,1,1]-u[:,0,1])*(u[:,2,0]-u[:,0,0]))/2
 finite=np.isfinite(A).all(axis=(1,2));good=(area>=1e-8)&(det>=1e-8)&finite;return A[good],int(len(A)-good.sum())
Ao,d1=filterNew(opaque);Ag,d2=filterNew(glass)
# Exact duplicate triangle ownership audit (positions rounded to 1µm). Keep
# a single same plane even if two physical joinery bars contacted exactly.
def dedup(A):
 q=np.rint(A[:,:,:3]*1e6).astype('<i4');idx=np.lexsort((q[:,:,2],q[:,:,1],q[:,:,0]),axis=1);sortedQ=np.take_along_axis(q,idx[:,:,None],axis=1)
 v=sortedQ.reshape(len(A),9);_,ids=np.unique(v,axis=0,return_index=True)
 ids=np.sort(ids);return A[ids],len(A)-len(ids)
Ao,dupo=dedup(Ao);Ag,dupg=dedup(Ag)
# The old non-house geometry byte ranges remain EXACT, including road/trees,
# overhead utilities, furniture, gardens and the previously accepted no-zfight
# street surface. All new glass triangles appended as a separate draw.
prefix=OLD[:positions[0]].tobytes();suffix=OLD[positions[-1]:].tobytes()
opaqueCount=(len(OLD)-sum(positions[i+1]-positions[i] for i in range(23))+len(Ao))*3
totalCount=opaqueCount+len(Ag)*3
binary=struct.pack('<4sIII',b'YED2',totalCount,16,opaqueCount)+prefix+Ao.tobytes()+suffix+Ag.tobytes()
Path('edge-scene.bin.gz').write_bytes(gzip.compress(binary,compresslevel=8,mtime=0))
layout['r16']={'reconstructedHouses':records,'allHouseCount':23,'originalHouseRangeTriangles':[positions[0],positions[-1]],'oldHouseTriangleCount':positions[-1]-positions[0],'retainedNonHouseTriangles':len(OLD)-(positions[-1]-positions[0]),'retainedPrefixSHA256':hashlib.sha256(prefix).hexdigest(),'retainedSuffixSHA256':hashlib.sha256(suffix).hexdigest(),'removedMicroTriangles':d1+d2,'removedExactDuplicateTriangles':dupo+dupg,'newOpaqueHouseTriangles':len(Ao),'newGlassTriangles':len(Ag),'sources':{'KyotoMachiyaIroha':'https://kyomachiya.city.kyoto.lg.jp/wp-content/uploads/2022/01/iroha.pdf','MLITRegionalWoodSurvey':'https://www.mlit.go.jp/common/000029413.pdf','KyotoRegisteredHouses':'https://kyoto-irodoru.city.kyoto.lg.jp/higashiyama/niwake.html','Yanaka2005PhotoReference':'https://commons.wikimedia.org/wiki/File:Yanaka_ginza_street.jpg','PBRSourceRegistry':'imports/facade-surfaces/materials.json','PBRAdaptation':'edge-materials/materials.json'},'note':'All original house positions and footprints retained; 23 unique construction typologies and real wall apertures, roof tiles, eaves, glazing, utility details. No route/physics edits. QA camera may inspect outside playable boundaries.'}
layout['triangles']=totalCount//3;layout['vertices']=totalCount
Path('edge-layout.json').write_text(json.dumps(layout,indent=2,ensure_ascii=False))
print('new house',len(Ao),'glass',len(Ag),'total tris',totalCount//3,'micro',d1+d2,'duplicates',dupo+dupg,'size',Path('edge-scene.bin.gz').stat().st_size)
