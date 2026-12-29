"""Aki4: Higashi E2 recessed domestic entry / Nishi W3 garden-loggia. Authored metre geometry.
Preserve the signed Aki2/Aki3 inputs without mutation. Frames built with cut-to-length UVs, narrow scan strips,
ladder-lap boards, actual interior and lit pockets. Each pane retains a separate mesh and dielectric role.
"""
from pathlib import Path
import hashlib,json,gzip,math,sys,os
import build_street as S
from build_street import box,quad,face,casing,window,opening,roof,curtain,gutter,room,collide,rail,cylinder,lot
from math import sin,cos,pi,ceil
D=Path(__file__).resolve().parent
S.mat(232,'unvarnished greyed cut timber','776c5c',.77,0,None,.5)
S.mat(233,'mineral lime render, float marks','aaa493',.89,0,None,2.)
S.mat(234,'untreated planed sugi single board','936c49',.71,0,'japanese_cedar_planks',1.13)
S.mat(235,'vegetable garden cultivation soil','55473a',.87,0,None,2.)
for r,key in [(232,'rough_wood'),(233,'plastered_wall')]:
 S.materials[r]['texture']={typ:'next-materials/'+key+'_'+kind+'.jpg' for typ,kind in [('baseColor','diff'),('normal','nor_gl'),('orm','arm'),('displacement','disp')]}
S.materials[235]['scan']='brown_mud_03'
S.materials[232]['measuredScanSpanMetres']=.5;S.materials[233]['measuredScanSpanMetres']=2.;S.materials[234]['measuredScanSpanMetres']=1.13
def timber(n,lo,hi,m=232,coll=False,offset=.0,bevel=.0038):
 # Eight beveled edges in continuous length. In photo scan grain follows V.
 # Avoid drawing texture already representing multiple boards across physical 10cm beam.
 lz=[hi[i]-lo[i] for i in range(3)];d=max(range(3),key=lz.__getitem__);s=(d+1)%3;t=(d+2)%3
 W=lz[s];H=lz[t];B=min(bevel,W*.2,H*.2);span=S.materials[m]['metresPerRepeat']
 X=[(B,0),(W-B,0),(W,B),(W,H-B),(W-B,H),(B,H),(0,H-B),(0,B)]
 def pt(j,x):
  p=list(lo);p[d]+=x;p[s]+=X[j][0];p[t]+=X[j][1];return tuple(p)
 for j in range(8):
  k=(j+1)%8;lat=math.dist(X[j],X[k]);u=.31+offset%0.24 if m==234 else .10+offset%0.6
  v=(.197+offset*2.21)%1
  P=[pt(j,0),pt(k,0),pt(k,lz[d]),pt(j,lz[d])]
  face(n,P,m,[(u,v),(u+lat/span,v),(u+lat/span,v+lz[d]/span),(u,v+lz[d]/span)])
 for length,reverse in [(0,True),(lz[d],False)]:
  # Face caps use same rough, relatively isotropic transverse sample. Do not paint saw rings.
  points=[pt(j,length) for j in range(8)];center=tuple(sum(p[k]for p in points)/8 for k in range(3))
  for j in range(8):
   p=[center,points[j],points[(j+1)%8]]
   if reverse:p=p[::-1]
   face(n+' saw-cut end',p,m,[(.58+(q[s]-lo[s])/span,.63+(q[t]-lo[t])/span)for q in p])
 if coll:collide(n,*lo,*hi)
