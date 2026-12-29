"""Dry residential lane: reconstruct metric roadway, ground crossfall, open drainage channels and purpose-dependent aprons from the archived outline, including the approach behind the original start."""
from pathlib import Path
import json,gzip,numpy as np,math
D=Path(__file__).resolve().parents[1];src=json.load(gzip.open(D/'sources/r21-scene.json.gz','rt'));old='Age study | 33m asymmetric carriageway'; stations={}
for v,n,c,name,uv,r in src['geo']:
 if name==old:
  for x,y,z in v:stations.setdefault(round(z,4),set()).add(x)
st=[(z,min(xs),max(xs))for z,xs in sorted(stations.items())]+[(14.15,-2.87,2.86),(17.5,-3.24,2.61),(22.,-3.65,2.22)]
Z,L,R=np.array(st).T;G=[];mats={210:{'name':'worn fine dry road surfacing','texture':'clean_asphalt'},211:{'name':'precast drainage concrete','texture':'concrete_floor_02'},212:{'name':'domestic soil','texture':'brown_mud_03'},213:{'name':'dry aggregate','texture':'brown_mud_03'},214:{'name':'steel drain bar','metallic':.55},215:{'name':'fresh road repair asphalt','texture':'clean_asphalt'},216:{'name':'aged residential concrete apron','texture':'concrete_floor_02'}}
def edge(z,sign):return float(np.interp(z,Z,L if sign<0 else R))
def q(v,col,name,rol,n=None,uv=None):
 a=np.array(v,dtype=float)
 if n is None:
  n=np.cross(a[1]-a[0],a[2]-a[0]);n=n/np.linalg.norm(n)
 if uv is None:uv=[(i[0]/(1.9 if rol in(210,215) else 2.4),-i[2]/(1.9 if rol in(210,215)else 2.4)) for i in a]
 G.append([np.round(a,6).tolist(),[round(float(i),5)for i in n],col,name,uv,rol])
def h(s,z):return (.037*max(0,1-abs(s)**1.65))*min(1,max(0,(z+22.64)/3))
# Continuous road carpet, tessellated to avoid light/material jumps at the old z=10.25 terminus.
stations=sorted(set(Z.tolist()+[float(z)for z in np.arange(-22.0,22.,.75)]))
for z0,z1 in zip(stations,stations[1:]):
 for s0,s1 in zip([-1,-.75,-.35,0,.35,.75],[-.75,-.35,0,.35,.75,1]):
  a=[]
  for s,z in ((s0,z0),(s0,z1),(s1,z1),(s1,z0)):
   x=edge(z,-1)+(edge(z,1)-edge(z,-1))*(s+1)*.5;a.append([x,h(s,z),z])
  q(a,0x454646,'Residential carriageway fine dry binder',210)
# Leaf gutters and shop aprons are changing civil structures rather than one planar shoulder.
for sign in [-1,1]:
 for i,z0 in enumerate(np.arange(-22.64,21.99,.52)):
  z1=min(z0+.516,22.);mid=(z0+z1)/2;entrance=(sign>0 and ((3.12<mid<11.5)or(-10.22<mid<-3.8)))or(sign<0 and ((-5.7<mid<.92)or(2.3<mid<11.9)))
  wide=(.91+.15*math.sin(mid*.51+sign))if not entrance else max(.81,(abs((3.64 if sign>0 else -3.72)-edge(mid,sign))))
  def rect(u0,u1,y0,y1,col,nm,role,zlo=z0,zhi=z1):
   q([[edge(z,sign)+sign*u,y,z]for u,y,z in [(u0,y0,zlo),(u0,y0,zhi),(u1,y1,zhi),(u1,y1,zlo)]],col,nm,role,n=[0,1,0])
  rect(.015,.056,.009,.016,0x696b67,'Narrow precast gutter lip',211);rect(.056,.214,-.031,-.031,0x53564c,'Open drain mineral sediment',212);rect(.216,.265,.026,.044,0x747774,'Precast concrete channel outer rim',211)
  if entrance or i%9 in (0,1):
   rect(.043,.229,.019,.028,0x777976,'Individual lift-out concrete cover',211,z0+.014,z1-.012)
   if i%2==0:rect(.105,.168,.029,.03,0x343935,'Drain lid lifting slot',214,z0+.215,z0+.256)
  # genuinely different apron panels at houses and small shops; uncured soil around pots, gravel in gaps.
  garden=not entrance or (sign<0 and 6.5<mid<10.5)
  bands=((.265,wide+.16,212,0x594d39,'Garden beds with fine earth'),(wide+.16,wide+.34,213,0x746851,'Crushed aggregate verge')) if garden else ((.265,wide+.16,216,0x827e74,'Shop approach concrete panels'),)
  for a,b,r,c,nm in bands:
   rect(a,b,.044,.061,c,nm,r,z0 if r!=216 else z0+.003,z1 if r!=216 else z1-.003)
# Two irregular municipal utility covers with cast raised rim, bolt heads, concentric ribbing.
def circle(x,y,z,r,color,nm,role,seg=32):
 for i in range(seg):
  a=i*2*math.pi/seg;b=(i+1)*2*math.pi/seg
  q([[x,y,z],[x+r*math.cos(b),y,z+r*math.sin(b)],[x+r*math.cos(a),y,z+r*math.sin(a)],[x,y,z]],color,nm,role,[0,1,0])
for x,z,r in [(-.78,6.6,.27),(.91,-9.4,.22)]:
 s=((x-edge(z,-1))/(edge(z,1)-edge(z,-1)))*2-1;y=h(s,z)+.003
 circle(x,y,z,r+.028,0x585955,'Inset road repair collar',215)
 circle(x,y+.001,z,r,0x535752,'Cast utility cover',214)
 for radius in(.061,.116,.174):
  for i in range(32):
   a=i*math.tau/32;b=(i+1)*math.tau/32
   q([[x+t*math.cos(m),y+.003,z+t*math.sin(m)] for t,m in [(radius,a),(radius,b),(radius+.006,b),(radius+.006,a)]],0x63645d,'Raised casting pattern on cover',214,[0,1,0])
# A local reinstated utility repair uses independent paving direction and a low crown matching the live road.
# This is not a strip extending across the whole road, and it casts no fake blob shadows.
mats[226]={'name':'dense bituminous hand-compacted utility reinstatement','texture':'clean_asphalt','roughness':.80}
outline=[(-1.96,11.91),(-1.04,11.86),(-.99,12.34),(-.92,13.40),(-.99,13.96),(-1.89,14.02),(-2.06,13.54),(-2.07,12.35)]
cx=sum(x for x,z in outline)/len(outline);cz=sum(z for x,z in outline)/len(outline)
def ground(p):
 x,z=p;s=2*(x-edge(z,-1))/(edge(z,1)-edge(z,-1))-1;return [x,h(s,z)+.0035,z]
def chart(p):x,y,z=p;return [(x*.63-z*.78)/1.57+.23,(x*.78+z*.63)/1.57+.71]
for i,a in enumerate(outline):
 b=outline[(i+1)%len(outline)];pts=[ground((cx,cz)),ground(b),ground(a),ground((cx,cz))];q(pts,0x3c3e3e,'Local 2004 utility deck road reinstatement',226,n=[0,1,0],uv=[chart(v)for v in pts])
p=D/'sources/pavement.json';p.write_text(json.dumps({'geo':G,'cut':[],'removeObjects':[old,'Unequal verge depth, crowns tied to plots','Unequal verge depth, crowns tied to plots.001'],'materials':mats},separators=(',',':')));print(len(G),'metric pavement faces')
