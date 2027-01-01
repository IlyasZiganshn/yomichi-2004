import numpy as np, math, json, random, gzip, struct
from pathlib import Path
from scipy.ndimage import distance_transform_edt
from PIL import Image,ImageDraw
r=random.Random(20040816)
root=Path('site')
occdata=np.load('occupancy.npz');occupied=occdata['occupied'].copy();originalOccupied=occupied.copy(); X0=float(occdata['X0']);Z0=float(occdata['Z0']);RES=int(occdata['res'])
ter=np.load('terrain.npz');terrain=ter['terrain'];TX=float(ter['X0']);TZ=float(ter['Z0'])
# Original native terrain smooth sample at the centres of one-metre cells.
def yground(x,z):
 u=x-TX-.5;v=z-TZ-.5;ix=math.floor(u);iz=math.floor(v);q=terrain[iz:iz+2,ix:ix+2]
 if q.shape!=(2,2) or np.any(q<-900): return -.04
 a=u-ix;b=v-iz
 return float((q[0,0]*(1-a)+q[0,1]*a)*(1-b)+(q[1,0]*(1-a)+q[1,1]*a)*b)
def index(x,z):return round((x-X0)*RES),round((z-Z0)*RES)
def isfree(x,z,wx,dz,margin=.65):
 x0,z0=index(x-wx/2-margin,z-dz/2-margin);x1,z1=index(x+wx/2+margin,z+dz/2+margin)
 return 0<=x0<x1<occupied.shape[1] and 0<=z0<z1<occupied.shape[0] and not occupied[z0:z1+1,x0:x1+1].any()
def reserve(x,z,wx,dz,margin=0):
 x0,z0=index(x-wx/2-margin,z-dz/2-margin);x1,z1=index(x+wx/2+margin,z+dz/2+margin)
 occupied[max(0,z0):min(occupied.shape[0],z1+1),max(0,x0):min(occupied.shape[1],x1+1)]=True
def sub(a,b):return np.array(a,dtype=float)-b
def norm(x):
 x=np.array(x,dtype=float);return x/max(np.linalg.norm(x),1e-10)
verts=[];scene={'houses':[],'roads':[],'trees':[],'walls':[],'pole_count':0,'planters':0,'bicycles':0};error=[]
# sRGB tint multipliers. 22 photographed plaster; 21 weathered boards; 4 photographed grey roof;
# 7 concrete; 1 asphalt; 20 bark; 8/10/23 photographed leaf groups.
def tri(a,b,c,tile=0,tint=(1,1,1),uv=None,ao=1.,light=0.,sway=0.,normal=None):
 n=norm(np.cross(sub(b,a),sub(c,a))) if normal is None else norm(normal)
 if uv is None:
  t=norm(sub(b,a));v=norm(np.cross(n,t));u0=np.array(a);uv=[(float(np.dot(np.array(q)-u0,t)),float(np.dot(np.array(q)-u0,v))) for q in (a,b,c)]
 if np.linalg.norm(n)<.5:return
 for q,tex in zip((a,b,c),uv):verts.extend([*q,*n,*tex,*tint,float(tile),float(ao),float(light),float(sway),0.])
def quad(a,b,c,d,tile=0,tint=(1,1,1),texScale=1.,ao=1.,light=0.,sway=0.,uv=None,normal=None):
 if uv is None:
  u=np.linalg.norm(sub(b,a))/texScale;v=np.linalg.norm(sub(d,a))/texScale
  uv=[(0,0),(u,0),(u,v),(0,v)]
 tri(a,b,c,tile,tint,[uv[0],uv[1],uv[2]],ao,light,sway,normal);tri(a,c,d,tile,tint,[uv[0],uv[2],uv[3]],ao,light,sway,normal)
def prism(lo,hi,tile=0,tint=(1,1,1),tex=1.,ao=1.):
 x,y,z=lo;X,Y,Z=hi
 for a,b,c,d in [
 ((x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)),((X,y,z),(x,y,z),(x,Y,z),(X,Y,z)),
 ((X,y,Z),(X,y,z),(X,Y,z),(X,Y,Z)),((x,y,z),(x,y,Z),(x,Y,Z),(x,Y,z)),
 ((x,Y,Z),(X,Y,Z),(X,Y,z),(x,Y,z))]:
  quad(a,b,c,d,tile,tint,tex,ao)
def cylinder(a,b,rad1,rad2,tile,tint,steps=7,tex=1.,ao=1.):
 a=np.array(a);b=np.array(b);axis=norm(b-a);t=norm(np.cross(axis,[1,0,0] if abs(axis[0])<.8 else [0,0,1]));s=np.cross(axis,t)
 for i in range(steps):
  k=i*2*math.pi/steps;l=(i+1)*2*math.pi/steps;u=t*math.cos(k)+s*math.sin(k);v=t*math.cos(l)+s*math.sin(l)
  quad(a+u*rad1,a+v*rad1,b+v*rad2,b+u*rad2,tile,tint,tex,ao)
