"""Kosen back lane: walkable rear yard loop, lower greengrocer, refuse court, parcel walls and real rising land beyond it. Fictional Japan, August 2004, metre Y-up; photographs are not backdrop geometry."""
from pathlib import Path
import math,json,numpy as np
from collections import defaultdict
G=[];C=[];A=[]
D=Path(__file__).resolve().parents[1]
MAT={217:(0x444646,'dry lane','clean_asphalt'),218:(0x77756c,'shuttered aggregate plinth','concrete_floor_02'),219:(0xa79e89,'ageing exterior render','beige_wall_001'),220:(0x72624d,'cedar plank','japanese_wooden_wall'),221:(0x52514b,'traditional kawara','grey_roof_tiles'),222:(0x586267,'pressed steel',''),223:(0x47595d,'window glass',''),224:(0x626c55,'painted zinc',''),225:(0x61533e,'garden soil','brown_mud_03'),226:(0x3c3e3e,'bituminous lane repairs','clean_asphalt'),227:(0xab976d,'vegetable crate','japanese_cedar_planks'),228:(0x52634e,'striped market awning green',''),229:(0xbbaf88,'canvas market awning cream',''),230:(0x727a4e,'august produce',''),231:(0x5a5345,'mounded cultivated soil','brown_mud_03')}
M={k:{'name':v[1],'texture':v[2]}for k,v in MAT.items()};M[223].update(transmission=.83,roughness=.14)
def q(v,r,name,clr=None):
 a=np.array(v,dtype=float); n=np.cross(a[1]-a[0],a[2]-a[0]); mag=np.linalg.norm(n)
 if mag<1e-9:return
 n=n/mag;h=np.argmax(abs(n));uv=([[(p[0]/1.82),(-p[2]/1.82)] for p in a] if h==1 else [[p[0 if h==2 else 2]/1.45,-p[1]/1.45]for p in a]);G.append([a.round(5).tolist(),n.round(6).tolist(),clr or MAT[r][0],name,uv,r])
def box(x,y,z,w,h,d,r,name,cut=False):
 p=[(x+a*w/2,y+b*h/2,z+c*d/2)for a,b,c in [(-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1),(-1,1,-1),(1,1,-1),(1,1,1),(-1,1,1)]]
 for v in [(0,1,2,3),(7,6,5,4),(1,0,4,5),(2,1,5,6),(3,2,6,7),(0,3,7,4)]:q([p[i]for i in v],r,name)
 if cut:C.append([x,z,w,d,y+h/2,y-h/2,name])
def slope(x,z,w,d,base,rise,r,name):
 # twin gables, continuous roof surfaces backed by an actual boarded underside, full front and rear end infill.
 front=z+d/2;back=z-d/2;x0=x-w/2;x1=x+w/2
 for side in [-1,1]:
  a=x0 if side<0 else x1;pts=[(a,base,back),(a,base,front),(x,base+rise,front),(x,base+rise,back)]
  if side>0:pts=pts[::-1]
  q(pts,r,name+' pitched tiles');q([(X,Y-.11,Z)for X,Y,Z in reversed(pts)],220,name+' underside of rafter sheathing')
  for j in range(1,9):
   t=j/9;box(x+(a-x)*t,base+rise*(1-t)+.018,z,.045,.037,d,221,name+' tile course')
 for zz in [front-.15,back+.15]:
  t=[(x0+.24,base,zz),(x1-.24,base,zz),(x,base+rise-.07,zz),(x,base+rise-.07,zz)];q(t,r,name+' vertical gable fill');q([t[2],t[1],t[0],t[0]],r,name+' interior lining')
 box(x,base+rise+.025,z,.17,.16,d+.08,221,name+' ridge cap')
def awning(x,z,w,h,depth,name):
 for j in range(13):
  x0=x-w/2+j*w/13;x1=x0+w/13;r=228 if j%3 in (0,1)else 229
  t=[(x0,h,z),(x0,h-.45,z+depth),(x1,h-.45,z+depth),(x1,h,z)]
  q(t,r,name+' sewn canvas');q([t[3],t[2],t[1],t[0]],r,name+' woven underside');box((x0+x1)/2,h-.54,z+depth,w/13,.17,.025,r,name+' sewn valance')
 for dx in [-w*.47,w*.47]:box(x+dx,(h-.49)/2,z+depth-.14,.044,h-.49,.044,222,name+' slender canopy foot')