def siding(n,l,r,v,low,top,seed,lap=.157,return_wall=False):
 # A family of original scarf-lapped weatherboarding, top tucked in over lower board.
 # Tenon joints are staggered with construction lengths, never a tiled bevel texture.
 N=max(1,round((top-low)/lap))
 for j in range(N):
  h=low+j*(top-low)/N;hh=low+(j+1)*(top-low)/N-.0008
  # scarce joints rather than a barcode of vertical seams
  cuts=([l,l+(r-l)*(.44+.11*sin(seed*13+j*5)),r] if r-l>2.7 and j%3!=0 else [l,r])
  for ii,(a,b) in enumerate(zip(cuts,cuts[1:])):
   a+=.0018;b-=.0018
   def P(u,d,y):return(d,u,y) if return_wall else (u,d,y)
   z0=v-.012-.002*sin(seed*5+j*.71)
   uv0=.201+((seed*.162+j*.061+ii*.355)%.44);vv=((seed*.39+j*.19+ii*.46)%1)
   # Width is across narrow part of ORIGINAL SINGLE wood beam; V follows physical length along u.
   span=.5
   p=[P(a,z0,h),P(b,z0,h),P(b,v+.003,hh),P(a,v+.003,hh)]
   face(n+' individual lap face',p,232,[(uv0,vv),(uv0,vv+(b-a)/span),(uv0+(hh-h)/span,vv+(b-a)/span),(uv0+(hh-h)/span,vv)])
   # visible underside of actual board nose (not a dark line over diffuse); front step can occlude.
   quad(n+' underside of 14mm lap',P(a,z0,h),P(a,v+.015,h+.002),P(b,v+.015,h+.002),P(b,z0,h),232)
   for u in [a,b]:
    quad(n+' return end',P(u,z0,h),P(u,v+.003,hh),P(u,v+.021,hh),P(u,v+.018,h),232)
def renderbay(n,l,r,v,lo,h):
 box(n+' 35mm mineral infill',l,v,lo,r,v+.045,h,233)
def parapet_wall(n,lo,hi):
 box(n+' lime render core',*lo,*hi,233,True)
def shoes(n,u,v,start,top,w=.12):
 box(n+' cut stone foot',u-.014,v-.012,.065,u+w+.014,v+w+.012,start+.003,139,True)
 timber(n+' dry post',(u,v,start),(u+w,v+w,top),232,True,u*.123)
def laundryrail(n,l,r,v,bot):
 # Laundry washed at the coin laundry opposite. Physical spun fabric with selvages, no textures of linen on wall.
 rail(n+' galvanised drying rail',(l-.03,v,bot+.91),(r+.02,v,bot+.91),.014,137)
 for i,(left,width,m) in enumerate([(l+.06,.27,157),(l+.48,.32,158),(l+1.0,.38,147)]):
  if left+width>r:continue
  for j in range(7):
   x=left+width*j/7;xx=left+width*(j+1)/7
   def P(u,k,bot_):return (u,v-.032+sin(k*1.3+i)*(.032 if bot_ else .011),bot+(.14+.031*cos(k*.63+i) if bot_ else .88))
   quad(n+' hanging work towel '+str(i),P(x,j,1),P(xx,j+1,1),P(xx,j+1,0),P(x,j,0),m)
def entrydoor(n,l,r,v,bot,h):
 timber(n+' bottom rail',(l,v,bot),(r,v+.062,bot+.11),234)
 box(n+' timber enclosed domestic door',l,v+.062,bot+.005,r,v+.108,h,134,True)
 for u in [l,r-.063]:timber(n+' sliding leaf stile',(u,v,bot),(u+.063,v+.061,h),232)
 for i in range(max(2,round((r-l)/.095))):
  u=l+.083+i*.091
  if u+.02<r-.06:timber(n+' vertical lattice',(u,v-.008,bot+.36),(u+.019,v+.019,h-.12),234,offset=i*.052)
 timber(n+' head rail',(l,v,h-.11),(r,v+.055,h),234)
def porchside(n,u,f,b,h,m):
 # open side colonnade returns; shelving or garden visible through, not solid fake panels.
 timber(n+' head',(u-.057,f,h-.136),(u+.057,b,h),m)
 for j,v in enumerate([f,f+(b-f)*.53,b-.10]):shoes(n+' pier',u-.052,v,.28,h-.084,.102)