def segment(a,b,width,tile,tint,step=1.,height=.035):
 a=np.array(a,dtype=float);b=np.array(b,dtype=float);delta=b-a;L=np.linalg.norm(delta)
 if L<1e-4:return
 n=np.array([-delta[1],delta[0]])/L
 count=max(1,math.ceil(L/step))
 for i in range(count):
  p=a+delta*i/count;q=a+delta*(i+1)/count
  def xyz(v):return (v[0],yground(*v)+height,v[1])
  A=xyz(p-n*width/2);B=xyz(q-n*width/2);C=xyz(q+n*width/2);D=xyz(p+n*width/2)
  quad(A,D,C,B,tile,tint,1.7,uv=[(A[0]/1.7,A[2]/1.7),(D[0]/1.7,D[2]/1.7),(C[0]/1.7,C[2]/1.7),(B[0]/1.7,B[2]/1.7)])
def road(points,width,name):
 for a,b in zip(points,points[1:]):
  L=math.dist(a,b)
  for i in range(max(1,math.ceil(L))):
   t=(i+.5)/math.ceil(L);reserve(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,width+.9,width+.9)
 scene['roads'].append({'name':name,'points':points,'width':width})
# Nonplayable continuation of the existing Aki road at x≈0,z26, with branching
# residential lane behind the quiet row. Keep away from existing district road x>=10.8.
road([(0,26.03),(0,27.2)],5.7,'Aki southern frontage connector')
road([(-18.8,28.85),(-10.4,28.85),(-3.4,28.85),(3.6,28.85),(10.5,28.85)],3.30,'South Shitamachi lane')
road([(-18.8,31.0),(-20.1,38.5),(-20.3,47),(-23.8,55.5)],3.15,'West lane with gentle bend')
road([(-19.5,44.2),(-9.2,44.6),(-1.0,45.4),(1.0,48.7)],3.25,'Rear-garden passage')
# Actual western alley from old town side, bends towards a garden not an obvious map boundary.
road([(-17.0,18.0),(-24.8,18.0),(-33.9,17.2),(-42.0,16.0)],2.72,'Machiya west byway')
# Quiet asphalt lane along vacant east parcels beyond existing upper merchant row.
road([(68.0,27.0),(69.0,35.7),(70.2,46.0),(76.0,48.0),(91.0,48.0)],3.55,'Rear merchant residential lane')
# Union all road strips into a single clipped ground surface. Each cell is
# triangulated exactly once; no same-plane road intersections, no overlaid curb.
def emitRoadUnion():
 roads=[]
 for rr in scene['roads']:
  for a,b in zip(rr['points'],rr['points'][1:]):
   A=np.array(a,dtype=float);B=np.array(b,dtype=float);roads.append((A,B,rr['width']/2))
 step=.42
 x0=math.floor(min(a[0] for a,b,w in roads+[ (b,a,w) for a,b,w in roads])-4)
 z0=math.floor(min(a[1] for a,b,w in roads+[ (b,a,w) for a,b,w in roads])-4)
 x1=math.ceil(max(max(a[0],b[0]) for a,b,w in roads)+4)
 z1=math.ceil(max(max(a[1],b[1]) for a,b,w in roads)+4)
 xs=np.arange(x0,x1+step,step);zs=np.arange(z0,z1+step,step)
 X,Z=np.meshgrid(xs,zs); dist=np.full(X.shape,999.)
 for A,B,r0 in roads:
  v=B-A;t=np.clip(((X-A[0])*v[0]+(Z-A[1])*v[1])/np.dot(v,v),0,1);d=np.hypot(X-A[0]-t*v[0],Z-A[1]-t*v[1])-r0;dist=np.minimum(dist,d)
 # Clip road bands out of existing elevated footprints (all original buildings,
 # track and trees) using their exact 0.5m raster. Existing native roads are not
 # classified as elevated; short junction strip starts at original road end.
 i=np.clip(np.rint((X-X0)*RES).astype(int),0,originalOccupied.shape[1]-1)
 j=np.clip(np.rint((Z-Z0)*RES).astype(int),0,originalOccupied.shape[0]-1)
 dist=np.maximum(dist,np.where(originalOccupied[j,i],.56,-999.))
 def clip(poly,v,greater=False):
  out=[]
  if not poly:return out
  def ok(p):return p[2]>=v if greater else p[2]<=v
  p=poly[-1]
  for q in poly:
   if ok(q)!=ok(p):
    t=(v-p[2])/(q[2]-p[2]);out.append([p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t,v])
   if ok(q):out.append(q)
   p=q
  return out
 def emit(poly,tile,tint,height):
  if len(poly)<3:return
  def point(p):return (p[0],yground(p[0],p[1])+height,p[1])
  def uv(p):return (p[0]/1.7,p[1]/1.7)
  for k in range(1,len(poly)-1):tri(point(poly[0]),point(poly[k]),point(poly[k+1]),tile,tint,[uv(poly[0]),uv(poly[k]),uv(poly[k+1])])
 m=np.minimum.reduce([dist[:-1,:-1],dist[1:,:-1],dist[1:,1:],dist[:-1,1:]])<=.45
 for j,i in np.argwhere(m):
  pts=[[xs[i],zs[j],dist[j,i]],[xs[i],zs[j+1],dist[j+1,i]],[xs[i+1],zs[j+1],dist[j+1,i+1]],[xs[i+1],zs[j],dist[j,i+1]]]
  for t in [[pts[0],pts[1],pts[2]],[pts[0],pts[2],pts[3]]]:
   emit(clip(t,0.),1,(1,1.01,1.02),.047)
   emit(clip(clip(t,.41),.005,True),7,(.91,.98,1.04),.078)
