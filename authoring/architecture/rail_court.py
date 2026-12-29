"""Three distinct real-volume buildings replacing the three repeated R13 crossing facades.
Preserve railway, paving, living trees, right-of-way and original orientation of the 3 lots.
"""
from pathlib import Path
from math import cos,sin,pi,ceil
import gzip,json,hashlib,os
import build_street as S
from build_street import box,quad,face,cylinder,rail,casing,window,opening,roof,curtain,gutter,room,collide
R=Path(__file__).resolve().parent
def transform(v):x,d,h=v;return (S.O+x,h,S.Z-d)
def collision(n,l,v,bot,r,b,top):
 x,y,z=transform(((l+r)/2,(b+v)/2,0));S.cut.append([round(x,5),round(z,5),round(r-l,5),round(b-v,5),round(top,5),round(bot,5),S.B+' | '+n])
S.W=transform;S.collide=collision
def lot(n,x,z):
 S.lot(n,x,z,1)
def railguard(n,l,r,y,z):
 rail(n+' round top',(l,y,z),(r,y,z),.025,138)
 box(n+' welded lower rail',l,y-.014,z-.68,r,y+.014,z-.652,138)
 for i in range(ceil((r-l)/.128)):
  x=l+(r-l)*i/ceil((r-l)/.128);box(n+' square picket',x-.009,y-.013,z-.66,x+.009,y+.013,z-.012,135)
def hip(n,l,r,f,b,h,rise,mat=133):
 inset=min(.92,(r-l)*.25);c=(b+f)/2;H=h+rise
 p=[(l,f,h),(r,f,h),(r,b,h),(l,b,h)];A=(l+inset,c,H);B=(r-inset,c,H)
 quad(n+' street pitch',p[0],p[1],B,A,mat);quad(n+' rear pitch',p[2],p[3],A,B,mat)
 face(n+' east hip',[p[1],p[2],B],mat);face(n+' west hip',[p[3],p[0],A],mat)
 for i in range(4):
  a=p[i];bb=p[(i+1)%4];quad(n+' exposed eave soffit',a,bb,(bb[0],bb[1],h-.083),(a[0],a[1],h-.083),130)
 for a,bb in [(p[0],A),(p[3],A),(p[1],B),(p[2],B),(A,B)]:rail(n+' hip roll',a,bb,.049,mat)
def gablefront(n,l,r,f,b,h,peak,m):
 mid=l+(r-l)*.49;H=h+peak
 quad(n+' west slope',(l,f,h),(mid,f,H),(mid,b,H),(l,b,h),m)
 quad(n+' east slope',(mid,f,H),(r,f,h),(r,b,h),(mid,b,H),m)
 for x0,y0,x1,y1 in [(l,h,mid,H),(mid,H,r,h)]:
  quad(n+' deep bargeboard',(x0,f,y0-.152),(x1,f,y1-.152),(x1,f,y1),(x0,f,y0),130)
  quad(n+' unpainted underside',(x1,f,y1-.12),(x0,f,y0-.12),(x0,f+.68,y0-.12),(x1,f+.68,y1-.12),131)
 for v in [f+.42,b-.29]:
  face(n+' gable face',[(l+.23,v,h-.08),(r-.23,v,h-.08),(mid,v,H-.13)],130)
 rail(n+' ridge',(mid,f-.052,H+.035),(mid,b+.04,H+.035),.074,m)