def E2():
 lot('E2 Nakatani | kitchen and open genkan',3.70,-.345,1)
 a,b=-2.40,2.40;D0=4.52
 # Family kitchen is pushed back; a real built side room encloses only the north end of entrance court.
 room('family rooms',a+.06,b-.08,1.21,D0,.326,2.74,233,131)
 box('raised foundation under domestic rooms',a+.06,1.11,.07,b-.08,D0,.326,139)
 box('exposed entrance concrete threshold',a+.09,.15,.065,.048,1.42,.155,139)
 box('stone threshold transition to raised floor',a+.24,.87,.15,.06,1.47,.248,139)
 shoes('front corner post',a+.14,.18,.26,2.59);shoes('return post',.036,.19,.255,2.59)
 timber('entry head',(a+.05,.16,2.34),(.28,.36,2.58),232)
 parapet_wall('return between entrance and kitchen',(.16,.20,.15),(.35,1.48,2.58))
 # Recessed door and sidelight are over a metre behind drip line. No accessible private home beyond closed door.
 parapet_wall('entry left jamb',(a+.12,1.21,.326),(-2.02,1.39,2.72))
 entrydoor('resident sliding lattice leaf',-2.02,-1.01,1.265,.327,2.24)
 window('genkan glazed sidelight',-.98,-.35,1.29,.62,2.22,1,131,True)
 box('wall below entrance sidelight',-.98,1.23,.326,-.35,1.41,.62,233,True)
 box('sidelight protective backing',-.98,1.46,.62,-.35,1.50,2.22,158,True)
 parapet_wall('niche right wall',(-.35,1.225,.326),(.32,1.41,2.72))
 parapet_wall('plaster beam pocket',(a+.12,1.23,2.23),(.33,1.39,2.74))
 # Slightly projecting kitchen bay: separate wall openings and luminous ordinary rear daylight.
 room('projecting kitchen bay',.34,b-.09,.33,2.11,.332,2.77,233,131)
 box('below kitchen casement',.34,.31,.332,b-.09,.49,.91,139,True)
 siding('sugi on kitchen apron',.37,b-.12,.301,.36,.903,.56)
 for u in [.36,b-.23]:timber('kitchen window corner post',(u,.32,.89),(u+.117,.48,2.51),232,True,u*.132)
 window('kitchen two sliding sashes',.485,b-.235,.424,.93,2.30,2,135)
 box('fixed kitchen sill',.474,.379,.918,b-.22,.595,.946,134)
 box('over kitchen lights',.35,.31,2.30,b-.1,.54,2.77,233)
 # Countertop profile, enamel sink and simple tubular faucet; not generic rows of props.
 box('countertop substructure',.61,.95,.338,b-.29,1.54,.867,140)
 box('worktop left of sink',.57,.905,.86,1.08,1.59,.908,143)
 box('worktop right of sink',1.79,.905,.86,b-.23,1.59,.908,143)
 for v0,v1 in [(.905,1.02),(1.45,1.59)]:box('rim surrounding genuine sink void',1.06,v0,.867,1.805,v1,.908,137)
 box('sink basin bottom',1.08,1.02,.687,1.786,1.451,.702,137)
 rail('faucet riser',(1.63,1.506,.902),(1.63,1.506,1.205),.014,137)
 rail('faucet over sink',(1.63,1.506,1.205),(1.63,1.28,1.205),.014,137)
 curtain('work curtain partly drawn',.53,.88,.722,1.08,2.27,158,1)
 # L-shaped sheet zinc entrance roof and main tiled gable with pitched shoulders.
 roof('shallow metal entrance and kitchen hood',a-.12,b+.03,-.105,1.70,2.62,.17,156,.81)
 roof('setback main house roof',a-.14,b+.13,1.02,D0+.19,2.85,.47,133,.50)
 for u in [a+.24,-1.35,-.47,.39,1.22,b-.34]:
  timber('underside exposed rafter',(u-.03,-.062,2.522),(u+.035,1.51,2.605),232,offset=u*.178)
 gutter('roof drainage',a-.13,b-.03,-.128,2.572,b-.14)
 # Low masonry side wall and private planter set well inside old lot.
 box('entry enclosure side, old block',(a+.04),.26,.066,a+.17,1.27,.59,139,True)
 timber('household wood slats under awning',(-.98,.82,2.28),(-.40,.87,2.32),234)
