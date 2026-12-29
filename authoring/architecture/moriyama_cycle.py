"""Aki5 first west-loop visit: affordable steel neighbourhood bike repair shop, fictional Japan, 2004.
Original metre mesh and service bicycle; documents 1998 small-shop typology, does not copy any exterior.
Own interior, tilted rim and repair stand, inked shop signs, low worn step, proper floor-pump. New street lies east.
"""
from pathlib import Path
import json,math,hashlib
import build_street as S
from build_street import window,opening,box,quad,face,rail,cylinder,collide,curtain,gutter,roof
from occupied_court import timber,siding,validate
from math import sin,cos,pi
D=Path(__file__).resolve().parent
def tyre(n,x,v,h,r,section,m):
 # Original round tubular profile around a rim in the vertical (u,h) plane.
 for i in range(28):
  for j in range(7):
   def p(k,l):
    aa=k*2*pi/28;bb=l*2*pi/7;return (x+(r+section*cos(bb))*cos(aa),v+section*sin(bb),h+(r+section*cos(bb))*sin(aa))
   quad(n,p(i,j),p(i+1,j),p(i+1,j+1),p(i,j+1),m)
def spoke_wheel(n,x,v,h,full=True,r=.31):
 tyre(n+' dry vulcanized rubber tyre',x,v,h,r,.020,142)
 tyre(n+' extruded rim',x,v,h,r-.022,.008,137)
 cylinder(n+' chromed hub',(x,v-.048,h),(x,v+.048,h),.027,137,10)
 for k in range(20):
  a=k*2*pi/20;b=a+.17*(1 if k%2 else -1)
  rail(n+' radial steel spoke',(x+.023*cos(b),v+(.036 if k%2 else -.036),h+.023*sin(b)),(x+(r-.027)*cos(a),v,h+(r-.027)*sin(a)),.002,137)
def frame(n,o,v,base,m):
 # Wheels 660 mm overall, wheelbase 1060 mm. A proper curved step-through frame, forks and kickstand.
 ax=o-.508;bx=o+.557;h=base+.332
 for x,t in [(ax,' rear'),(bx,' front')]:spoke_wheel(n+t,x,v,h)
 P=(o+.018,v,base+.29);E=(o-.162,v,base+.773);H=(o+.341,v,base+.838);L=(o+.361,v,base+.681)
 rail(n+' seat tube',P,E,.024,m);rail(n+' headtube',H,L,.027,m)
 for shift in [-.049,.049]:
  rail(n+' chainstay',(ax,v+shift,h),(P[0],v+shift*.3,P[2]),.012,m)
  rail(n+' seatstay',(ax,v+shift,h),E,.010,m)
  rail(n+' front fork',(bx,v+shift,h),(o+.403,v+shift*.6,base+.600),.011,m)
  rail(n+' upper front fork',(o+.403,v+shift*.6,base+.600),L,.015,m)
 for arr in [[E,(o-.090,v,base+.571),(o+.025,v,base+.426),(o+.155,v,base+.443),H],[P,(o+.15,v,base+.351),(o+.263,v,base+.498),L]]:
  for a,b in zip(arr,arr[1:]):rail(n+' brazed low step',a,b,.020,m)
 cylinder(n+' drive chainwheel',(P[0],v-.071,P[2]),(P[0],v-.078,P[2]),.079,137,22)
 for j in [-1,1]:
  rail(n+' real crank',(P[0],v+.086*j,P[2]),(P[0]+.109*j,v+.086*j,P[2]+.085*j),.010,137)
  box(n+' pedal',P[0]+.109*j-.040,v+.123*j-.045,P[2]+.085*j-.014,P[0]+.109*j+.04,v+.123*j+.035,P[2]+.085*j+.014,142)
 rail(n+' chain top',(ax,v-.076,h+.029),(P[0],v-.076,P[2]+.078),.004,142)
 rail(n+' chain bottom',(ax,v-.076,h-.029),(P[0],v-.076,P[2]-.078),.004,142)
 rail(n+' seat post',E,(o-.189,v,base+.88),.014,137)
 # True padded saddle, 9 cross-sections; 3D top, flared back, narrow nose.
 for j,(x,ww,th) in enumerate([(-.296,.058,.04),(-.265,.088,.043),(-.22,.084,.052),(-.17,.042,.052),(-.09,.022,.046),(-.068,.015,.036)]):
  if j:
   for side in [-1,1]:
    quad(n+' covered touring saddle',(o+px,v,base+.888+pt),(o+x,v,base+.888+th),(o+x,v+ww*side,base+.898),(o+px,v+pww*side,base+.898),142)
  px,pww,pt=x,ww,th
 rail(n+' handlebar stem',H,(o+.33,v,base+.991),.014,137)
 for j in [-1,1]:
  rail(n+' swept-back bar',(o+.33,v,base+.991),(o+.253,v+j*.20,base+1.02),.01,137)
  rail(n+' grip',(o+.253,v+j*.20,base+1.02),(o+.165,v+j*.253,base+1.04),.016,142)
 # Common steel rear rack, no imported marks; centre stand keeps both wheels at floor.
 for j in [-1,1]:
  rail(n+' rack support',(ax,v+.048*j,h),(ax-.081,v+.06*j,base+.69),.007,137)
  rail(n+' rack side rails',(ax-.12,v+.061*j,base+.695),(o-.20,v+.061*j,base+.695),.006,137)
 for i in range(5):
  x=ax-.112+.100*i;rail(n+' rack crossbars',(x,v-.060,base+.695),(x,v+.060,base+.695),.004,137)
 rail(n+' down kickstand',(ax+.08,v+.052,h-.02),(ax+.001,v+.19,base+.013),.009,137)