def west():
 lot('Kosen west | Morita timber family house',-7.40,-31.47)
 a,b=-3.08,.97;back=6.42
 room('wooden dwelling',a,b,.39,back,.205,2.82,130,131)
 box('sill and threshold',a+.14,.38,.205,-1.22,.52,.664,131,True)
 window('full height living room sash',a+.16,-1.20,.43,.667,2.31,3,135,True)
 curtain('interior paper screen',a+.20,-1.24,.73,.68,2.28,157,3)
 box('front timber divider',-1.18,.37,.205,-.89,.54,2.80,130,True)
 opening('deep entrance niche',-.89,.44,.62,.205,2.35,131)
 box('closed entry inside niche',-.85,.92,.20,.43,1.06,2.29,131,True)
 for k in range(9):box('entry spaced battens',-.81+k*.132,.901,.39,-.79+k*.132,.917,2.19,130)
 box('side panel',.45,.40,.205,b-.13,.59,2.80,130,True)
 box('street header',a,.36,2.33,b,.58,2.80,131)
 # A genuine two-storey gable end faces the camera. Its timbers recede into a one-storey wing, rather than a clone with a new sign.
 room('upper tansu room',a+.12,b-.08,.69,back-.11,2.97,5.20,132,131)
 box('upper cladding under real windows',a+.25,.68,2.96,b-.21,.91,3.50,130)
 box('gable tie and upper wall',a+.23,.66,4.66,b-.18,.91,5.20,130)
 for lo,hi in [(a+.22,-2.72),(-1.48,-1.12),(.45,b-.18)]:box('plaster bay',lo,.69,3.49,hi,.91,4.68,132)
 for lo,hi in [(-2.72,-1.49),(-1.12,.45)]:
  window('upstairs square sliding sash',lo,hi,.77,3.50,4.66,2,131);curtain('folded muslin',lo+.05,hi-.05,.99,3.52,4.62,158)
 gablefront('asymmetric ridge facing railway',a-.27,b+.22,.05,back+.27,5.21,1.08,133)
 roof('rain hood under gable',a-.10,b+.14,-.29,1.39,2.59,.24,149,.77)
 # Side-loading covered workshop/carport wing. Open columns cast shadows through the space.
 fk,bk=-.04,4.32;L,Rr=1.05,3.12
 box('annex concrete paving',L-.12,fk-.07,.056,Rr+.04,bk,.147,139)
 for u in [L,Rr-.12]:
  for v in [fk+.12,2.23,bk-.13]:
   box('annex timber sill shoe',u-.035,v-.04,.115,u+.145,v+.149,.31,139)
   box('annex weathered post',u,v,.29,u+.106,v+.112,2.73,131,True)
 box('small joinery rear',L,bk-.15,.14,Rr,bk,2.66,130,True)
 box('annex side wall',Rr-.11,fk+.06,.145,Rr,bk-.15,2.64,130,True)
 for h in [.43,1.05,1.66]:box('rear shallow storeroom shelf',L+.13,bk-.56,h,Rr-.16,bk-.16,h+.04,131)
 for x in [1.38,1.59,1.73,2.37]:
  box('remaining timber stock stored upright',x,bk-.65,.15,x+.09,bk-.59,1.80+.11*cos(x*9),154)
 roof('annex roof well below eaves',L-.13,Rr+.14,fk-.34,bk+.16,2.67,.14,156,.71)
 gutter('lived-in gutter',L,Rr-.06,-.36,2.66,2.76)
