"""Original 1.067 m-gauge suburban EMU, fictitious 1960s/80s stock still working in 2004. All dimensions in metres. X is longitudinal, rails at z ±0.5335; origin = railhead under car centre."""
from pathlib import Path
import json,math,struct,gzip,numpy as np
R=Path(__file__).resolve().parent;out=R/'rolling';out.mkdir(exist_ok=True)
P={
 'skin':(159,165,159,.43,.71),'band':(69,95,80,.48,.14),'cream':(188,183,148,.51,.08),'bronze':(87,83,68,.59,.38),'rail':(132,138,136,.34,.74),
 'rubber':(39,43,41,.83,0),'dark':(55,60,57,.66,.21),'cab':(110,124,111,.64,.1),'floor':(87,83,69,.76,0),
 'glass':(120,151,146,.07,0),'seat':(122,80,66,.85,0),'wall':(189,180,149,.7,0),'light':(211,202,163,.24,.13),
 'lamp':(239,224,169,.16,.11),'tail':(119,48,37,.32,.1),'sign':(144,149,121,.4,.1),'brown':(85,77,62,.73,.04)}
geo=[];mats=[];labels={};curr='';wheel=0;prim=0
def tag(s):
 global curr
 curr=s
def add(v,n,r,wh=None):
 global prim
 a=np.array(v,float); nn=np.array(n,float)
 for ids in ([(0,1,2),(0,2,3)]if len(a)==4 else [(0,1,2)]):
  t=a[list(ids)];cr=np.cross(t[1]-t[0],t[2]-t[0])
  if np.linalg.norm(cr)<1e-8:continue
  if np.dot(cr,np.mean(nn[list(ids)],axis=0))<0:ids=(ids[0],ids[2],ids[1])
  for i in ids:geo.append([*a[i].tolist(),*nn[i].tolist(),*P[r],wheel if wh is None else wh]);mats.append(r)
  labels[curr]=labels.get(curr,0)+1;prim+=1
def quad(v,r,normal=None):
 a=np.array(v,float);n=np.cross(a[1]-a[0],a[2]-a[0])if normal is None else np.array(normal,float);k=np.linalg.norm(n)
 if k>1e-8:add(v,[n/k]*len(v),r)
def box(x,y,z,w,h,d,r):
 a=[(x+u*w/2,y+v*h/2,z+t*d/2)for u,v,t in [(-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1),(-1,1,-1),(1,1,-1),(1,1,1),(-1,1,1)]]
 for k in [(0,1,2,3),(7,6,5,4),(1,0,4,5),(2,1,5,6),(3,2,6,7),(0,3,7,4)]:quad([a[i]for i in k],r)
def tube(A,B,ra,rb,r,n=12,cap=True):
 a=np.array(A);b=np.array(B);e=b-a;e=e/np.linalg.norm(e);t=np.cross(e,[0,1,0]if abs(e[1])<.84 else[1,0,0]);t=t/np.linalg.norm(t);s=np.cross(e,t);pts=[t*math.cos(i*math.tau/n)+s*math.sin(i*math.tau/n)for i in range(n)]
 for i in range(n):
  k=pts[i];l=pts[(i+1)%n];add([a+ra*k,b+rb*k,b+rb*l,a+ra*l],[k,k,l,l],r)
  if cap:
   add([a,a+l*ra,a+k*ra],[-e,-e,-e],r);add([b,b+k*rb,b+l*rb],[e,e,e],r)
def sideblock(x0,x1,y0,y1,si,r,z=1.30):
 box((x0+x1)/2,(y0+y1)/2,si*z,x1-x0,y1-y0,.07,r)
def window(x0,x1,y0,y1,s,door=False):
 # Glass in the actual aperture, not dark rectangles painted onto a solid wall.
 z=s*1.315;w=x1-x0;h=y1-y0
 for xx in (x0,x1):box(xx,(y0+y1)/2,z,.04,h+.045,.075,'rubber')
 for yy in (y0,y1):box((x0+x1)/2,yy,z,w+.046,.04,.08,'rubber')
 box((x0+x1)/2,(y0+y1)/2,s*1.299,w-.028,h-.026,.012,'glass')
 if not door:
  box((x0+x1)/2,y0+h*.71,s*1.325,w,.028,.053,'rail')
  box((x0+x1)/2,y0+h*.853,s*1.329,.030,h*.276,.047,'rail')
tag('stainless ribbed side underframe and floor');box(0,.94,0,16.91,.18,2.46,'dark');box(0,1.12,0,17.04,.18,2.55,'floor')
tag('crowned roof');prof=[(-1.32,3.43),(-1.29,3.56),(-1.16,3.68),(-.85,3.76),(-.43,3.806),(0,3.82),(.43,3.806),(.85,3.76),(1.16,3.68),(1.29,3.56),(1.32,3.43)]
for (z,y),(Z,Y) in zip(prof,prof[1:]):
 quad([(-8.43,y,z),(-8.43,Y,Z),(8.42,Y,Z),(8.42,y,z)],'skin')