def printsign(n,l,r,v,bot,top,txt):
 # Original painted lettering as triangulated glyphs: works at all camera distances, no photo/sign atlas dependency.
 from PIL import Image,ImageDraw,ImageFont
 import numpy as np,contourpy
 h=85;w=80*len(txt)+12
 font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',65)
 im=Image.new('L',(w,h),0);di=ImageDraw.Draw(im);di.text((w/2,h/2),txt,font=font,fill=255,anchor='mm',stroke_width=1)
 # Exact even/odd scanline trapezoidation between successive isoline levels: strokes and counters remain true holes.
 # Output uses 4-corner standard ABI and never embeds the font or a raster sign in the world.
 m=np.array(im);paths=contourpy.contour_generator(z=m).lines(127.5)
 def simplify(P,eps=.43):
  def cut(a,b):
   d=P[b]-P[a];sq=float(d@d);sub=P[a+1:b]
   if not len(sub):return [a,b]
   ds=np.linalg.norm(sub-P[a]-np.clip((sub-P[a])@d/max(1e-8,sq),0,1)[:,None]*d,axis=1);i=int(ds.argmax())
   if ds[i]<eps:return [a,b]
   k=a+1+i;return cut(a,k)[:-1]+cut(k,b)
  return P[cut(0,len(P)-1)]
 paths=[simplify(a) for a in paths if len(a)>3];segments=[(q[0],q[1],s0[0],s0[1])for row in paths for q,s0 in zip(row,row[1:]) if abs(q[1]-s0[1])>.00001]
 ys=sorted(set(round(float(v),4)for row in paths for v in row[:,1]))
 strips=[];latest={}
 for y0,y1 in zip(ys,ys[1:]):
  ym=(y0+y1)*.5;edge=[(p0+(ym-q0)*(p1-p0)/(q1-q0),n,p0+(y0-q0)*(p1-p0)/(q1-q0),p0+(y1-q0)*(p1-p0)/(q1-q0))for n,(p0,q0,p1,q1) in enumerate(segments) if min(q0,q1)<ym<max(q0,q1)]
  edge.sort()
  for i in range(0,len(edge)-1,2):
   a,b=edge[i],edge[i+1];key=(a[1],b[1]);index=latest.get(key)
   if index is not None and abs(strips[index][-1]-y0)<.00001:
    strips[index][3:]=[a[3],b[3],y1]
   else:
    latest[key]=len(strips);strips.append([a[2],b[2],y0,a[3],b[3],y1])
 for x0,x1,y0,x2,x3,y1 in strips:
  P=lambda x,y:(l+(r-l)*float(x)/w,v,top-(top-bot)*float(y)/h)
  xy=[P(x0,y0),P(x1,y0),P(x3,y1),P(x2,y1)]
  if abs(x1-x0)<.00005:face(n,[xy[3],xy[2],xy[0]],147)
  elif abs(x3-x2)<.00005:face(n,xy[:3][::-1],147)
  else:face(n,xy[::-1],147)