emitRoadUnion()
# A compact set of authored house types with explicit geometry. Facades along the lane
# use trim, inset windows/doors, extended eaves and tile ridge, not blank cubes.
def house(x,z,wx,dz,stories,front,idx,style):
 if not isfree(x,z,wx+1.0,dz+1.0,.75): return False
 # Do not insert buildings into the retained walk mask. Outer footprint includes eaves.
 if x-wx/2-0.5<16 and x+wx/2+.5>-16 and z-dz/2-.5<25.75 and z+dz/2+.5>-44:return False
 reserve(x,z,wx+1,dz+1,.2)
 y=min(yground(x+dx*wx/2,z+dd*dz/2) for dx in [-1,1] for dd in [-1,1])-.05
 top=max(yground(x+dx*wx/2,z+dd*dz/2) for dx in [-1,1] for dd in [-1,1])+.22
 yaw=front*math.pi/2; cs=math.cos(yaw);sn=math.sin(yaw)
 def P(q):u,v,w=q;return(x+cs*u+sn*w,y+v,z-sn*u+cs*w)
 def Q(a,b,c,d,tile=0,tint=(1,1,1),tex=1.,ao=1.,light=0.):quad(P(a),P(b),P(c),P(d),tile,tint,tex,ao,light)
 def T(a,b,c,tile,tint,uv=None):tri(P(a),P(b),P(c),tile,tint,uv)
 def box(a,b,tile=0,tint=(1,1,1),tex=1.,ao=1.):
  A,B,C=a;D,E,F=b
  for u,v,w,k in [((A,B,F),(D,B,F),(D,E,F),(A,E,F)),((D,B,C),(A,B,C),(A,E,C),(D,E,C)),((D,B,F),(D,B,C),(D,E,C),(D,E,F)),((A,B,C),(A,B,F),(A,E,F),(A,E,C)),((A,E,F),(D,E,F),(D,E,C),(A,E,C))]:Q(u,v,w,k,tile,tint,tex,ao)
 # local width/depth after yaw; axis-aligned parcel check was world dims.
 W,D=(dz,wx) if front%2 else (wx,dz);a=W/2;b=D/2;base=top-y
 h=3.05+(stories-1)*2.47+r.uniform(-.18,.18); e=.46+r.uniform(0,.13);ridge=h+r.uniform(1.0,1.55)
 plaster=(r.uniform(.73,.93),r.uniform(.72,.89),r.uniform(.65,.85))
 if style==2:plaster=(.66,.74,.75)
 wood=(r.uniform(.68,.91),r.uniform(.54,.75),r.uniform(.42,.67))
 tile=4;roofTint=(r.uniform(.69,.88),r.uniform(.77,.94),r.uniform(.83,1.04))
 # physically grounded foundation (never floating on terrain), sill and main mass.
 box((-a-.06,0,-b-.06),(a+.06,base+.12,b+.06),7,(.82,.84,.84),.96,.78)
 box((-a,base,-b),(a,h,b),22,plaster,1.32,1.)
 # Timber corner uprights; lower wainscot with wood direction.
 trimTile=21
 for X in (-a,a):
  for Z in (-b,b):box((X-.065,base,Z-.064),(X+.065,h+.04,Z+.064),trimTile,wood,.95)
 for Z in (-b-.012,b+.012):
  Q((-a,base,Z),(a,base,Z),(a,base+.82,Z),(-a,base+.82,Z),trimTile,wood,.96,.88)
 for X in (-a-.012,a+.012):
  Q((X,base,-b),(X,base,b),(X,base+.82,b),(X,base+.82,-b),trimTile,wood,.96,.88)
 # Gabled or asymmetric roof with a real lip; ridge oriented parallel to street.
 X=a+e;Z=b+e
 Q((-X,h-.03,Z),(X,h-.03,Z),(X,ridge,0),(-X,ridge,0),tile,roofTint,1.84)
 Q((X,h-.03,-Z),(-X,h-.03,-Z),(-X,ridge,0),(X,ridge,0),tile,roofTint,1.84)
 T((-a,h,-b),(-a,h,b),(-a,ridge,0),22,plaster)
 T((a,h,b),(a,h,-b),(a,ridge,0),22,plaster)
 # Raised ridge tile/finial is actual geometry; metal/wood fascia beneath eaves.
 cylinder(P((-X-.03,ridge+.035,0)),P((X+.03,ridge+.035,0)),.10,.10,4,roofTint,8,1.)
 for Zz in (-Z,Z):
  box((-X,h-.12,Zz-.045),(X,h+.01,Zz+.045),21,wood,.9,.75)
 # roof underside not open; six rafter end supports at front/back.
 for k in range(max(4,int(W/.7))):
  xx=-a+.18+(W-.36)*k/max(3,int(W/.7)-1)
  box((xx-.045,h-.15,b-.03),(xx+.045,h-.025,b+e-.10),21,wood,.55,.73)
 # Windows built from distinct sill, jambs, glazed inner fields, mullions.
 frameColor=(.39,.30,.24) if style!=2 else (.60,.64,.65)
 dark=(.12,.16,.18);glass=(.29,.34,.34)
 def window(cx,y0,ww,hh,sign=1,lit=False,lattice=False):
  z0=sign*(b+.036); x0=cx-ww/2;x1=cx+ww/2; y1=y0+hh
  Q((x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),0,dark,1.,.8)
  zz=sign*(b+.047)
  # Curtains behind glass suggested by two warm cream panels (not emissive by day).
  wcolor=(.47,.51,.50) if not lit else (.74,.59,.40)
  Q((x0+.04,y0+.04,zz),(x1-.04,y0+.04,zz),(x1-.04,y1-.04,zz),(x0+.04,y1-.04,zz),0,wcolor,1,.8,light=1.0 if lit else 0.)
  def bar(l,h):box((l[0],l[1],min(l[2],h[2])),(h[0],h[1],max(l[2],h[2])),21,frameColor,.65,.83)
  za,zb=sorted((sign*(b+.055),sign*(b+.095)))
  for xx in (x0,x1-.055,cx-.03):bar((xx,y0,za),(xx+.055,y1,zb))
  for yy in (y0,y1-.06,y0+hh*.5):bar((x0,yy,za),(x1,yy+.055,zb))
  if lattice:
   for k in range(1,7):
    xx=x0+ww*k/7;bar((xx-.015,y0+.06,za),(xx+.015,y1-.06,zb))
  zlo,zhi=sorted((sign*(b+.03),sign*(b+.17)))
  box((x0-.08,y0-.09,zlo),(x1+.08,y0-.015,zhi),7,(.88,.86,.80),.7,.92)
 # Upper front traditional wooden lattice or modern sash window with asymmetry.
 if stories>1:
  window(-W*.21,h-1.8,W*.31,1.18,1,idx%3==0,style==0)
  window(W*.22,h-1.7,W*.29,1.10,1,idx%4==1,style==0)
 # Lower asymmetric sliding entrance + window, awning, foundation step.
 dx=-a+.68;doorw=1.03
 zz=b+.035
 Q((dx,base+.12,zz),(dx+doorw,base+.12,zz),(dx+doorw,base+2.18,zz),(dx,base+2.18,zz),21,wood,.8,.8)
 window(dx+doorw*.5,base+1.30,.74,.69,1,idx%5==0,style==0)
 box((dx-.12,base-.02,b),(dx+doorw+.12,base+.12,b+.42),7,(.9,.85,.77),.65,.95)
 window(a-W*.31,base+.98,W*.35,1.35,1,idx%3==1,style==0)
 # Additional visible side windows physically attached to a distinct party-wall section.
 sx=a+.03
 if D>5:
  Q((sx,base+.98,-b*.47),(sx,base+.98,b*.34),(sx,base+2.05,b*.34),(sx,base+2.05,-b*.47),0,dark,1.,.85)
  for z0 in (-b*.47,b*.34,0):box((a+.04,base+.94,z0-.035),(a+.095,base+2.09,z0+.035),21,wood,.7,.83)
  for y0 in (base+.94,base+2.05):box((a+.04,y0,-b*.47),(a+.09,y0+.06,b*.34),21,wood,.7,.85)
  if stories>1:
   sy=h-1.85;Q((sx,sy,-b*.52),(sx,sy,b*.36),(sx,sy+1.03,b*.36),(sx,sy+1.03,-b*.52),0,glass,1,.8,light=1. if idx%4==2 else 0.)
   for z0 in (-b*.52,b*.36,0):box((a+.04,sy,z0-.035),(a+.09,sy+1.03,z0+.035),21,wood,.7,.85)
 # Rear window, window hoods and gutter downpipe; actual low awning.
 window(0,base+1.05,min(W*.38,2.0),1.06,-1,idx%6==0,False)
 if stories>1:window(-W*.21,h-1.7,W*.31,1.05,-1,idx%4==0,False)
 ay=base+2.32;aw=min(W-.10,4.3)
 if stories>1 or style!=2:
  Q((-aw/2,ay-.28,b+.76),(aw/2,ay-.28,b+.76),(aw/2,ay,b+.05),(-aw/2,ay,b+.05),4,roofTint,1.2,.92)
  box((-aw/2,ay-.34,b+.71),(aw/2,ay-.27,b+.77),21,wood,.95,.78)
  for x0 in [-aw/2+.16,aw/2-.16]:box((x0-.06,base+.18,b+.61),(x0+.06,ay-.23,b+.73),21,wood,.9,.78)
  cylinder(P((-aw/2,ay-.31,b+.81)),P((aw/2,ay-.31,b+.81)),.045,.045,0,(.48,.46,.40),6,.9)
  cylinder(P((a-.14,base+.1,b+.09)),P((a-.14,ay-.25,b+.09)),.038,.038,0,(.54,.53,.50),6,.95)
 # Air-conditioner and vent cover, actual separate boxes, varied by lot.
 if idx%2==0:
  x0=a-.63;box((x0-.32,base+.17,b+.13),(x0+.32,base+.79,b+.40),0,(.76,.78,.75),.75,.78)
  for k in range(7):
   yy=base+.27+k*.065;box((x0-.27,yy,b+.405),(x0+.27,yy+.017,b+.425),0,(.28,.29,.28),.5,.83)
 # Flower pot and gravel doorstep.
 px=a-.25; cylinder(P((px,base+.12,b+.68)),P((px,base+.37,b+.68)),.155,.19,0,(.70,.45,.32),8,.8)
 # House records are for auditing; no changes to original collision/path geometry.
 scene['houses'].append({'x':x,'z':z,'width':wx,'depth':dz,'height':round(ridge+y,3),'stories':stories,'front':front,'style':style,'source':'bundled photographed native texture maps 4/7/21/22'})
 return True