def W3():
 lot('W3 Arakawa | domestic garden loggia',-3.22,-8.25,-1)
 l,r=-2.083,2.08;back=6.47
 # Residential/rear chamber; front 1.3-1.8m is a true domestic court, not paving painted onto the wall.
 room('ground floor rooms',l+.03,r-.04,1.68,back,.346,2.72,233,131)
 box('raised concrete housing base',l+.02,1.64,.066,r-.025,back,.345,139)
 for lo,hi in [(l+.10,-1.81),(-.26,.07),(1.27,r-.15)]:
  parapet_wall('timber frame infill at recessed rooms',(lo,1.68,.346),(hi,1.855,2.71))
 for lo,hi in [(-1.81,-.26),(.07,1.27)]:
  window('sliding garden lights',lo,hi,1.764,.688,2.355,2,131,True)
  box('bedroom wall below garden light',lo,1.69,.346,hi,1.86,.687,233,True)
  curtain('thin dwelling curtains',lo+.041,hi-.05,2.03,.69,2.345,157 if lo<0 else 158)
  collide('fixed garden window',lo,1.74,.68,hi,1.768,2.35)
 box('top of engawa openings',l+.08,1.66,2.36,r-.09,1.86,2.72,233)
 # Raised warm floor extends to actual colonnade; open at oblique approach, board runs in proper direction.
 for j in range(10):
  v=.52+j*.111
  timber('board of outdoor gallery',(l+.09,v,.303),(r-.1,v+.106,.343),234,offset=j*.094,bevel=.002)
 # Main joists project beyond foundation; load path visible from public street.
 for u in [l+.15,-.62,.59,r-.29]:
  box('joist masonry foot',u,.67,.067,u+.18,1.21,.204,139)
  timber('outdoor gallery bearer',(u,.52,.202),(u+.123,1.77,.301),232,offset=.31*u)
 for u in [l+.13,-.09,r-.24]:
  shoes('front of outdoor loggia',u,.46,.307,2.68,.12)
 timber('gallery lintel',(l-.03,.44,2.46),(r,.61,2.69),232)
 roof('front low canopy',l-.18,r+.14,.13,2.11,2.69,.24,156,.92)
 porchside('open north side revealing interior',r-.2,.51,1.73,2.65,232)
 # Real upper floor with veranda, inset 1.1m from lower eave; junction catches sunlight independent of color.
 room('second storey family room',l+.29,r-.33,2.11,5.96,2.90,4.88,233,131)
 parapet_wall('upstairs ends left',(l+.29,2.11,2.90),(-1.38,2.28,4.87))
 parapet_wall('upstairs ends right',(.99,2.11,2.90),(r-.33,2.28,4.87))
 box('upper gallery transom',-1.38,2.11,4.46,.99,2.29,4.87,233)
 window('upper household balcony opening',-1.381,.991,2.192,3.02,4.46,3,135)
 curtain('upper household curtain',-.76,.96,2.39,3.04,4.44,157)
 for h in [2.88,3.03]:
  timber('upstairs balcony rim',(l+.30,.98,h),(r-.26,1.10,h+.10),232)
 box('cantilever balcony floor',l+.30,.98,2.92,r-.27,2.19,3.02,139)
 for u in [l+.34,-1.02,-.07,.87,r-.37]:
  timber('veranda rail upright',(u,.988,3.02),(u+.053,1.05,3.89),232,offset=.06*u)
 for i in range(20):
  u=l+.397+i*.160
  if u+.056<r-.31:timber('spaced balcony laths',(u,.987,3.21),(u+.055,1.012,3.79),232,offset=.05*i)
 timber('veranda handrail',(l+.30,.963,3.84),(r-.26,1.074,3.91),232)
 laundryrail('period household washing',-1.23,1.13,1.31,3.05)
 roof('upper hipped-looking tile ridge',l+.03,r-.09,1.81,6.16,4.96,.53,133,.52)
 # Vegetable plot is next to rather than pasted on gallery. Real uneven rows and three climbing frames.
 a,b=.67,1.98;f=-.11;k=.41
 for q in [(a-.02,f-.025,.066,b+.03,f+.028,.185),(a-.02,k-.02,.066,b+.03,k+.034,.185),(a-.02,f,.065,a+.055,k,.185),(b-.046,f,.065,b+.03,k,.185)]: box('household raised vegetable bed',*q,139)
 box('soil enclosed by sleeper bed',a+.055,f+.035,.09,b-.045,k-.027,.172,235)
 for u in [a+.14,a+.50,a+.86,b-.13]:
  for s in [1,-1]:rail('bamboo climbing-bean poles',(u,.145+s*.146,.174),(u,.145-s*.015,1.34),.009,131)
 rail('climbing-frame crosspiece',(a+.08,.146,1.29),(b-.05,.146,1.29),.013,131)
 for i in range(7):
  u=a+.13+i*.158
  for j in range(5):
   angle=i*1.91+j*.97;h=.229+j*.14+(.038*i%0.12);v=.13+.025*sin(angle)
   px=u+.027*sin(angle);L=.078 if j%3 else .052
   rail('slender climbing bean stem',(u,.14,h-.045),(px,v,h+.08),.0028,134)
   # Folded ovate compound leaves; unknown species avoided, broad silhouette and occluded interior not a particle.
   for m in [0,2.08,4.19]:
    ang=angle+m;dx=cos(ang);dy=sin(ang);P=(px,v,h);T=(px+L*dx,v+L*dy,h+.022)
    A=(px+L*(.47*dx-.22*dy),v+L*(.47*dy+.22*dx),h+.029);B=(px+L*(.49*dx+.22*dy),v+L*(.49*dy-.22*dx),h+.013)
    face('young legume trifoliate leaflet',[P,A,T],158);face('young legume trifoliate leaflet',[T,B,P],158)
 # transverse timber gate to occupied passage; no wall across public route.
 for i in range(8):
  u=l+.16+i*.123
  timber('garden side gate slats',(u,.12,.16),(u+.095,.154,.88-.055*abs(i-3.5)/4),232,offset=i*.079)
 timber('gate offset rail',(l+.14,.15,.64),(l+1.16,.191,.70),232)
 gutter('lower canopy downspout',l+.02,r-.02,.104,2.65,l+.12)