def build():
 S.lot('North trade lane | Moriyama cycle repairs',-15.27,-59.67,-1)
 l,r=-2.79,2.80;bk=4.87;f=.25
 # open entry faces +X; rear section raised 0.16m; sawcut floor, no black paint for fabricated shadow.
 box('existing paved approach',-1.66,-1.76,.036,1.69,.29,.072,139)
 box('level public workshop floor',l+.035,.235,.062,r-.04,bk,.147,139)
 box('service bed raised against damp',l+.055,3.31,.065,r-.07,bk-.02,.254,139)
 box('backward high ceiling',l+.056,.252,3.01,r-.050,bk,3.11,140)
 box('rear enclosure lime',l+.022,bk-.14,.147,r-.021,bk,3.13,233,True)
 # Distinct side silhouette: gabled rear workshop and low galv. roof projecting forward, not a second copy of another house.
 box('party wall to south court',l+.016,.25,.147,l+.144,bk,3.13,233,True)
 # North side has a genuine courtyard window from street to workbench; no full wall behind it.
 for a,b in [(.25,1.04),(2.93,bk)]:
  box('side courtyard jamb',r-.156,a,.147,r-.020,b,3.13,233,True)
 box('side courtyard sill',r-.156,1.03,.147,r-.02,2.94,1.01,233,True)
 box('wall over high return casement',r-.156,1.03,2.30,r-.02,2.94,3.13,233)
 for j in range(3):
  a=1.04+j*.629;b=a+.596
  quad('side daylight casement pane %d'%j,(r-.082,a,1.04),(r-.082,b,1.04),(r-.082,b,2.267),(r-.082,a,2.267),136)
  S.panes.append(S.B+' | side daylight casement pane '+str(j))
  box('sliding return casement stile',r-.105,a-.010,1.01,r-.065,a+.021,2.301,135)
 # Framing bay vs open business bay (along sidewalk); protected customer's area on left.
 for u in [l+.05,-.99,r-.20]:
  box('stone bearing plinth',u-.017,.196,.073,u+.156,.38,.305,139,True)
  timber('shopfront visible load post',(u,.209,.298),(u+.136,.365,2.96),232,True,u*.103)
 timber('torque resisting facade header',(l+.034,.207,2.70),(r-.03,.406,3.07),232,offset=.62)
 box('low window island',l+.185,.261,.147,-1.03,.437,.665,139,True)
 siding('windowsill cladding',l+.19,-1.045,.253,.192,.664,.104,.119)
 window('two parts delivery sash',l+.201,-1.004,.30,.67,2.47,2,135)
 collide('fixed street display glazing',l+.20,.319,.67,-1.01,.351,2.48)
 box('head above show window',l+.18,.26,2.48,-1.00,.44,2.73,233)
 # Side-folding doors parked fully clear of the main opening. Walkable clear width 2.4m from approach.
 for j in range(3):
  u=r-.81+j*.165
  timber('sliding folded timber frame',(u,.34,.17),(u+.051,.86,2.506),234,offset=j*.16)
  quad('folded glass panel '+str(j),(u+.052,.395,.313),(u+.052,.798,.313),(u+.052,.798,2.30),(u+.052,.395,2.30),136)
  S.panes.append(S.B+' | folded glass panel '+str(j))
 box('door carrier upper rail',-.98,.245,2.517,r-.131,.384,2.60,135)
 for j in range(4):box('short opaque roll around shaft',-1.00,.228,2.54+j*.048,r-.17,.291,2.566+j*.048,138)
 # Actual ink-painted shop sign with original lettering (no copy of period photographic lettering).
 box('dark enamel fascia',l-.063,.055,2.92,r+.052,.215,3.45,146)
 printsign('painted family name and repair trade',l+.19,r-.15,.051,2.94,3.425,'森山自転車店')
 # Low canopy folds on return with real underside and diagonal mild-steel supports.
 quad('front continuous weather hood',(l-.12,-.523,2.699),(r+.12,-.523,2.699),(r+.12,.244,2.850),(l-.12,.244,2.850),156)
 quad('front weather hood underside',(l-.12,.244,2.808),(r+.12,.244,2.808),(r+.12,-.523,2.66),(l-.12,-.523,2.66),140)
 timber('front weather hood edge',(l-.12,-.538,2.647),(r+.12,-.487,2.708),232)
 for x in [l+.12,-.99,r-.20]:
  rail('welded canopy bracket',(x,.228,2.14),(x,-.483,2.655),.012,138)
 roof('rear workshop sheds',l-.13,r+.13,.30,bk+.19,3.22,.35,149,.70)
 # Clerestory over real roof. Visible diffuse daylight from side plus ordinary doorway, no emissive fake box.
 roof('small ridge ventilator',-.10,2.10,2.12,3.86,4.14,.26,156,.54)
 for x in [-.07,2.01]:box('monitor ends',x,2.26,3.77,x+.057,3.68,4.15,138)
 for v in [2.31,3.64]:
  for k in range(5):box('ridge ventilation blade',-.022,v,3.83+.055*k,2.04,v+.05,3.85+.055*k,138)
 # Working bench: frame with free underside, locked steel drawers on one end, cast vise with open jaws.
 for x in [l+.24,-.49]:
  for v in [2.70,3.34]:timber('workbench leg',(x,v,.149),(x+.095,v+.097,1.011),232)
 timber('workbench front stretcher',(l+.243,2.696,.523),(-.388,2.789,.627),232)
 timber('scarred bench top',(l+.145,2.611,.988),(-.326,3.511,1.073),234,offset=.337)
 box('metal drawer tower',l+.36,2.83,.20,l+.99,3.34,.93,138,True)
 for k in range(4):
  box('parts drawer face',l+.371,2.807,.246+.163*k,l+.98,2.839,.39+.163*k,146)
  rail('bent drawer handle',(l+.57,2.792,.319+.163*k),(l+.78,2.792,.319+.163*k),.009,137)
 box('bench vise body',-.87,2.697,1.076,-.68,2.861,1.207,135)
 for v in [2.64,2.73]:box('spaced metal vise jaws',-.89,v,1.194,-.66,v+.025,1.258,137)
 rail('vise sliding handle',(-.771,2.598,1.02),(-.771,2.598,1.194),.007,137)
 # A single repaired 26-inch city bicycle by old tread pump; another wheel is visibly clamped onto a truing stand at rear.
 frame('steel 26 in neighbourhood bicycle',.08,1.57,.149,146)
 collide('city bicycle occupies actual swept volume',-.79,1.29,.148,.99,1.82,1.21)
 spoke_wheel('upright detached wheel in truing jig',-1.55,3.115,1.519,True,.277)
 for v in [3.01,3.23]:
  rail('jig side leg',(-1.59,v,1.069),(-1.55,v,1.52),.012,137)
 box('truing stand base',-1.69,2.98,1.072,-1.40,3.26,1.099,135)
 # Rear hanging spare hoops, wall peg board, counter shelving show credible uncluttered use from doorway.
 for i in [0,1,2]:
  X=.51+i*.69
  tyre('stock bare replacement rims',X,bk-.22,1.82+.07*(i%2),.306,.010,137)
  rail('wall brackets for rim',(X,bk-.135,2.095),(X,bk-.31,2.095),.013,135)
 for v in [1.18,2.23,3.49]:
  box('side stock rack stud',r-.33,v,.15,r-.28,v+.049,2.22,135)
 for h in [.49,1.08,1.89]:
  timber('side plywood stock shelf',(r-.615,1.099,h),(r-.19,3.582,h+.039),234,offset=h*.203)
 box('pump pedal foot bar',1.127,.712,.147,1.434,.816,.177,142)
 cylinder('floor pump cylinder',(1.275,.764,.177),(1.275,.764,.685),.036,135,14)
 cylinder('pump moving polished shaft',(1.275,.764,.685),(1.275,.764,.906),.012,137,10)
 rail('pump moving handle',(1.153,.764,.919),(1.397,.764,.919),.018,142)
 pts=[(1.30,.764,.23),(1.41,.763,.16),(1.461,.93,.16),(1.371,1.075,.159),(1.139,1.027,.162),(1.04,1.217,.167),(.83,1.34,.255),(.711,1.527,.345)]
 for x,y in zip(pts,pts[1:]):rail('intact flexible pump hose',x,y,.006,142)
 gutter('repair shop eaves',l-.09,r+.13,-.53,2.656,r-.13)
 act={'placeId':'cycle-repair','action':'pump-tyre','label':'Подкачать велосипед','text':'Старый ножной насос стоит у рабочего велосипеда. Колпачок ниппеля оставлен на краю верстака.','pos':list(S.W((1.275,.764,.76))),'front':[1,0,0],'range':1.37}
 return [act]