# Candidate rows were selected from exact top-down occupancy; each lot is fit-tested.
lots=[
 # west side immediate void, fronts face lane around z18 
 (-28.5,12.0,6.3,7.0,2,0,0),(-36.4,11.0,6.0,7.4,2,0,1),(-44.5,11.7,7.1,8,2,0,0),
 (-28.5,28.8,6.6,7.2,2,2,1),(-36.4,26.8,7.4,7.4,1,2,0),(-43.9,26.0,6.4,8,2,2,2),
 # south-front neighborhood across the real road ends 
 (-12.5,34.2,6.0,6.3,2,2,0),(-7.2,39.4,5.7,7.0,1,0,0),(-27.6,35.1,6.9,7.0,2,1,1),
 (-26.3,44.0,6.3,7.6,2,1,0),(-14.3,50.3,6.8,7.8,2,2,1),(-5.8,50.9,6.0,7.7,2,2,0),
 (-31.1,49.1,7.6,8.5,1,0,2),(-38.9,43.0,7.7,9.0,2,0,0),(-42.0,50.4,6.6,7.7,2,2,1),(-7.6,62,7.0,8.5,2,1,0),
 (-19.6,68.0,7.5,8.2,2,0,2),(-49.0,38.8,8.0,9.0,2,2,1),
 # east/no-house frontage gaps, not on train embankment
 (75.6,31.0,7.3,7.4,2,3,2),(84.5,34.1,7.0,8.6,2,2,0),(93.0,38.3,6.6,8.4,2,0,1),
 (77.1,40.4,5.2,6.6,1,3,0),(84.7,42.9,6.8,6.7,2,0,1),(96.5,58.0,7.8,8.8,2,2,2),
 (72.1,17.8,7.0,8.0,2,1,0),(82.3,19.8,6.0,7.0,2,3,1),
 # mid-distance north and northwest, lower density beyond existing houses
 (-24.0,-79.4,6.8,8.0,2,0,0),(-34.0,-73.5,7.4,8.0,2,0,1),(25.5,-75.0,7.3,7.9,2,2,0),(35.0,-77.4,6.3,8.3,1,2,2),
 (-43.0,-62.0,7.4,8.3,2,1,0),(-44.5,-72.2,6.9,7.1,1,1,1),(33.8,-57.0,7.7,8.5,2,3,2),(43.2,-60.0,6.8,8.0,2,0,1),
]
for i,(x,z,w,d,s,f,k) in enumerate(lots):
 if not house(x,z,w,d,s,f,i,k):
  for dx,dz in [(-2,0),(2,0),(0,-2),(0,2),(-3,-1),(3,1)]:
   if house(x+dx,z+dz,w*.9,d*.9,s,f,i,k):break
  else: error.append({'skipped_lot':[x,z,w,d],'reason':'original footprint or lane conflict'})