def window(x,z,w,y,h,name):
 box(x,y,z,w,h,.08,220,name+' rebate');box(x,y,z+.055,w-.09,h-.09,.018,223,name+' dielectric pane')
 for dx in [-w/2,0,w/2]:box(x+dx,y,z+.072,.046,h+.11,.075,220,name+' sash')
 for dy in [-h/2,h/2]:box(x,y+dy,z+.071,w+.10,.06,.085,220,name+' sash sill')
def fruit(x,y,z,rx,ry,rz,rgb,name):
 rings=10;sides=19;seed=(abs(x)*2.61+abs(z)*.51)%6.283;peach=('peach' in name)
 for j in range(rings):
  for i in range(sides):
   points=[]
   for it,jt in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]:
    a=it/sides*math.tau+seed;b=(-.5+jt/rings)*math.pi;c=math.cos(b);sb=math.sin(b)
    shoulder=(1+.038*math.cos(5*a+seed)*c*c+.065*sb) if not peach else 1+.043*math.cos(2*a)*c*c-.042*max(0,math.cos(a-seed))**18*c
    yy=ry*(sb-.102*max(0,sb)**6)
    points.append((x+rx*c*math.cos(a)*shoulder,y+yy,z+rz*c*math.sin(a)*shoulder))
   if j==0:points=[points[2],points[3],points[0],points[0]]
   a3=np.array(points[:3]);cross=np.cross(a3[1]-a3[0],a3[2]-a3[0])
   if np.linalg.norm(cross)<1e-8:continue
   outward=a3.mean(axis=0)-[x,y,z]
   if np.dot(cross,outward)<0:points=[points[2],points[1],points[0],points[3]]
   blush=max(0,math.cos((i+.5)/sides*math.tau-seed))**2*(math.cos(-math.pi/2+(j+.5)*math.pi/rings)) if peach else 0.
   c0=[(rgb>>k)&255 for k in (16,8,0)];shade=1+.03*math.cos(2.1*seed+(i+.5)/sides*math.tau)
   c0=[int(max(0,min(255,v*shade*(1-blush*.22)+t*blush*.22))) for v,t in zip(c0,[201,96,80])]
   color=(c0[0]<<16)+(c0[1]<<8)+c0[2]
   q(points,230,name,color)
 box(x,y+ry*.95,z,.006,.021,.006,220,name+' short fruit stem')
def crate(x,y,z,w,d,name):
 box(x,y+.035,z,w,.07,d,227,name+' bottom')
 for zz in [-d/2,d/2]:
  for k in range(2):box(x,y+.10+k*.09,z+zz,w,.071,.021,227,name+' slatted front/back')
 for xx in [-w/2,w/2]:
  for k in range(2):box(x+xx,y+.10+k*.09,z,.023,.071,d,227,name+' slatted ends')
 for dx in [-w*.45,w*.45]:
  for dz in [-d*.41,d*.41]:box(x+dx,y+.12,z+dz,.045,.24,.045,220,name+' cleat')