def existing_west():
 # Remove and rebuild actual named faces/solids, no coincident double cladding over frozen accepted frontages.
 rm=set()
 def drop(n):rm.add(S.B+' | '+n)
 lot('W2 Kikuya ramen',-3.42,-2.425,-1);a,b=-3.17,3.17
 for n in ['low cedar wainscot','lower board joints','long mortised head','heavy post separating bays','upper plaster-and-beam division','solid divider plaster upstairs','second storey apron','second storey tie beam']:drop(n)
 collide('sash wainscot solid',-.93,.23,.145,b-.17,.36,.8)
 box('wainscot mass behind laps',-.93,.26,.145,b-.17,.36,.80,130)
 siding('lap-jointed kitchen counter outside',-.93,b-.17,.222,.145,.8,.33,.122)
 timber('continuous mortised lintel',(a,-.004,2.30),(b,.32,2.61),232,offset=.44)
 timber('stile beside noren',(-1.32,.15,.145),(-1.15,.42,2.62),232,True,.46)
 for i,u in enumerate([a+.11,-.84,.1,b-.28]):
  timber('actual upper frame post',(u,.642,3.19),(u+.13,.902,4.46),232,offset=i*.125)
 renderbay('mineral panel inset behind posts',-.71,.10,.714,3.23,4.44)
 timber('through beam below eave',(a+.13,.635,4.40),(b-.14,.86,4.73),232,offset=.38)
 box('apron below upper lights',a+.13,.735,2.80,b-.14,.89,3.23,130)
 siding('property-length upper apron boards',a+.13,b-.14,.683,2.80,3.23,.75,.142)
 lot('W1 Imai house',-4.09,7.115,-1);a,b=-4.46,4.49
 for n in ['upper plaster patch','midwall plaster','recessed rear facade left','window wainscot','bedroom wood spandrel','bedroom lintel','exposed porch posts','workshop lower infill']:drop(n)
 for lo,hi in [(a+.08,-2.82),(.07,2.08)]:
  parapet_wall('framed lime render faced recess',(lo,1.404,.24),(hi,1.55,3.04))
  # posts stand proud of the infill, while domestic shopfront six metres away intentionally remains different.
  for i,u in enumerate([lo+.015,hi-.103]):
   timber('joined uprights enclosing entry plaster',(u,1.346,.24),(u+.091,1.482,3.06),232,offset=.18*i)
  timber('low sill around framed bare plaster',(lo,1.345,.24),(hi,1.476,.361),232,offset=.15)
 for u in [-2.82,.08,2.08,b-.22]:
  timber('mortised porch upright',(u,.56,.23),(u+.115,.68,3.04),232,offset=u*.441)
 for lo,hi in [(a+.61,-2.97),(-.48,.04),(1.71,b-1.80)]:renderbay('upper wall float finish',lo,hi,2.06,3.60,4.63)
 timber('bedroom lintel, grain along span',(a+.61,2.003,4.62),(b-1.80,2.18,4.95),232,offset=.462)
 box('bedroom spandrel backing',a+.61,2.054,3.21,b-1.80,2.18,3.61,130)
 siding('bedroom horizontal lapboards',a+.61,b-1.8,2.016,3.21,3.61,.532,.134)
 box('raised exterior sill backing',-2.82,1.402,.24,.06,1.54,.86,130,True)
 siding('porch cedar lap',-2.82,.06,1.36,.24,.86,.75,.122)
 box('tilt sash front panel backing',a+.045,.034,.19,-3.01,.08,1.08,130,True)
 siding('northern carpenter splayed timber frontage',a+.045,-3.01,-.016,.19,1.08,.374,.147)
 return rm