# Select smaller narrow lots to fill the immediate street-end gaps left by large lots.
# Japanese alley houses often have a 3.5–5m narrow frontage. Preserve all old footprints.
zones=[(-16,-5,32.1,43.1,3,2),(-31,-18,11.2,17.1,2,0),(-40,-18,21.1,35.0,4,2),(-39,-4,38.0,53.0,6,0),(-16,1,53.5,65.9,3,2),(67,91,11,30,3,0)]
for ax,bx,az,bz,count,front in zones:
 n=0
 # first look at the fronts closest to existing street, not an arbitrary repeated grid
 coords=[(x,z) for z in np.arange(az,bz+.01,1.05) for x in np.arange(ax,bx+.01,1.05)]
 coords.sort(key=lambda q:(abs(q[1]-az)+.35*abs(q[0]-(ax+bx)/2)+r.random()*.8))
 for x,z in coords:
  if n>=count:break
  w=r.uniform(3.4,4.9);d=r.uniform(4.7,6.6)
  if house(float(x),float(z),w,d,1+n%2,front,100+len(scene['houses']),n%3):n+=1
# Trees: real 3D branch structures and volumetric crowns with photographed cutout foliage.
def tree(x,z,H,kind,allow_near=False):
 crown=H*r.uniform(.26,.34);base=yground(x,z)
 if not isfree(x,z,crown*2,crown*2,.5):return False
 if -16<x<16 and -44<z<25.75:return False
 reserve(x,z,crown*1.4,crown*1.4)
 trunk=H*.032;tint=(.76,.82,.73)
 dx=r.uniform(-.24,.24);dz=r.uniform(-.24,.24)
 cylinder((x,base-.075,z),(x+dx,base+H*.57,z+dz),trunk,trunk*.62,20,tint,9,1.1)
 # 5 branch axes with actual radius taper and overlapping 3D volume.
 for j in range(7):
  az=j*math.tau/7+r.uniform(-.38,.38); rr=crown*r.uniform(.43,.88);by=base+H*r.uniform(.56,.83)
  start=(x+dx,base+H*.37,z+dz);cx=x+math.cos(az)*rr;cz=z+math.sin(az)*rr
  cylinder(start,(cx,by,cz),trunk*.40,trunk*.12,20,tint,6,.8)
  size=crown*r.uniform(.63,.94)
  # horizontal and inclined folded cluster cards, not camera facing; irregular silhouette.
  for k in range(4):
   ang=az+k*math.pi*.25;ux=math.cos(ang)*size;uz=math.sin(ang)*size;vy=size*r.uniform(.55,.9)
   shift=r.uniform(-.14,.14)*size
   zshift=r.uniform(-.16,.16)*size
   tile=(8,10,23)[kind%3];color=(r.uniform(.76,.96),r.uniform(.87,1.06),r.uniform(.72,.95))
   quad((cx-ux,by-vy,cz-uz),(cx+ux,by-vy+shift,cz+uz),(cx+ux*.85,by+vy,cz+uz*.85),(cx-ux*.75,by+vy*.7,cz-uz+zshift),tile,color,1.,.9,0.,1.,uv=[(0,0),(1,0),(1,1),(0,1)])
  quad((cx-size,by,cz-size*.75),(cx+size,by-.22,cz-size*.75),(cx+size,by+.12,cz+size*.7),(cx-size,by+.26,cz+size*.7),23,(.87,.94,.83),1.,.88,0.,1.,uv=[(0,0),(1,0),(1,1),(0,1)])
 # upright top cluster breaks uniform round silhouettes.
 size=crown*.74;by=base+H*.91
 for k in range(3):
  a=k*math.pi/3;u=math.cos(a)*size;v=math.sin(a)*size
  quad((x-u,by-size*.9,z-v),(x+u,by-size*.9,z+v),(x+u*.7,by+size*.6,z+v*.7),(x-u*.65,by+size*.8,z-v*.65),23,(.9,.98,.87),1.,.94,0.,1.,uv=[(0,0),(1,0),(1,1),(0,1)])
 scene['trees'].append({'x':x,'z':z,'h':H,'crown':round(crown,3),'kind':kind})
 return True
