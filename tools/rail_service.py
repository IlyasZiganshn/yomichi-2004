"""Measured metre railway corridor, separate original Japanese urban structures. Repair, maintain and verify on the walking district, not a static backdrop."""
from pathlib import Path
import math,json
import numpy as np
R=150;MAX=math.radians(55);Z=-29.95;G=[]
def pose(s):
 sg=1 if s>=0 else -1;t=max(0.,abs(s)-34);a=min(t/R,MAX);b=max(0.,t-R*MAX)
 return (s if t==0 else sg*(34+R*math.sin(a)+b*math.cos(a)),Z+sg*(R*(1-math.cos(a))+b*math.sin(a)),math.cos(a),math.sin(a))
def p(s,n,y):
 x,z,dx,dz=pose(s);return [x-dz*n,y,z+dx*n]
def emit(ps,role,name,color,norm=None):
 a=np.asarray(ps);n=np.cross(a[1]-a[0],a[2]-a[0]);l=np.linalg.norm(n)
 if l<1e-10:return
 n=n/l
 if norm is not None and np.dot(n,norm)<0: ps=ps[::-1];a=np.array(ps);n=-n
 i=max(range(3),key=lambda j:abs(n[j]));U=[[round(v[0 if i!=0 else 2]/1.4,5),round((-v[2]if i==1 else -v[1])/1.4,5)]for v in ps]
 G.append([[[round(el,5)for el in v]for v in ps],[round(el,6)for el in n],color,name,U,role])
def slab(s,t,a,b,y,h,r,name,col):
 q=[p(s,a,y),p(t,a,y),p(t,b,y),p(s,b,y),p(s,a,y+h),p(t,a,y+h),p(t,b,y+h),p(s,b,y+h)]
 for ii in [(0,1,2,3),(7,6,5,4),(1,0,4,5),(2,1,5,6),(3,2,6,7),(0,3,7,4)]:emit([q[i]for i in ii],r,name,col)
def strip(s,t,n0,n1,h0,h1,r,name,col):
 emit([p(s,n0,h0),p(t,n0,h0),p(t,n1,h1),p(s,n1,h1)],r,name,col,norm=[0,1,0])
def wall(s,t,n,y,y2,r,name,col):
 a=[p(s,n,y),p(t,n,y),p(t,n,y2),p(s,n,y2)];emit(a,r,name,col);emit(a[::-1],r,name,col)
