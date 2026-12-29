"""Original metric construction drawings: Japanese residential concrete distribution poles, narrow-gauge crossing, low-step 26-inch shopping bicycles; no logos or imported mesh."""
import numpy as np, json, math
from pathlib import Path
G=[];C=[];M={205:{'name':'weathered spun concrete','roughness':.88},206:{'name':'galvanised zinc','roughness':.47,'metallic':.65},207:{'name':'vulcanized rubber','roughness':.87},208:{'name':'porcelain line isolator','roughness':.35},209:{'name':'painted enamel tubular steel','roughness':.44,'metallic':.17}}
def v(a):return np.array(a,dtype=float)
def norm(a):return a/(np.linalg.norm(a) or 1)
def q(coords,col,name,r):
 ds=[v(x) for x in coords];n=norm(np.cross(ds[1]-ds[0],ds[2]-ds[0]));G.append([[[round(i,5)for i in t]for t in ds],list(n.round(5)),col,name,[[0,0],[1,0],[1,1],[0,1]],r])
def tube(a,b,ra,rb,col,name,r=206,N=9):
 a,b=v(a),v(b);axis=norm(b-a);i=norm(np.cross(axis,[0,0,1] if abs(axis[2])<.85 else [1,0,0]));j=np.cross(axis,i);d=[i*math.cos(k*math.tau/N)+j*math.sin(k*math.tau/N) for k in range(N)]
 for k in range(N):
  n=(k+1)%N;q([a+d[k]*ra,a+d[n]*ra,b+d[n]*rb,b+d[k]*rb],col,name,r)
 q([b,b+rb*d[0],b+rb*d[1],b],col,name,r)
def bar(a,b,r,col,n,role=206,seg=8):tube(a,b,r,r,col,n,role,seg)
def box(x,y,z,w,h,d,col,n,role):
 a=[v((x+i*w/2,y+j*h/2,z+k*d/2))for i,j,k in [(-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1),(-1,1,-1),(1,1,-1),(1,1,1),(-1,1,1)]]
 for f in [(0,1,2,3),(7,6,5,4),(1,0,4,5),(2,1,5,6),(3,2,6,7),(0,3,7,4)]:q([a[i] for i in f],col,n,role)
def cable(a,b,sag,rad,col,name):
 a,b=v(a),v(b);p=a
 for i in range(1,15):
  t=i/14;pt=a+(b-a)*t;pt[1]-=sag*4*t*(1-t);bar(p,pt,rad,col,name,207,5);p=pt
# Ground anchors off the paved carriageway, 8.5-9.8 m spun reinforced concrete.
poles=[(-3.30,12.45,8.9),(-2.94,-9.15,9.16),(-4.14,-26.58,8.94)]
for idx,(x,z,h)in enumerate(poles):
 nm='Utility %s '%idx;tube((x,0,z),(x+.035,h,z+.03),.165,.098,0x9e9d90,nm+'hollow spun concrete tapered mast',205,16);C.append([x,z,.33,.33,h,0,nm+'mast'])
 for y in [1.08,1.22,3.5,5.92,h-1.18,h-.5]:tube((x,y,z),(x,y+.033,z),.15-(y/h)*.048,.15-(y/h)*.048,0x777b76,nm+'zinc climbing band',206,14)
 for y in [3.15,3.75,4.35,4.95,5.55]:bar((x-.1,y,z),(x-.32,y+.03,z),.018,0x766f65,nm+'offset climbing rung')
 box(x,h-.55,z,2.14,.095,.11,0x8a8e83,nm+'crossarm',206)
 for xoff in [-.9,.02,.89]:
  xx=x+xoff;bar((xx,h-.52,z),(xx,h-.23,z),.028,0x867d66,nm+'pin');tube((xx,h-.46,z),(xx,h-.18,z),.047,.041,0xbbbbb1,nm+'stacked porcelain insulator',208,12)
  for cy in [h-.415,h-.36,h-.305,h-.25]:tube((xx,cy,z),(xx,cy+.025,z),.087,.057,0xb4b3aa,nm+'bell skirt',208,12)
 if idx==1:
  tube((x+.42,5.85,z),(x+.42,6.69,z),.255,.255,0x899086,nm+'distribution transformer',206,20)
  for y in [5.86,6.02,6.52,6.7]:tube((x+.42,y,z),(x+.42,y+.034,z),.275,.275,0x777e75,nm+'transformer rolled rim',206,20)
 if idx<2:
  x2,z2,h2=poles[idx+1]
  for d in [-.90,.02,.89]:cable((x+d,h-.18,z),(x2+d,h2-.18,z2),.40,.012,0x343830,nm+'distribution conductor')
  for dz in [-.065,.065]:cable((x-.14,5.54,z+dz),(x2-.14,5.60,z2+dz),.53,.018,0x373b35,nm+'telephone messenger pair')
 cable((x,5.7,z),(x+6.6,3.51,z+(2.20 if idx==2 else -3.05)),.46,.013,0x41443d,nm+'service drop')