quad([(-8.40,3.43,-1.29),(8.40,3.43,-1.29),(8.40,3.43,1.29),(-8.40,3.43,1.29)],'wall')
for sign in [-1,1]:
 tag('express entry doors and visitor windows')
 # Six passenger windows/six actual moving-door leaves and a separate driver's window.
 bays=[(-8.42,-7.19,'window'),(-7.08,-5.87,'door'),(-5.75,-4.30,'window'),(-4.18,-2.75,'window'),(-2.61,-1.4,'door'),(-1.28,.22,'window'),(.34,1.82,'window'),(1.95,3.15,'door'),(3.27,4.72,'window'),(4.85,6.22,'window'),(6.36,6.95,'crewdoor'),(7.08,8.31,'cab')]
 prev=-8.47
 for a,b,typ in bays:
  if a>prev:sideblock(prev,a,1.09,3.45,sign,'skin')
  if typ in ('door','crewdoor'):
   sideblock(a,b,3.24,3.45,sign,'skin')
   leaves=2 if typ=='door'else 1
   for k in range(leaves):
    lo=a+(b-a)*k/leaves;hi=a+(b-a)*(k+1)/leaves;g0=lo+.067;g1=hi-.067
    sideblock(lo,hi,1.118,2.10,sign,'skin');sideblock(lo,hi,2.91,3.22,sign,'skin');sideblock(lo,g0,2.1,2.91,sign,'skin');sideblock(g1,hi,2.1,2.91,sign,'skin');window(g0,g1,2.1,2.91,sign,True)
    for Y,H,mt in [(1.54,.142,'band'),(1.415,.054,'cream')]:box((lo+hi)/2,Y,sign*1.342,hi-lo-.011,H,.009,mt)
    box(hi-.016,2.18,sign*1.345,.025,2.03,.025,'rubber')
   box((a+b)/2,1.116,sign*1.32,b-a,.042,.165,'rail')
  else:
   sideblock(a,b,1.09,2.01,sign,'skin');sideblock(a,b,3.01,3.45,sign,'skin')
   window(a+.04,b-.04,2.01,3.01,sign)
   for j in range(5):box((a+b)/2,1.19+j*.046,sign*1.342,b-a,.021,.021,'skin')
   box((a+b)/2,1.54,sign*1.344,b-a,.14,.01,'band');box((a+b)/2,1.415,sign*1.343,b-a,.054,.011,'cream')
   if typ=='cab':box(a+.16,2.52,sign*1.329,.038,.975,.029,'rail')
  prev=b
 if prev<8.45:sideblock(prev,8.45,1.09,3.45,sign,'skin')
 tag('longitudinal moquette benches interior handrails and straps')
 for cx,n in [(-7.83,2),(-4.27,4),(.21,4),(4.77,4)]:
  width=n*.47
  box(cx,1.56,sign*1.025,width,.21,.51,'seat');box(cx,1.86,sign*1.227,width,.54,.13,'seat');box(cx,1.37,sign*1.03,width*.9,.19,.36,'brown')
  for k in (-1,1):
   tube([cx+k*(width/2+.039),1.41,sign*.79],[cx+k*(width/2+.039),3.30,sign*.79],.017,.017,'rail',8)
  for j in range(n):
   xx=cx+(j-(n-1)/2)*.42;tube([xx,3.15,sign*.83],[xx,2.95,sign*.83],.010,.010,'brown',6)
   for k in range(8):
    a=k*math.tau/8;b=(k+1)*math.tau/8;tube([xx+.056*math.cos(a),2.90+.056*math.sin(a),sign*.83],[xx+.056*math.cos(b),2.90+.056*math.sin(b),sign*.83],.009,.009,'cream',5,False)
 tube([-7.98,3.16,sign*.83],[6.77,3.16,sign*.83],.018,.018,'rail')
tag('separate driver headwall and operating stand');box(6.96,2.25,.66,.10,2.19,1.25,'wall');box(6.96,1.58,-.65,.10,.88,1.22,'cab');box(7.85,1.91,-.53,.50,.17,.43,'seat');box(8.06,2.01,0,.51,.29,1.97,'cab')
tag('sloped cab face and destination box')
for z0,z1 in [(-1.28,-.45),(-.395,.435),(.49,1.28)]:
 p=[(8.52,2.0,z0),(8.33,3.01,z0),(8.33,3.01,z1),(8.52,2.0,z1)]
 quad(p,'glass')
 for a,b in zip(p,p[1:]+p[:1]):tube(a,b,.027,.027,'rubber',8)