def east():
 lot('Kosen east | sheet-metal repair works',7.14,-32.25)
 # A deliberately low, stepped L-shaped workshop. Left yard is open, steel portal on right;
 # skylight faces sky and is real mesh. No false door painted on the shell.
 l=-2.58;c=-.61;r=2.69;f=-.03;b=5.26
 room('main fabrication hall',c,r,f,b,.149,2.98,140,139)
 room('subordinate L leg',l,c+.09,2.03,b,.155,2.37,130,139)
 box('yard pad',l-.035,.27,.055,c+.025,2.56,.127,139)
 box('short left gate pier',l,.27,.127,l+.22,.51,.65,139,True)
 box('thick top lintel of portal',c,f-.024,2.57,r,.19,2.98,149)
 for x in [c+.035,r-.14]:
  box('riveted channel column',x,f,.15,x+.106,.16,2.66,138,True)
  for z in [.37,1.21,2.48]:box('column bolted base flange',x-.024,f-.015,z-.009,x+.13,.18,z+.009,137)
 # Retracted tracked shutter leaves a large navigable door. Interlocking last courses overhang real interior.
 for j in range(7):box('rolled lath shading opening',c+.13,.06,2.27+j*.052,r-.13,.095,2.302+j*.052,138)
 for j in range(4):box('folded open accordion shutter',r-.26+j*.04,.02,.17,r-.233+j*.04,.185,2.29,138)
 box('stepped rear L wall',l+.12,2.05,.15,-2.19,2.22,2.39,130,True)
 window('small office sash on return',-2.19,-.91,2.11,.87,1.91,2,135)
 box('below office sash',-2.19,2.05,.15,-.91,2.21,.87,149,True)
 box('over office sash',-2.19,2.05,1.91,-.91,2.21,2.38,149)
 box('L inside return',-.91,2.05,.149,-.54,2.21,2.39,149,True)
 roof('low office zinc roof',l-.18,c+.10,1.69,b+.14,2.43,.21,156,.74)
 # Steel north-light section as intersecting structural volumes, not another gabled house.
 quad('main lean roof sunset slope',(c-.19,f-.35,3.08),(r+.17,f-.35,3.08),(r+.17,2.67,3.67),(c-.19,2.67,3.67),156)
 quad('main lower roof',(c-.19,2.69,3.12),(r+.17,2.69,3.12),(r+.17,b+.16,2.99),(c-.19,b+.16,2.99),149)
 box('roof nose',c-.19,f-.36,2.99,r+.17,f-.30,3.09,149)
 for x in [c-.12,r+.09]:
  face('shed triangular end infill',[(x,f-.25,3.02),(x,2.66,3.03),(x,2.66,3.65)],156)
 for i in range(5):
  x=c-.10+i*(r-c+.12)/5
  pts=[(x,2.667,3.13),(x+(r-c+.12)/5-.035,2.667,3.13),(x+(r-c+.12)/5-.035,2.667,3.61),(x,2.667,3.61)]
  face('sawtooth clerestory pane '+str(i),pts,136);S.panes.append(S.B+' | sawtooth clerestory pane '+str(i))
  box('clerestory steel mullion',x-.017,2.64,3.10,x+.018,2.71,3.67,138)
 for i in range(13):
  x=c-.14+i*(r-c+.23)/13
  rail('folded rib of main roof',(x,f-.33,3.10),(x,2.66,3.68),.012,138)
 gutter('long industrial apron drain',c-.12,r+.12,f-.35,3.02,r-.18)
 # A grounded service bench and storage cubbies, substantial enough to be understood across the tracks.
 S.counter('workbench mitred hardwood',c+.25,r-.33,3.39,4.16,.99,154)
 box('bench apron',c+.18,3.48,.83,r-.34,3.66,.97,130)
 for i in range(7):
  X=c+.57+i*.36
  box('rear timber rack divides',X,4.53,.14,X+.035,5.01,2.06,131)
 for j in [.52,1.12,1.74]:box('rear rack shelf',c+.28,4.55,j,r-.13,4.99,j+.046,131)
 for i in range(6):
  x=c+.47+i*.38;h=.568 if i%2==0 else 1.168
  cylinder('stored plain enamel tins',(x,4.72,h),(x,4.72,h+.22),.102,143 if i%3 else 146,12)
 S.actions.append({'action':'read','pos':list(transform((-.05,.95,1.15))),'front':[0,0,1],'range':1.40,'label':'Заглянуть в мастерскую','text':'Под открытой рольставней остывает столярный верстак. На полке сохнут жестяные банки с краской.'})