# two 26-inch city bicycles: physical tangential spokes, low curved step-thru tube, integrated rear rack/fender, handlebars and basket.
def bike(x,z,ang,col,label):
 cs,sn=math.cos(ang),math.sin(ang)
 def w(a):
  X,Y,Z=a;return (x+X*cs+Z*sn,Y,z+Z*cs-X*sn)
 def b(a,d,r,c=0x777a75,n='steel stay',role=206,N=7):bar(w(a),w(d),r,c,label+' '+n,role,N)
 for zz in [-.51,.51]:
  rr=.318;cy=.347
  for i in range(40):
   p=i*math.tau/40;m=(i+1)*math.tau/40
   y1=cy+rr*math.cos(p);z1=zz+rr*math.sin(p);y2=cy+rr*math.cos(m);z2=zz+rr*math.sin(m)
   b((0,y1,z1),(0,y2,z2),.017,0x373a36,'rounded tyre',207,7)
   b((0,cy+.296*math.cos(p),zz+.296*math.sin(p)),(0,cy+.296*math.cos(m),zz+.296*math.sin(m)),.010,0xaaa9a1,'rolled alloy rim',206,6)
   if i%2==0:b((.029 if i%4 else -.029,cy+.021*math.cos(p+.6),zz+.021*math.sin(p+.6)),(0,cy+.292*math.cos(p+.22),zz+.292*math.sin(p+.22)),.0023,0x979791,'tangential spoke',206,4)
  b((-.058,cy,zz),(.058,cy,zz),.019,0x9b9a8e,'hub')
  for i in range(15):
   a=-1.55+i*.21;d=a+.21;b((0,cy+.35*math.cos(a),zz+.35*math.sin(a)),(0,cy+.35*math.cos(d),zz+.35*math.sin(d)),.022,0xb2b2a5,'metal mudguard',206)
 for a,d in [((0,.20,-.13),(0,.81,-.25)),((0,.24,-.1),(0,.39,.15)),((0,.39,.15),(0,.70,.34)),((0,.70,.34),(0,.84,.31))]:b(a,d,.023,col,'step-through painted frame',209,11)
 for off in [-.043,.043]:
  b((off,.347,-.51),(off,.23,-.11),.011,col,'chainstay',209);b((off,.347,-.51),(0,.74,-.238),.011,col,'seatstay',209)
  b((off,.347,.51),(off,.54,.43),.014,col,'raked fork',209);b((off,.54,.43),(0,.70,.34),.015,col,'fork crown',209)
  b((off,.347,-.51),(off,.745,-.74),.006,0x777975,'carrier stay');b((off,.745,-.74),(off,.745,-.3),.008,0x92918a,'rear carrier')
 b((0,.74,-.238),(0,.83,-.25),.014);b((0,.848,-.35),(0,.86,-.17),.041,0x4e4337,'brown saddle',207,12);b((0,.80,.32),(0,.99,.32),.012,0xaba99e,'stem')
 for sign in [-1,1]:
  b((0,.99,.32),(sign*.17,1.02,.30),.01,0x9a9d96,'swept bar')
  b((sign*.17,1.02,.30),(sign*.24,1.03,.21),.014,0x514b40,'handle grip',207)
 # thin basket zinc grid. upper and lower rectangles, flared corners.
 for sy,sz,sw,sd in [(.83,.585,.115,.116),(1.0,.585,.15,.158)]:
  for ss in [-1,1]:
   b((ss*sw,sy,sz-sd),(ss*sw,sy,sz+sd),.005);b((-sw,sy,sz+ss*sd),(sw,sy,sz+ss*sd),.005)
 for si in [-1,1]:
  for j in range(-3,4):
   t=j/3;b((si*.115,.83,.585+.116*t),(si*.15,1,.585+.158*t),.0025);b((.115*t,.83,.585+si*.116),(.15*t,1,.585+si*.158),.0025)
 b((-.04,.22,-.13),(-.17,.015,-.26),.009,0x6c7067,'deployed kickstand');C.append([x,z,.5,1.5,.94,0,label])
bike(3.14,10.57,.16,0x888f7b,'Green mamachari');bike(-3.0,-4.9,-.12,0x843f42,'Red mamachari')
# cross street: 1,067mm gauge, crowned railheads, feet, embedded bitumen check flanges.
for off in [-.5335,.5335]:
 zz=-29.95+off
 for y,w,h,col in [(.045,.16,.022,0x695e52),(.08,.041,.066,0x74695b),(.122,.071,.034,0xb0aa96)]:box(.1,y,zz,28,h,w,col,'1067mm railway rail section',206)
for x in np.arange(-13.,14.,.63):
 if abs(x)>3.45:box(x,.018,-29.95,.20,.063,2.0,0x706351,'weathered crossing sleeper',209)
for x,s,z in [(-3.5,1,-27.82),(3.6,-1,-32.0)]:
 nm='Crossing indication';# alternating black/yellow signal pole, X and dark optic hoods
 for i in range(11):tube((x,i*.275,z),(x,(i+1)*.275,z),.073,.073,0xd0a147 if i%2==0 else 0x424741,nm+' banded mast',209,10)
 for a in [-1,1]:
  for i in range(6):
   lo=(-.57+i*.19);hi=lo+.19;b0=[x-a*lo,2.84+lo,z];b1=[x-a*hi,2.84+hi,z];bar(b0,b1,.049,0xd3ac58 if i%2 else 0x343934,nm+' diagonal crossbuck',209,4)
 for dx in [-.21,.21]:
  tube((x+dx,2.21,z-.07),(x+dx,2.21,z+.07),.112,.127,0x323a36,nm+' rear signal case',206,16);tube((x+dx,2.21,z+.074),(x+dx,2.21,z+.079),.09,.092,0x72352f,nm+' dark glass signal lens',209,16)
 C.append([x,z,.24,.26,3.45,0,nm])
P=Path(__file__).resolve().parents[1]/'sources/streetprops.json';P.write_text(json.dumps({'geo':G,'cut':C,'removeObjects':['Rail approach positional cue, not final track','Rail approach positional cue, not final track.001'],'materials':M},separators=(',',':')));print(len(G),'street utility/bicycle/crossing facets',P)