# Individual trees in private gardens and distant orchard. Preserve existing source trees.
treepositions=[(-8.5,30.2,5.6),(-15.9,31.5,5.8),(-17.1,38.3,6.6),(-9.8,36.5,7.1),(-5.2,31.2,4.5),(-16.2,42.6,6.2),
 (-25.9,14.4,5.1),(-22.1,14.0,5.6),(-18.4,15.0,4.9),(-35.8,18.9,5.8),(-39.7,22.1,7.2),(-29.4,35.8,6.6),(-35.7,40.6,8.2),(-14.7,58.8,6.7),(-11.7,66,8),(67.8,28.5,6.1),(68.6,15.1,7.7),(71.9,25.1,6.6),(80.2,29.7,7.5),(83.4,42.9,6.4),(-20.1,-76.2,7.5),(20.8,-78.4,6.8),(23.3,-68.4,6.7)]
for i,(x,z,h) in enumerate(treepositions):
 if not tree(x,z,h,i):
  for dx,dz in [(-2,0),(2,0),(0,-2),(0,2),(-3,1),(3,-1)]:
   if tree(x+dx,z+dz,h*.88,i):break
# Naturally uneven belts and small gardens; no uniform circle/forest wall.
belts=[(-52,-27,25,63,10),(-30,4,43,82,12),(12,67,51,100,14),(68,109,18,67,13),(-38,-17,-89,-67,8),(22,62,-92,-58,10),(-111,-55,18,73,12)]
for ax,bx,az,bz,count in belts:
 n=0
 for attempt in range(count*10):
  if n>=count:break
  if tree(r.uniform(ax,bx),r.uniform(az,bz),r.uniform(5.4,9.2),attempt):n+=1
# Some planted walls, concrete foundations and thin fence slats on visible private plots.
def fence(a,b,h=.65):
 A=np.array(a,float);B=np.array(b,float);D=B-A;L=np.linalg.norm(D);v=D/L;n=np.array([-v[1],v[0]])
 # Each independent fence panel follows actual local terrain.
 count=max(1,math.ceil(L/.92))
 for j in range(count):
  p=A+D*j/count;q=A+D*(j+1)/count
  p0=yground(*p);q0=yground(*q)
  A0=(p[0],p0-.035,p[1]);B0=(q[0],q0-.035,q[1]);B1=(q[0],q0+.30,q[1]);A1=(p[0],p0+.30,p[1])
  quad(A0,B0,B1,A1,7,(.88,.87,.82),1.,.89)
  # two-sided cedar privacy screen, slats have real gaps and end caps.
  for k in range(7):
   s=p+(q-p)*k/7;t=p+(q-p)*(k+.62)/7
   ys=yground(*s)+.30;yt=yground(*t)+.30
   quad((s[0],ys,s[1]),(t[0],yt,t[1]),(t[0],yt+h,t[1]),(s[0],ys+h,s[1]),21,(.72,.68,.56),1.1,.84)
  cylinder((p[0],p0+.23,p[1]),(p[0],p0+.30+h+.08,p[1]),.038,.038,21,(.61,.54,.44),5,.8)
 scene['walls'].append({'a':a,'b':b,'height':h+.3})