def shop(x,z):
 n='Komatsu family fruit shop | ';w=6.34;d=5.96;f=z+d/2
 box(x,.10,z,w+.3,.20,d+.25,218,n+'concrete threshold')
 box(x,1.47,z-d/2,w,2.82,.16,219,n+'plastered rear enclosure',True)
 # Two high openings make daylight from the side physically reach the produce and the rear shelf.
 for si in [-1,1]:
  xx=x+si*w/2;box(xx,.91,z,.15,1.75,d,219,n+'side wainscot',True);box(xx,2.77,z,.15,.40,d,219,n+'upper wall plate')
  for at in [-d/2+.24,0,d/2-.23]:box(xx,2.17,z+at,.15,.87,.36,220,n+'clerestory post')
  for az in [-1.42,1.42]:
   box(xx,2.20,z+az,.014,.75,2.33,223,n+'broad clerestory glass')
   for hy in [1.80,2.60]:box(xx,hy,z+az,.11,.08,2.54,220,n+'clerestory sash')
 box(x,2.75,f,w+.3,.59,.26,220,n+'unbroken cedar lintel across deep storefront')
 for dx in [-w/2,-.82,w/2]:box(x+dx,1.41,f,.13,2.67,.15,220,n+'column',True)
 box(x-2.06,1.23,f,2.11,2.07,.145,219,n+'closed side around grocer window',True);window(x-2.05,f+.085,1.64,1.63,.86,n+'street side bay')
 box(x-.3,.22,f-3.48,4.1,.44,.9,218,n+'cool counter',True)
 slope(x,z,w+.83,d+.76,2.97,1.29,221,n+'roof');awning(x+.65,f+.12,4.95,2.92,.81,n+'sloped striped awning')
 # Fruit is sold outside the shutter line on two physically stepped, low-lipped trays.
 # The canopy is retracted enough for direct August sunlight to reach the front display.
 for dx in [-.4,1.45,2.8]:
  for dz in [.79,1.52]:box(x+dx,.45,f+dz,.068,.87,.07,220,n+'shop display trestle',True)
 for jj in range(2):
  zc=f+1.48-.37*jj;yf=.89+.17*jj
  box(x+1.15,yf-.036,zc,3.68,.081,.36,227,n+'outdoor stepped display top')
  box(x+1.15,yf+.027,zc+.176,3.71,.050,.021,227,n+'low front crate lip')
  box(x+1.15,yf+.063,zc-.175,3.71,.126,.023,227,n+'higher rear crate lip')
  for j in range(5):
   xc=x+1.15+(j-2)*.713;box(xc-.351,yf+.046,zc,.021,.093,.35,227,n+'separate seasonal tray divider')
   for i in range(4):
    xx=xc+(i-1.52)*.164;zz=zc+.019*(-1 if i%2 else 1)
    if j%2==0:fruit(xx,yf+.091,zz,.078+.003*(i%2),.082,.079,0xc4ad62,n+'seasonal green pears')
    else:fruit(xx,yf+.085,zz,.080,.077,.079,0xe3aa87,n+'summer peaches')
  # A separately cut, off-white card clamped behind each tray. Price digits are real pen strokes.
  for col,value in [(-.23,'100'),(1.19,'80'),(2.58,'100')]:
   cx=x+col;y=yf+.143;zz=zc-.179
   box(cx,y,zz,.25,.121,.012,229,n+'paper price card')
   chars={'1':'bc','0':'abcdef','8':'abcdefg'};segs={'a':(-.014,.031,.014,.031),'b':(.014,.031,.014,.004),'c':(.014,.0,.014,-.031),'d':(-.014,-.031,.014,-.031),'e':(-.014,.0,-.014,-.031),'f':(-.014,.031,-.014,.004),'g':(-.014,.002,.014,.002)}
   for ii,ch in enumerate(value):
    for sg in chars[ch]:
     x0,y0,x1,y1=segs[sg];box(cx+(ii-(len(value)-1)/2)*.044+(x0+x1)/2,y+(y0+y1)/2,zz+.007,abs(x1-x0)+.005,abs(y1-y0)+.005,.004,220,n+'price in yen')
 # Keep a narrow walkable gap between the outer display and the deep inside counter.
 for j in range(3):
  c0=x-1.39+j*.69;crate(c0,.19,z-2.18,.59,.47,n+'rear stock crates')
 for j in range(4):
  box(x-2.+j*1.17,1.31,z-2.41,1.1,.082,.48,220,n+'store real shelf')
 A.append({'pos':[x+1.1,1.13,f+1.95],'action':'read','range':1.6,'front':[0,0,1],'label':'Рассмотреть августовский прилавок','text':'На деревянных ящиках лежат груши наси и последние августовские персики. Рядом от руки отмечена цена за штуку.'})