def end_house():
 lot('Kosen rear | veranda apartments',-1.79,-42.55)
 a,b=-3.00,2.99;back=5.99
 # A two-storey apartment house is shifted back from the terminal street: a cantilevered common
 # landing and steel staircase make an open forecourt under a shadowed horizontal datum.
 room('shared residential ground floor',a+.16,b-.12,1.04,back,.2,2.71,162,139)
 for l,r in [(a+.28,-2.11),(-1.24,-.33),(.72,1.05),(2.09,b-.22)]:
  box('varied ground-floor panels',l,1.04,.20,r,1.21,2.63,162,True)
 for l,r in [(-2.11,-1.24),(1.05,2.09)]:
  opening('private apartment entrance',l,r,1.18,.20,2.22,135)
  box('quiet closed apartment door',l+.05,1.235,.203,r-.05,1.31,2.19,134,True)
  box('narrow metal letter slot',(l+r)/2-.12,1.22,.99,(l+r)/2+.12,1.237,1.013,137)
  box('entry small frosted pane',l+.17,1.21,1.53,r-.15,1.229,1.97,155)
 window('ground-floor common hall',-.33,.72,1.12,.73,2.19,2,135)
 box('under hall sash',-.33,1.06,.2,.72,1.26,.73,139,True)
 box('above doors',a+.25,1.04,2.22,b-.19,1.26,2.69,162)
 # Extending the 1st floor cap by more than 1m makes a real shaded common verandah.
 box('projecting continuous balcony slab',a+.035,-.42,2.70,b+.02,1.48,2.86,139)
 for x in [a+.17,-.23,b-.13]:
  box('front porch load-bearing steel post',x,-.29,.21,x+.102,-.18,2.72,138,True)
  box('post square stone base',x-.06,-.34,.07,x+.161,-.12,.26,139,True)
 room('upstairs dwelling',a+.42,b-.24,.68,back-.08,2.91,5.05,132,131)
 box('upper wall inset toe',a+.47,.69,2.9,b-.33,.86,3.24,140)
 box('upper eaves head',a+.43,.67,4.69,b-.32,.88,5.03,132)
 for lo,hi in [(a+.47,-2.2),(-.79,-.45),(.74,1.15),(2.24,b-.31)]:
  box('upper plaster strips',lo,.69,3.22,hi,.87,4.70,162)
 for lo,hi in [(-2.20,-.79),(-.45,.74),(1.15,2.24)]:
  window('long verandah sliding light',lo,hi,.77,3.22,4.70,2,135)
  curtain('occupied apartment curtain',lo+.045,hi-.048,1.02,3.25,4.66,158 if lo<0 else 157)
 railguard('balcony translucent steel balusters',-2.37,b-.08,-.31,3.76)
 for x in [-2.36,-.31,1.13,b-.13]:box('balcony structural stanchion',x-.025,-.34,2.86,x+.025,-.29,3.76,135)
 hip('asymmetric dark hip roof',a-.02,b+.22,.15,back+.26,5.19,1.14,133)
 gutter('upper hip eaves',a+.12,b+.1,.14,5.09,b-.38)
 # Tangential fire/stair flight gives the three-building elevation a real diagonal without closing the right-of-way.
 start,end=a+.02,.71;d0,d1=-1.28,-.49;N=16;bot=.126;top=2.855;run=end-start
 for i in range(N):
  x=start+run*i/N;xn=start+run*(i+1)/N;h=bot+(top-bot)*(i+1)/N
  box('outside stair treads',x,d0,h-.047,xn+.012,d1,h,139)
 for d in [d0+.024,d1-.043]:
  quad('steel flight stringer',(start,d,bot-.072),(end,d,top-.072),(end,d,top+.046),(start,d,bot+.046),135)
 for i in [0,4,9,15]:
  x=start+run*(i+.35)/N;h=bot+(top-bot)*(i+1)/N
  box('stair handrail post',x,d0,h,x+.034,d0+.043,h+.84,138)
 rail('continuous sloping handrail',(start-.02,d0+.013,bot+.97),(end+.07,d0+.013,top+.90),.025,138)
 for z in [.19,.58]:rail('safety rail',(start,d0+.025,bot+z),(end,d0+.025,top+z),.012,138)
 box('upper stair landing',end-.025,d0-.02,top-.096,end+.87,.06,top,139)
 railguard('landing front rail',end-.03,end+.84,d0+.02,top+.90)
 # Physical side closure to non-enterable private upstairs; lower forecourt can be walked to.
 collision('private stepped flight',start,d0,.10,end,d1,2.85)
 collision('private landing pier',end-.05,d0,.10,end+.08,d1,2.85)
def go():
 west();east();end_house()
 override=os.environ.get('YOMICHI_R21_SCENE')
 srcfile=Path(override) if override else next(p for p in [R.parent/'r21-scene.json.gz',R.parent/'sources/r21-scene.json.gz',R.parent.parent/'sources/r21-scene.json.gz',R.parents[1]/'sources/r21-scene.json.gz'] if p.is_file())
 src=json.load(gzip.open(srcfile,'rt')if srcfile.suffix=='.gz'else open(srcfile))
 old=sorted({q[3]for q in src['geo']if any(q[3].startswith(f'R13 Deep crossing building {side} ')for side in ['east','west','distal'])or any(q[3].startswith('R16 '+j+' fitted roof ')for j in ['east','west','end'])})
 doc={'geo':S.G,'cut':S.cut,'acts':S.actions,'removeObjects':old,'glassObjects':S.panes,'materials':{k:v for k,v in S.materials.items() if k in {q[5]for q in S.G}},'sourceRegions':['R13 east / west / distal; original south court and both original planted apron beds deliberately retained'],'provenance':'Rail-side environment researched against Cassiopeia sweet, Koshigoe, 2006-05-02 (https://commons.wikimedia.org/wiki/File:Koshigoe-Sta.jpg), and Yanaka 2006/2007 photos. No photos or borrowed models embedded. April–August 2004 fictional street.'}
 p=R/'rail-court.json';p.write_text(json.dumps(doc,ensure_ascii=False,separators=(',',':')));print('lost old',len(old),'new facets',len(S.G),'solids',len(S.cut),'glass',len(S.panes),'sha',hashlib.sha256(p.read_bytes()).hexdigest())
if __name__=='__main__':go()