def go():
 a=build()
 import numpy as np
 signed=[]
 for g in S.G:
  P=np.asarray(g[0]);cross=np.cross(P[1]-P[0],P[2]-P[0]);length=float(np.linalg.norm(cross))
  if length<1e-9:continue
  if 'painted family name' in g[3]:
   for ids in [[0,1,2],[0,2,3]]:
    p=P[ids];c=np.cross(p[1]-p[0],p[2]-p[0])
    if abs(c[0])<1e-8:continue
    if c[0]<0:ids=[ids[0],ids[2],ids[1]]
    inds=ids+[ids[-1]];signed.append([[g[0][k]for k in inds],[1.,0.,0.],g[2],g[3],[g[4][k]for k in inds],g[5]])
  else:
   assert abs(float(np.dot(cross/length,g[1]))-1)<.001
   signed.append(g)
 S.G[:]=signed
 d={'geo':S.G,'cut':S.cut,'actions':a,'materials':{k:v for k,v in S.materials.items() if k in {g[5]for g in S.G}},'glassObjects':S.panes,'extraWalk':[[-14.65,-59.67,2.7],[-16.84,-59.76,2.42],[-18.87,-59.67,1.21]],'interactionGeometry':{'pumpCentre':list(S.W((1.275,.764,.76))),'pistonPartKeys':[S.B+' | pump moving polished shaft',S.B+' | pump moving handle'],'axisY':[0,1,0],'maxStrokeM':.19},'provenance':'Original fictional August 2004 bicycle shop. Historical context for a first-hand Japanese neighbourhood shop with air-pump, two bicycles, living space, small stock: https://www.1101.com/bucho/1998-08-15.html. No photographs, no traced buildings or trademarks; lettering hand-composed using Noto Sans CJK (SIL OFL), only outline mesh used. Rough wood / plaster: Poly Haven CC0.'}
 p=D/'moriyama-cycle.json';p.write_text(json.dumps(d,separators=(',',':'),ensure_ascii=False));print(len(S.G),len(S.cut),len(S.panes),p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest(),a[0]['pos'])
if __name__=='__main__':go()