shop(-2.25,-67.65)
def dwelling(x,z,w,d,h,name,wing=False):
 f=z+d/2;box(x,.13,z,w+.15,.26,d+.18,218,name+'foundation')
 box(x,h/2+.22,z,w,h,d,219,name+'roughcast enclosure',True)
 for j in [-.31,.24]:window(x+j*w,f+.038,w*.28,h*.68+.25,.95,name+' recessed bay')
 for dx in [-w/2,w/2,.02*w]:box(x+dx,h/2+.18,f+.04,.12,h,.14,220,name+' weathered post')
 if h>3.8:
  box(x-.60,2.60,f+.63,w*.64,.14,1.3,218,name+' concrete gallery')
  box(x-.6,3.45,f+1.20,w*.64,.07,.076,222,name+' balcony rail')
  for j in range(13):box(x-.6+(j-6)*w*.64/12,3.04,f+1.20,.026,.79,.026,222,name+' balcony rods')
 slope(x,z,w+.72,d+.61,h+.22,1.10,221,name+' raised ridge')
 if wing:
  box(x+w*.54+.82,1.19,z-.18,2.15,2.35,d*.68,220,name+' offset plank annex',True)
  slope(x+w*.54+.82,z-.18,2.72,d*.72,2.36,.63,224,name+' zinc annex')
dwelling(7.45,-58.1,5.35,6.1,4.77,'Tada home |',True);dwelling(-11.0,-68.9,5.42,5.96,2.77,'Clipped backstreet bungalow |');dwelling(-18.25,-51.9,5.20,7.1,3.14,'Weaver compound |',True)
# 65 m continuous small-road loop, closes back onto the court; walk controls in original metres.
loop=[(0.,-39.1),(3.05,-41.05),(3.45,-46.5),(2.15,-51.3),(1.85,-57.15),(0.0,-61.8),(-8.1,-62.6),(-13.0,-59.7),(-13.08,-51.55),(-12.7,-43.3),(-11.48,-39.67),(-6.50,-39.08),(0.,-39.1)]
def roadstrip(line,width,y,r,name):
 a=np.array(line,float);directions=np.diff(a,axis=0);directions/=np.linalg.norm(directions,axis=1)[:,None];normals=np.stack([-directions[:,1],directions[:,0]],axis=1)
 corners=[]
 for j,v in enumerate(a):
  if j==0 or j==len(a)-1:
   nn=normals[0]+normals[-1];nn/=np.linalg.norm(nn);nn/=max(.3,np.dot(nn,normals[0]))
  else:
   nn=normals[j]+normals[j-1];nn/=np.linalg.norm(nn);nn/=max(.3,np.dot(nn,normals[j]))
  corners.append((v-nn*width/2,v+nn*width/2))
 for j in range(len(a)-1):
  A0,A1=corners[j];B0,B1=corners[j+1];seg=np.linalg.norm(a[j+1]-a[j]);steps=math.ceil(seg/1.35)
  for s in range(steps):
   u=s/steps;v=(s+1)/steps;to=lambda a,b,t:(a*(1-t)+b*t)
   rr=[to(A0,B0,u),to(A1,B1,u),to(A1,B1,v),to(A0,B0,v)]
   q([(x,y,z)for x,z in rr],r,name)
   # Drains stay outside the asphalt, not white ribbons across its surface.
   for si in (0,1):
    a0=rr[0 if si==0 else 1];b0=rr[3 if si==0 else 2];n=normals[j]*(-1 if si==0 else 1)
    S=[a0+n*.013,a0+n*.165,b0+n*.165,b0+n*.013]
    q([(x,y+.017,z)for x,z in S],218,name+' gutter covers')
roadstrip(loop,2.88,.033,217,'Continuous trade lane')
# The new walkable exterior joins the previous court at -39. Existing spaces and storefronts remain reachable.
for sx,sz,ww,dd in [(-2.25,-62.95,7.9,1.85),(-11.0,-64.6,6.3,2.5)]:
 box(sx,.019,sz,ww,.025,dd,218,'individual shop approach')
# Large real ground and modest irregular slope, never a sky-coloured ground plane behind the lanes.
X=sorted(set([-220,-145,-88,-53,-33,-18,0,17,35,55,87,144,220]+[j for j in range(-210,211,5)if abs(j)>29]))
Z=[-226,-161,-122,-90,-75,-68,-56,-48,-39,-34,-32,-31.55,-28.35,-27,-24,-10,8,29,52,83,143,220]
def shift(x):
 axis=max(0.,abs(x)-34.);R=150.;ang=math.radians(55);q=R*math.sin(ang);z=(R*(1-math.cos(ang))+(axis-q)*math.tan(ang) if axis>q else R*(1-math.sqrt(max(0.,1-(axis/R)**2))))
 return math.copysign(z,x)