# Boundary is made of individual property frontage, not a uniform perimeter wall.
for a,b,h in [((-15.7,30.6),(-9.3,30.6),.76),((-8.8,30.6),(-6.5,30.6),.58),((-24.9,20.2),(-30.1,19.8),.62),((-33.5,19.4),(-37.9,18.8),.62),((-20.4,32.4),(-21.1,36.5),.66),((73.5,28.9),(74.0,34.0),.70)]:
 if all(isfree((a[0]+b[0])/2,(a[1]+b[1])/2,abs(a[0]-b[0])+.1,abs(a[1]-b[1])+.1,0) for _ in [0]):fence(a,b,h)
# Independent lot garden fences. Check against original geometry and the actual road centreline,
# allowing the same lot's reserved shoulder, never duplicating another model's fence.
def origfree(x,z,w,d):
 i,j=index(x-w/2,z-d/2);I,J=index(x+w/2,z+d/2)
 return i>=0 and j>=0 and I<originalOccupied.shape[1] and J<originalOccupied.shape[0] and not originalOccupied[j:J+1,i:I+1].any()
def roadDistance(x,z):
 best=999.
 for rr in scene['roads']:
  for a,b in zip(rr['points'],rr['points'][1:]):
   A=np.array(a);B=np.array(b);P=np.array([x,z]);v=B-A;t=np.clip(np.dot(P-A,v)/max(np.dot(v,v),1e-6),0,1)
   best=min(best,float(np.linalg.norm(P-A-t*v))-rr['width']/2)
 return best
for j,H in enumerate(scene['houses']):
 x,z=H['x'],H['z']; f=H['front']; angle=f*math.pi/2;cs,sn=math.cos(angle),math.sin(angle)
 if not(-52<x<105 and -8<z<64):continue
 w,d=(H['depth'],H['width']) if f%2 else (H['width'],H['depth'])
 def frontpoint(u):return [x+cs*u+sn*(d/2+.87),z-sn*u+cs*(d/2+.87)]
 for l,r0 in [(-w/2+.12,-.82),(.82,w/2-.12)]:
  if r0-l<1.0:continue
  a,b=frontpoint(l),frontpoint(r0);cx,cz=np.mean([a,b],axis=0)
  if roadDistance(cx,cz)>.4 and origfree(cx,cz,abs(a[0]-b[0])+.18,abs(a[1]-b[1])+.18):fence(a,b,.51+(j%3)*.10)
# Street equipment: period concrete utility poles, galvanized conduit arms and overhead wires.
def pole(x,z,h=7.2):
 y=yground(x,z);cylinder((x,y-.03,z),(x,y+h,z),.115,.078,7,(.78,.81,.80),9,1.6)
 cylinder((x-.58,y+h-.33,z),(x+.58,y+h-.33,z),.042,.042,0,(.35,.37,.37),6,1.)
 for q in [-.48,0,.48]:
  cylinder((x+q,y+h-.31,z),(x+q,y+h-.13,z),.06,.035,0,(.87,.83,.69),6,.6)
 scene['pole_count']+=1;return(x,y+h-.12,z)
def wires(points):
 pp=[]
 for x,z in points:
  if origfree(x,z,.35,.35) and roadDistance(x,z)>.16:pp.append(pole(x,z))
 for a,b in zip(pp,pp[1:]):
  for off in [-.48,0,.48]:
   L=math.dist(a,b);num=max(4,math.ceil(L/1.8));pr=None
   for j in range(num+1):
    t=j/num;q=(a[0]+(b[0]-a[0])*t+off,a[1]+(b[1]-a[1])*t-.52*4*t*(1-t),a[2]+(b[2]-a[2])*t)
    if pr:cylinder(pr,q,.012,.012,0,(.13,.15,.15),4,.9)
    pr=q