def go():
 rm=existing_west();E2();W3()
 # Eight original corners in thin new side panels; explicit separate volumes and trim; no unlit two-sided curtains used as walls.
 src=os.environ.get('YOMICHI_R21_SCENE',D.parent/'branch/sources/r21-scene.json.gz');old=json.load(gzip.open(src,'rt'))
 rm|={g[3]for g in old['geo']if g[3].startswith(('E2 ','W3 '))}
 cut={r[-1] for r in old['cut'] if r[-1].startswith(('E2 ','W3 '))}|{'W2 Kikuya ramen | low cedar wainscot','W2 Kikuya ramen | heavy post separating bays','W1 Imai house | midwall plaster','W1 Imai house | recessed rear facade left','W1 Imai house | window wainscot','W1 Imai house | workshop lower infill'}
 q={'schema':'Aki occupied residential craft courts v1','source':'All original architectural meshes. Poly Haven CC0 material identities and physical dimensions: next-materials/manifest.json. No photo fronts. Exact R21 IDs surveyed by d-reverse ray hits.','geo':S.G,'cut':S.cut,'removeObjects':sorted(rm),'removeCuts':sorted(cut),'materials':{k:v for k,v in S.materials.items() if k in {g[5] for g in S.G}},'glassObjects':S.panes,'origins':S.axes,'beforeCamera':{'name':'d-reverse','position':[-.35,1.605,-12.24],'yaw':3.16,'pitch':.064,'verticalFov':66,'frame':'800x450','Aki2_sha256':'b27cb7a278ba508485be3d85018af7e26946551c302bbf6ba46e2ec8d26b39fa'},'slots':{'232':21,'233':22,'234':3,'235':6}}
 # Public shader does not understand is-a-string textures. Separate leaf tissue original articulated geometry, muted prephysical chlorophyll.
 for g in q['geo']:
  if 'legume trifoliate' in g[3]:g[2]=0x536140;g[5]=134
 validate(q)
 p=D/'occupied-court.json';p.write_text(json.dumps(q,separators=(',',':'),ensure_ascii=False));print(len(q['geo']),len(q['cut']),len(q['glassObjects']),len(q['removeObjects']),p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
def validate(q):
 import numpy as np
 src=json.load(open(D/'street.json'));prior=q['removeObjects'];other=json.load(gzip.open(D.parent/'branch/sources/r21-scene.json.gz','rt'))
 assert set(prior)<=set(g[3]for g in src['geo']+other['geo'])
 mins=[]
 for g in q['geo']:
  a=np.array(g[0]);n=g[1];p=np.cross(a[1]-a[0],a[2]-a[0]);u=np.linalg.norm(p)
  assert u>0 and np.isfinite(a).all() and np.isfinite(g[4]).all(),g[3]
  mins.append(np.dot(p/u,n))
 assert min(mins)>.985,min(mins)
 print('minimum quantised winding / stored normal',min(mins))
if __name__=='__main__':go()