# Replacement recognizes only formerly outlying strips and the overhead wiring, never the main existing crossing deck.
rm=['Continuous narrow gauge rail to bend','Timber sleepers east and west of crossing','Rail electrification contact mast clear of running envelope','Catenary cantilever steel horizontal','Catenary registration arm','Hard drawn copper contact conductor']
for side in [-1,1]:
 # 1.067m gauge measured from the original segment. Real rail flange, web and burnished head in one metric profile.
 for j in range(14,185):
  a,b=sorted([side*j,side*(j+1)])
  for center in [-.5335,.5335]:
   L=[(-.057,.042),(.057,.042),(.054,.054),(.011,.063),(.009,.113),(.033,.120),(.034,.133),(.023,.139),(-.023,.139),(-.034,.133),(-.033,.120),(-.009,.113),(-.011,.063),(-.054,.054)]
   for k,(n,h)in enumerate(L):
    m,h2=L[(k+1)%len(L)];col=0x878784 if min(h,h2)>.12 else 0x58574f if min(h,h2)>.115 else 0x635447
    emit([p(a,center+n,h),p(a,center+m,h2),p(b,center+m,h2),p(b,center+n,h)],222,'Rail | rolled head, web and foot',col)
  strip(a,b,-1.08,1.08,-.025,-.025,218,'Crushed stone ballast crown',0x585551)
  strip(a,b,-1.68,-1.08,-.146,-.025,218,'Compacted shoulders of track bed',0x6b655c);strip(a,b,1.08,1.68,-.025,-.146,218,'Compacted shoulders of track bed',0x6b655c)
 for j in range(271):
  s=side*(14.20+j*.63);slab(s-.093,s+.093,-1.,1.,-.023,.065,220,'Rail | creosoted sleepers',0x615449 if j%4 else 0x695c50)
 # Deep curved tunnel. Road deck and a garden slope sit physically ABOVE it; terrain walls don't invade rolling stock.
 # East: concrete cut-and-cover beneath a descending hillside. West: partly enclosed goods station, brick-and-steel retaining arcade.
 first=50 if side>0 else 54
 for j in range(first,185,2):
  a,b=sorted([side*j,side*(j+2)]);k=(j-first)//2
  ceil=6.30 if side>0 else 6.56;top=ceil+.52
  slab(a,b,-3.11,-2.76,-.12,ceil+.12,218,'Higashi approach | in-situ concrete lining' if side>0 else 'West goods arcade | plastered retaining pier',0x898d83 if side>0 else 0x9b8973)
  slab(a,b,2.76,3.15,-.12,ceil+.12,218,'Seaward retaining arcade wall',0x87887e if side>0 else 0x9b8c78)
  slab(a,b,-3.25,3.28,ceil,.52,218,'Bridge soffit and crown | occupied original structure',0x878b80)
  # Modestly varying crest and plan, sheds on one bank, tended hillside opposite; not a horizon-coloured polygon.
  if side>0:
   for n,h,m,v in [(-8.1,-.16,-4.55,top+.055),(-4.55,top+.055,-1.2,top+.48),(-1.20,top+.48,3.32,top+.37),(3.32,top+.37,9.75,2.22)]:
    strip(a,b,n,m,h,v,231,'Higashi soil above railway cutting',0x665337 if k%6 else 0x705b45)
  else:
   strip(a,b,-3.75,3.85,top+.08,top+.1,218,'West goods loading terrace',0x838078)
  if k%5==0:
   for n in [-2.66,2.66]:slab(a,a+.22,n-.095,n+.095,0,ceil,218,'Portal structural pilaster',0x74786e)
 # Open wing walls at the mouth, not an axis-aligned black plane. Rail vehicle remains continuously visible as it enters the opening.
 for j in range(0,11):
  s1=first-11+j;s2=s1+1;a,b=sorted([side*s1,side*s2]);h1=.44+j*.48;h2=h1+.48
  for n in [-1,1]:
   e1=n*(4.46-(j/11)*1.40);e2=n*(4.46-((j+1)/11)*1.40)
   pa,pb=side*s1,side*s2;points=[p(pa,e1,-.13),p(pb,e2,-.13),p(pb,e2,h2),p(pa,e1,h1)]
   emit(points,218,'Splayed portal retaining wall',0x909386);emit(points[::-1],218,'Splayed portal retaining wall inner lining',0x7b7e72)
   emit([p(pa,e1,h1),p(pb,e2,h2),p(pb,e2+n*.26,h2),p(pa,e1+n*.26,h1)],218,'Dressed concrete portal cap',0xa5a598,norm=[0,1,0])
 # Original station depot with useful volume, not a flat hoarding far away.
 if side<0:
  for room,ss in enumerate((82.7,98.4,111.5)):
   s=-ss;ys=top+.10;w=8.4+1.1*room;d=6.8+room*.28
   slab(s-w/2,s+w/2,-3.75,-3.55,ys,2.93,233,'West freight terrace | plastered back elevation',0xa99a86)
   for off in [-w/2,w/2]:slab(s+off-.065,s+off+.065,-3.70,d-3.70,ys,2.88,220,'West freight terrace | timber store end',0x817569)
   for off in [-w/2,0,w/2]:slab(s+off-.055,s+off+.055,2.68,2.80,ys,3.0,220,'West receiving porch post',0x807364)
   strip(s-w/2-.34,s+w/2+.34,-4.04,-.52,ys+3.09,ys+4.10,221,'Low pitched freight-depot tile roof',0x626361)
   strip(s-w/2-.34,s+w/2+.34,-.52,d-3.55,ys+4.10,ys+3.02,221,'Low pitched freight-depot tile roof',0x64645f)
for j in range(-186,186,2):
 # Staggered contact wire is small enough for the collector shoe at every s.
 a=j;b=j+2;slab(a,b,-.009,.009,5.379,.018,222,'Hard drawn copper contact conductor',0x6a6256)
for s in range(-171,182,24):
 # Mast on the south side. Inside covered spaces wires are suspended at the roof.
 if s>50 or s<-54:
  slab(s-.045,s+.045,-.035,.035,5.40,.83,222,'Bolted overhead suspension within bridge',0x585c58)
 else:
  slab(s-.085,s+.085,3.42,3.60,-.08,6.26,222,'Rail electrification right-of-way mast',0x697268)
  slab(s-.042,s+.042,-.08,3.6,5.78,.07,222,'Cantilever overhead contact support',0x697068)
  slab(s-.018,s+.018,-.02,.02,5.40,.38,222,'Catenary registration bar',0x666961)
D=Path(__file__).resolve().parents[1];name='rail-service';(D/'sources'/f'{name}.json').write_text(json.dumps({'removeObjects':rm,'geo':G,'materials':{},'cut':[],'actions':[]},separators=(',',':')))
print('Rail geometry',len(G),'quads; gauge 1.067 m, tangent 68m, R150m, centerline 370m, covered cut + original freight depot.')