wires([(-17.0,30.9),(-11.4,30.9),(-5.9,30.9),(.8,30.9),(7.6,30.9)])
wires([(-24.8,14.9),(-35,14.5),(-46,14.0)])
wires([(72.6,28),(72.9,39.2),(77.9,50.6),(91,50.6)])
# Parked city bicycle geometry: two actual 3D wheels, frame, handlebar, cargo rack.
def bike(x,z,ang=0,frontlot=False):
 if not (origfree(x,z,1.6,.8) and roadDistance(x,z)>.4 if frontlot else isfree(x,z,1.8,1.8,.2)):return
 y=yground(x,z)+.035;c=math.cos(ang);s=math.sin(ang)
 def P(q):X,Y,Z=q;return(x+c*X+s*Z,y+Y,z-s*X+c*Z)
 def tube(a,b,r,tint):cylinder(P(a),P(b),r,r,0,tint,6,.7,.9)
 wheel=.315
 for cx in [-.62,.62]:
  for k in range(18):
   a=k*math.tau/18;b=(k+1)*math.tau/18
   tube((cx+wheel*math.cos(a),wheel+wheel*math.sin(a),0),(cx+wheel*math.cos(b),wheel+wheel*math.sin(b),0),.027,(.17,.17,.16))
   if k%3==0:tube((cx,wheel,0),(cx+(wheel-.02)*math.cos(a),wheel+(wheel-.02)*math.sin(a),0),.008,(.72,.75,.74))
 color=(.38,.56,.52)
 a=(-.62,.315,0);b=(.62,.315,0);c0=(-.07,.48,0);d0=(-.20,.82,0);e=(.40,.82,0)
 for A,B in [(a,c0),(a,d0),(c0,d0),(c0,e),(d0,e),(b,e)]:tube(A,B,.026,color)
 tube(d0,(-.25,1.0,0),.018,(.55,.58,.57));tube((-.34,1.00,0),(-.12,1.00,0),.055,(.26,.24,.22));tube(e,(.43,1.09,0),.019,(.62,.65,.63));tube((.43,1.09,-.23),(.43,1.09,.23),.018,(.62,.64,.62));tube((-.8,.68,0),(-.44,.68,0),.022,(.59,.64,.62))
 scene['bicycles']+=1
for x,z,a in [(-8.1,29.9,.1),(-15.5,28.9,1.57),(-23.1,15.6,0),(-11.4,40.2,2.0),(68.5,25.0,1.57)]:bike(x,z,a)
# Park a few mamachari along the house frontage, inside individual lots.
for j,H in enumerate(scene['houses']):
 if j%4!=0 or scene['bicycles']>=5:continue
 x,z=H['x'],H['z'];f=H['front'];a=f*math.pi/2;cs,sn=math.cos(a),math.sin(a);w,d=(H['depth'],H['width']) if f%2 else (H['width'],H['depth'])
 x1=x+cs*(w*.25)+sn*(d/2+.47);z1=z-sn*(w*.25)+cs*(d/2+.47)
 bike(x1,z1,a,True)
# Roof/patio planter pots beside the quiet road. Each has foliage, not a coloured icon.
for x,z in [(-9.2,30.4),(-6.7,30.35),(-15.2,30.4),(-24.0,20.0),(-34.0,19.2),(74.0,28.6)]:
 if not origfree(x,z,.6,.6) or roadDistance(x,z)<.22:continue
 y=yground(x,z);cylinder((x,y,z),(x,y+.29,z),.15,.21,0,(.67,.41,.30),9,.8)
 for i in range(3):
  a=i*math.pi/3;u=math.cos(a)*.24;v=math.sin(a)*.24
  quad((x-u,y+.23,z-v),(x+u,y+.23,z+v),(x+u*.8,y+.65,z+v*.8),(x-u*.8,y+.65,z-v*.8),8,(.87,1.0,.9),1.,.88,0.,.18,uv=[(0,0),(1,0),(1,1),(0,1)])
 scene['planters']+=1
# A thin far horizon of existing native terrain remains; all added geometry sits inside 140m.
arr=np.asarray(verts,dtype='<f4').reshape(-1,16)
assert np.isfinite(arr).all() and len(arr)%3==0
A=arr.reshape(-1,3,16);P=A[:,:,:3];U=A[:,:,6:8]
area=np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1)/2
u=U[:,1]-U[:,0];v=U[:,2]-U[:,0];uvarea=np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0])/2
keep=(area>=1e-8)&((uvarea>=1e-8)|(A[:,0,11]==0));removed=int(len(A)-keep.sum());arr=A[keep].reshape(-1,16)
nbr=len(arr)//3;binary=struct.pack('<4sII',b'YED1',len(arr),16)+arr.tobytes()
scene['geometryAudit']={'minPositionArea':1e-8,'minUVAreaTextured':1e-8,'removedSubvisible':removed,'allFinite':True}
Path('edge-scene.bin.gz').write_bytes(gzip.compress(binary,compresslevel=9,mtime=0))
scene.update({'triangles':nbr,'vertices':len(arr),'bounds':[arr[:,:3].min(0).tolist(),arr[:,:3].max(0).tolist()],'skipped':error,'occupancy':'native triangle raster and original import footprints at 0.5m; houses fail closed on occupied footprints','designSources':['https://kyomachiya.city.kyoto.lg.jp/wp-content/uploads/2022/01/iroha.pdf','https://www.city.kyoto.lg.jp/tokei/page/0000186624.html','https://business.jnto.go.jp/en/spot/2112/'],'note':'New outside-core visual geometry only; old hashed transport, collision and world assets unchanged.'})
Path('edge-layout.json').write_text(json.dumps(scene,ensure_ascii=False,indent=2))
print(json.dumps({k:(len(v) if isinstance(v,list) and k in ['houses','trees','roads','walls','skipped'] else v) for k,v in scene.items() if k not in ['designSources','note']},ensure_ascii=False,indent=2))