def terrain_point(x,z0):
 d=shift(x);fade=min(1.,max(0.,(z0+207)/165.),max(0.,(168-z0)/185.));z=z0+fade*d
 t=max(0.,min(1.,(-z-65)/132));ss=t*t*(3-2*t);side=max(0.,min(1.,(abs(x)-35)/98));railDist=abs(z0+29.95); blend=min(1.,max(0.,(railDist-1.66)/3.6))
 return (x,-.146+blend*(ss*(8.4+2.4*math.sin(.027*x+.28)+1.32*math.sin(.048*x-1.1))+side*(1.9+.73*math.sin(.086*z))),z)
for i in range(len(X)-1):
 for j in range(len(Z)-1):
  x0,x1=X[i:i+2];z0,z1=Z[j:j+2];q([terrain_point(x,z)for x,z in ((x0,z0),(x0,z1),(x1,z1),(x1,z0))],225,'Far land | unbroken ground rising behind houses')
# Rear traditional screens and raised vegetable beds: change enclosure and block gaps without painting a vista.
for x,z,w in [(3.75,-67.75,4.58),(-8.6,-72.33,7.28),(-15.40,-64.19,3.17),(6.35,-48.65,2.87)]:
 box(x,.144,z,w,.30,.20,218,'Stone base of back-lane cedar screen',True)
 for j in range(math.ceil(w/.16)):
  xx=x-w/2+.08+j*.16;box(xx,.81,z,.149,1.13,.067,220,'Staggered back-lane cedar pales')
 box(x,1.40,z,w+.08,.06,.12,222,'Rain cap over courtyard division')
for j in range(4):
 x=-8.5+j*1.4;box(x,-.008,-54.15,1.10,.14,4.72,231,'Garden raised soil beds')
 for s in [-1,1]:box(x+s*.56,.059,-54.15,.039,.14,4.86,220,'Retaining board around raised bed')
# Secondary silhouettes behind the playable blocks, seen in true perspective with a tangible horizon.
dwelling(1.30,-78.5,7.31,5.62,4.22,'Distant timber two-storey |');dwelling(13.2,-73.86,6.2,5.,2.88,'Drying house on the lane |')
# Fenced side approaches carry the railway out of the immediate set; railcars will enter around actual occluders.
for s in [-1,1]:
 for off in [-.5335,.5335]:
  box(s*45,.097,-29.95+off,62,.083,.072,222,'Continuous narrow gauge rail to bend')
 for j in range(49):box(s*(14.19+.63*j),.009,-29.95,.19,.065,1.99,220,'Timber sleepers east and west of crossing')
# Track-specific catenary in 2004: cantilever roots clear the train envelope; the collector contacts the actual wire.
for x in range(-74,77,25):
 box(x,2.96,-26.50,.17,6.13,.18,222,'Rail electrification contact mast clear of running envelope')
 box(x,5.85,-28.25,.055,.078,3.66,222,'Catenary cantilever steel horizontal')
 box(x,5.67,-29.95,.037,.22,.039,222,'Catenary registration arm')
for x in range(-74,76):
 box(x+.50,5.388,-29.95,1.006,.018,.018,222,'Hard drawn copper contact conductor')
R=Path(__file__).resolve().parents[1]
# Colliders are emitted after scene construction to preserve interchange order.
for jj in range(2):
 f=-67.65+5.96/2;zc=f+1.48-.37*jj;yf=.89+.17*jj
 C.append([-2.25+1.15,zc,3.68,.36,yf-.036+.081/2,yf-.036-.081/2,'Komatsu family fruit shop | outdoor stepped display top'])
path=R/'sources/northlane.json'
path.write_text(json.dumps({'geo':G,'cut':C,'actions':A,'materials':M,'walkLoop':loop,'extraWalk':[[x,z,4.9]for x,z in loop]+[[-2.25,-62,5.1]]},separators=(',',':')))
print(len(G),'facets;',round(sum(math.dist(x,y)for x,y in zip(loop,loop[1:])),2),'m return loop;',len(C),'bodies')