box(8.50,1.56,0,.22,.89,2.62,'skin');box(8.609,1.56,0,.019,.16,2.58,'band');box(8.596,1.425,0,.023,.054,2.57,'cream')
box(8.39,3.23,0,.18,.42,2.59,'skin');box(8.485,3.28,0,.032,.238,.73,'rubber');box(8.509,3.28,0,.027,.16,.65,'sign')
for s in [-1,1]:
 tube([8.44,3.26,s*.99],[8.527,3.26,s*.99],.133,.128,'rubber',20);tube([8.53,3.26,s*.99],[8.541,3.26,s*.99],.099,.103,'lamp',20)
 tube([8.582,1.77,s*1.05],[8.626,1.77,s*1.05],.061,.063,'tail',16)
 p=(8.536,2.023,s*.82);tube(p,(8.424,2.61,s*.51),.009,.007,'dark',8);tube((8.465,2.44,s*.42),(8.389,2.86,s*.63),.012,.012,'rubber',8)
tag('sealed gangway end');box(-8.46,2.22,0,.13,2.28,2.55,'skin');box(-8.55,2.12,0,.12,1.97,.96,'rubber');box(-8.62,2.18,0,.072,1.77,.69,'dark')
tag('bogie suspension and wheelsets');wheelpos=[-6.12,-4.22,4.22,6.12]
for i,x in enumerate(wheelpos):
 wheel=i+1
 tube([x,.43,-.76],[x,.43,.76],.069,.070,'dark',12)
 for si in [-1,1]:
  z=si*.5335;tube([x,.43,z-si*.053],[x,.43,z+si*.052],.43,.43,'rail',28);tube([x,.43,z+si*.051],[x,.43,z+si*.082],.39,.285,'dark',20)
  tube([x,.43,si*.68],[x,.43,si*.87],.109,.11,'dark',16)
for joint,c in enumerate([-5.17,5.17],5):
 wheel=joint
 for si in [-1,1]:
  box(c,.56,si*.842,2.40,.218,.185,'dark')
  for dx in [-.73,.73]:
   for j in range(4):tube([c+dx,.61+j*.045,si*.82],[c+dx,.631+j*.045,si*.82],.105,.105,'rubber',8)
 box(c,.71,0,1.68,.27,1.48,'dark')
wheel=0
for xx,w in [(-2.48,1.71),(-.23,1.44),(1.65,1.14)]:
 box(xx,.69,.28,w,.44,1.15,'dark')
 for j in range(math.ceil(w/.15)):box(xx-w/2+j*.15,.685,.873,.029,.34,.043,'rail')
for xx in [-8.58,8.54]:box(xx,.72,0,.28,.18,.23,'dark')
tag('roof-mounted equipment and sprung collector')
for xx in [-4.88,-1.51,2.38]:
 box(xx,3.865,0,1.54,.137,1.28,'cab');box(xx,3.965,0,1.44,.13,1.18,'skin')
 for j in range(11):box(xx-.61+j*.122,4.034,0,.034,.024,.98,'dark')
for xx in [5.85,6.40,6.91]:tube([xx,3.80,0],[xx,4.0,0],.075,.066,'cream',8)
for si in [-1,1]:
 a=np.array([5.64,4.,si*.31]);b=np.array([6.71,4.81,si*.31]);c=np.array([5.96,5.215,si*.31]);tube(a,b,.028,.024,'dark',8);tube(b,c,.024,.021,'rail',8)
tube([5.96,5.215,-.84],[5.96,5.215,.84],.025,.025,'dark',12)
# Compact binary vertex: xyz,normals+wheel joint,colour/alpha, physical rough/metal. Local model is instanced twice.
raw=bytearray();
for vx,m in zip(geo,mats):
 x,y,z,nx,ny,nz,Rc,Gc,Bc,rough,metal,j=vx;raw.extend(struct.pack('<3f4b4B4B',x,y,z,*[round(i*127)for i in [nx,ny,nz]],j,Rc,Gc,Bc,32 if m=='glass'else 255,round(rough*255),round(metal*255),1 if m=='lamp'else 2 if m=='tail'else 0,0))
with open(out/'yomichi-local-car.bin.gz','wb')as of:
 with gzip.GzipFile(filename='',fileobj=of,mode='wb',mtime=0,compresslevel=7)as gz:gz.write(raw)
meta={'vertexCount':len(geo),'stride':24,'triangles':len(geo)//3,'length':17.3,'railGauge':1.067,'wheelRadius':.43,'wheelX':wheelpos,'bogieX':[-5.17,5.17],'jointABI':{'body':0,'rotatingAxles':[1,2,3,4],'nonRotatingSteeringTrucks':[5,6]},'groups':labels,'origin':'railhead under longitudinal centre, X longitudinal, Y vertical','licence':'Original fictional Yomichi local service. No copied brands, photos or external models.'};(out/'yomichi-local-car.json').write_text(json.dumps(meta,indent=2));print(len(geo)//3,'triangles',len(raw),'bytes')
