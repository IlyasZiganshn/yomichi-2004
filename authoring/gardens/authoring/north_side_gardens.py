"""Aki4b close-range inhabited kitchen garden / planted east-lane verge. Metric Y-up."""
from pathlib import Path
import numpy as np,math as m,json,random,hashlib,collections
from PIL import Image,ImageStat
import build_gardens as bg
import rail_gardens as rg
from fused_wood import shell
P=Path(__file__).resolve().parent.parent
src=P.parent/'branch4/sources/northlane.json'
if not src.exists():src=P/'geometry-source/northlane.json'
d=json.load(open(src));p=np.array(d['walkLoop']);A=p[:-1];DV=p[1:]-A;DD=(DV*DV).sum(1)
V=bg.V;UP=bg.UP;F=bg.face;G=bg.G;tube=bg.tube;unit=bg.unit;curve=bg.curve;move=bg.move;blade=rg.blade
rootrows=[];borderrows=[];stats=collections.Counter();rng=random.Random(971505)
rnd=lambda l,h:rng.uniform(l,h)
# All ground contacts are measured against actual triangles, not the rendered photo.
vs=[];ns=[]
for q in d['geo']:
 if abs(q[1][1])<.42:continue
 w=np.array(q[0])
 for tri in (w[:3],w[[0,2,3]]):
  u=tri[1]-tri[0];v=tri[2]-tri[0];dd=u[0]*v[2]-u[2]*v[0]
  if abs(dd)>1e-8:vs.append(tri);ns.append(q[3])
TR=np.array(vs);NAMES=np.array(ns);B=TR[:,0];U=TR[:,1]-B;W=TR[:,2]-B;DEN=U[:,0]*W[:,2]-U[:,2]*W[:,0];LO=TR[:,:,[0,2]].min(1);HI=TR[:,:,[0,2]].max(1)
def ground(x,z):
 q=np.array([x,z]);ix=np.where(np.all(q>=LO-1e-6,axis=1)&np.all(q<=HI+1e-6,axis=1))[0]
 dx=x-B[ix,0];dz=z-B[ix,2];t=(dx*W[ix,2]-dz*W[ix,0])/DEN[ix];s=(U[ix,0]*dz-U[ix,2]*dx)/DEN[ix];ok=(t>=-.00001)&(s>=-.00001)&(t+s<=1.00001)
 ix=ix[ok];y=B[ix,1]+t[ok]*U[ix,1]+s[ok]*W[ix,1]
 if len(ix):j=np.argmax(y);return float(y[j]),str(NAMES[ix[j]])
 raise ValueError(('missing ground',x,z))
def nearest(q):
 q=np.asarray(q);t=np.clip(((q-A)*DV).sum(1)/DD,0,1);p=A+t[:,None]*DV;dd=np.linalg.norm(q-p,axis=1);i=int(np.argmin(dd));return float(dd[i]),p[i]
def fit(p):
 p=p.copy();dd,q=nearest(p[[0,2]])
 if p[1]<2.96 and dd<2.76 and dd>.03:p[[0,2]]=q+(p[[0,2]]-q)*2.76/dd
 return p
def record(name,x,z,typ,radius=.08,below=.02,offset=0,expected=('Far land',)):
 y,n=ground(x,z)
 if not n.startswith(expected):raise ValueError((name,x,z,y,n))
 dd,_=nearest([x,z])
 if dd-radius<2.50:raise ValueError(('plant too close to road',name,dd,radius))
 rootrows.append(dict(name=name,x=x,z=z,ground=y,source=n,type=typ,radius=radius,roadDistance=dd))
 return V(x,y-below+offset,z)
def maple_tree(idx,x,z,H,r,first,arms,dense=True):
 global rng
 name='North east-lane mature autumn-green maple' if dense else 'Komatsu family garden Japanese keyaki'
 root=record(name,x,z,'tree',r*1.25,.037)
 bg.rng=random.Random(92110+idx*3214);rng=random.Random(1971+idx*439)
 bark=name+' | bark';leaf=name+' | foliate shoots';start=len(G);lean=V(rnd(.10,.23),0,rnd(-.19,.16));branchrole=187 if dense else 182
 trunk=[root,root+UP*.23+lean*.05,root+UP*.82+lean*.31,root+UP*first+lean,root+UP*(first+.64)+lean*1.40,root+UP*(first+1.12)+lean*1.7]
 tube(trunk,[r*1.29,r*.98,r*.88,r*.69,r*.42,r*.095],10,bark)
 for j in range(5):
  ang=j*1.26+rnd(-.17,.17);di=V(m.cos(ang),0,m.sin(ang));e=root+di*r*rnd(1.8,2.23);e[1]=ground(e[0],e[2])[0]-.025;tube(curve(root+UP*.19+di*r*.24,e,UP*.024,3),[r*.35,r*.19,.008],5,bark)
 for j,(ang,L,hh) in enumerate(arms):
  a=m.radians(ang);di=V(m.cos(a),0,m.sin(a));sd=V(-di[2],0,di[0]);o=move(trunk,.46+.07*j);t=root+di*L+UP*(H*hh);s=curve(o,t,sd*rnd(-.47,.47)+di*(.44 if dense else -.10)+UP*rnd(-.25,.16),6)
  rad=r*(.46-.021*j);tube([fit(v)for v in s],[rad,rad*.79,rad*.61,rad*.42,rad*.25,.009],8,bark)
  for j2 in range(5 if dense else 4):
   w=(.21,.41,.61,.80,.96)[j2]+rnd(-.037,.032);p=move(s,w);ang2=a+(1 if j2%2 else -1)*rnd(.56,1.39);d=V(m.cos(ang2),0,m.sin(ang2));side=V(-d[2],0,d[0]);pp=p+d*rnd(.67,1.24)+UP*rnd(.22,.87);sec=curve(p,pp,side*rnd(-.16,.16)+UP*.09,4)
   sr=r*(.165-.06*w);tube([fit(v)for v in sec],[sr,sr*.7,sr*.44,.004],5,bark)
   for k in range(4 if dense else 3):
    t=(.29,.51,.74,.95)[k]+rnd(-.036,.026);p=move(sec,t);di2=unit(d*.58+side*(-1 if k%2 else 1)*rnd(.65,1.05)+UP*rnd(-.27,.54));end=p+di2*rnd(.41,.79);tw=curve(p,end,UP*.051,3);tube([fit(v)for v in tw],[.0106,.0063,.003],4,bark)
    for n in range(6 if dense else 4):
     u=(n+.48)/(6.2 if dense else 4.2);pt=move(tw,u);c=unit(np.cross(di2,UP));dire=unit(di2*.60+c*(-1 if n%2 else 1)*rnd(.58,1.2)+UP*rnd(-.41,.51));lg=rnd(.63,.87) if dense else rnd(.57,.75);b0=fit(pt);b1=fit(pt+dire*lg);vec=b1-b0
     # Two folded planes per botanical shoot at this metric scale; opaque branch ends separated.
     blade(b0,vec,float(np.linalg.norm(vec)),lg*rnd(.80,1.04),rnd(.075,.25),branchrole,leaf,roll=rnd(-.67,.72))
 for vv,uv in shell(bg.FUSED,step=.028 if dense else .04,budget=1450 if dense else 630,ground=root[1]-.039):F(vv,0x776759,bark,uv,186)
 bg.FUSED.clear();stats['trees_faces']+=len(G)-start
def quad(v,role,col,n):
 v=[np.asarray(x,float) for x in v];normal=np.cross(v[1]-v[0],v[3]-v[0]);h=int(np.argmax(abs(normal)))
 uv=[(p[2],p[1])if h==0 else (p[0],p[2])if h==1 else(p[0],p[1])for p in v];F(v,col,n,uv,role)
def bed(name,x0,x1,z0,z1,seed):
 global rng
 # A low-garden edge and mat of real planted earth, following original sloping grade rather than flattening it.
 rng=random.Random(seed);borderrows.append([name,x0,x1,z0,z1]);eps=.044
 # Nonuniform tessellation along z keeps the profile conformal to the existing ground triangles.
 xx=[x0,(x0+x1)*.5,x1];zs=np.linspace(z0,z1,7)
 def p(x,z,h):
  y,n=ground(x,z)
  if not n.startswith('Far land'):raise ValueError((name,x,z,y,n))
  return V(x,y+h,z)
 for za,zb in zip(zs,zs[1:]):
  for xa,xb in zip(xx,xx[1:]):
   corners=[p(xa,za,.025),p(xa,zb,.025),p(xb,zb,.025),p(xb,za,.025)]
   if min(nearest(c[[0,2]])[0]for c in corners)<2.66:raise ValueError(('edge near road',name,corners))
   quad(corners,190,0x625549,name+' | planted garden soil')
 # Discrete weathered low edge stones, individually shaped, tiny joints and true ground contact.
 lines=[((x0,z0),(x1,z0)),((x1,z0),(x1,z1)),((x1,z1),(x0,z1)),((x0,z1),(x0,z0))]
 for s0,s1 in lines:
  a=np.array(s0);b=np.array(s1);D=b-a;L=np.linalg.norm(D);di=D/L;sd=np.array([-di[1],di[0]])
  M=max(2,int(L/.31))
  for j in range(M):
   u=a+D*(j/M)+di*.008;v=a+D*((j+1)/M)-di*.008;w=rnd(.038,.057);hh=rnd(.057,.096)
   pts=[u+sd*w,u-sd*w,v-sd*w,v+sd*w];lo=[p(k[0],k[1],-.006)for k in pts];hi=[p(k[0],k[1],hh)for k in pts]
   quad(hi,191,0x6d6b64,name+' | low stone edging')
   for k in range(4):quad([lo[k],lo[(k+1)%4],hi[(k+1)%4],hi[k]],191,0x6f6c61,name+' | low stone edging')
def shrub(x,z,H,i,typ='aucuba',beds=False):
 n=f'North garden living {typ} {i:02d}';r=record(n,x,z,'shrub',.18,.006,.025 if beds else 0,('Far land',))
 start=len(G);bg.rng=random.Random(97513+i*533)
 if typ=='fatsia':rg.fatsia(r[0],r[2],r[1],H,500+i)
 else:rg.aucuba(r[0],r[2],r[1],H,500+i)
 for q in G[start:]:q[3]=n+' | '+q[3].split(' | ')[-1]
 stats['shrub_faces']+=len(G)-start
def crop(x,z,H,i):
 # A tended late-summer herb: original existing serrate broad-leaf donor, in botanically paired leaves.
 n=f'North kitchen garden broadleaf herb {i:03d}';r=record(n,x,z,'cultivated herb',.055,.005,0,('Garden raised soil beds',))
 start=len(G);bg.rng=random.Random(55823+i*151);rr=bg.rng
 a=rr.uniform(0,m.tau)
 st=[r,r+UP*(H*.35),r+V(.006,H*.68,.012),r+UP*H]
 tube(st,[.0052,.0039,.0023,.0012],4,n+' | stem')
 for j in range(5):
  h=(.19,.35,.51,.67,.84)[j];base=move(st,h)
  for side in (-1,1):
   phi=a+1.68*j+side*m.pi*.5;d=V(m.cos(phi),rr.uniform(.04,.45),m.sin(phi));sz=rr.uniform(.093,.153)*(.92+.18*m.sin(m.pi*h))
   e=base+unit(d)*rr.uniform(.009,.023);tube([base,e],[.0018,.0012],3,n+' | petiole')
   # natural petite leaf form / vein map from the existing original donor (not an exact crop scan).
   blade(e,d,sz,sz*.74,.17,181,n+' | paired serrate leaves',roll=rr.uniform(-.35,.35))
 stats['herb_faces']+=len(G)-start
def grasses(x,z,H,i):
 r=record(f'North garden tuft {i}',x,z,'grass',.055,.008,.025,('Far land',));n=f'North garden groundcover tuft {i} | narrow leaf blade';rr=random.Random(24124+227*i);start=len(G)
 for j in range(10):
  ph=j*2.39+rr.uniform(-.18,.21);di=V(m.cos(ph),0,m.sin(ph));side=V(-di[2],0,di[0]);h=H*rr.uniform(.66,1.17);L=H*rr.uniform(.27,.62);w=rr.uniform(.012,.022)
  def pp(t,u):return fit(r+UP*h*(1.7*t-1.1*t*t)+di*L*t*t+side*(u-.5)*w*(1-.96*t))
  for a,b in [(0,.49),(.49,1.)]:
   col=rr.choice([0x5f743b,0x687b44,0x566b31,0x75864a]);F([pp(a,0),pp(a,1),pp(b,1),pp(b,0)],col,n,[(0,a),(1,a),(1,b),(0,b)],192)
 stats['grass_faces']+=len(G)-start
def main():
 maple_tree(1,-2.08,-57.11,5.73,.182,1.65,[(8,2.05,.68),(73,1.82,.85),(142,1.48,.79),(206,1.74,.86),(266,1.63,.81),(320,2.14,.95),(111,.93,1.0)],True)
 maple_tree(2,-6.95,-58.72,4.94,.164,1.72,[(11,1.45,.85),(85,1.57,.87),(162,1.39,.93),(236,1.69,.79),(316,.9,1.02)],False)
 bed('North east-lane near garden strip',-2.92,-1.36,-53.56,-51.96,1013)
 bed('North mature maple planted border',-3.21,-1.73,-58.01,-55.10,1021)
 bed('North west-lane tended garden entrance strip',-10.02,-9.34,-55.63,-53.02,1050)
 # Keep a path open between separately planted beds.
 specs=[(-2.69,-52.2,.7,'aucuba'),(-2.11,-52.6,.77,'fatsia'),(-1.81,-52.22,.56,'aucuba'),(-2.63,-53.25,.56,'aucuba'),(-1.71,-53.26,.67,'fatsia'),
 (-2.99,-55.37,.71,'aucuba'),(-2.37,-55.56,.69,'fatsia'),(-1.99,-55.42,.65,'aucuba'),(-2.99,-56.29,.79,'aucuba'),(-2.82,-57.56,.72,'fatsia'),(-1.85,-57.70,.53,'aucuba'),
 (-9.72,-53.31,.66,'fatsia'),(-9.68,-54.08,.74,'aucuba'),(-9.69,-54.91,.60,'fatsia'),(-9.73,-55.37,.58,'aucuba')]
 for i,(x,z,H,typ) in enumerate(specs):shrub(x,z,H,i,typ,True)
 # Fill actual raised soil beds, not a blanket procedural "lawn". Four visibly different paired crop rows.
 rr=random.Random(16257);i=0
 for a,b in [(-9.05,-7.95),(-7.65,-6.55),(-6.25,-5.15),(-4.85,-3.75)]:
  for f in [0.27,.73]:
   for j in range(7):
    x=a+(b-a)*f+rr.uniform(-.048,.044);z=-56.13+j*.635+rr.uniform(-.052,.053)
    crop(x,z,rr.uniform(.26,.43)*(1.05 if a>-6 else 1.),i);i+=1
 for i,(x,z,h) in enumerate([(-2.88,-53.04,.22),(-2.78,-52.41,.18),(-1.48,-52.87,.21),(-2.40,-53.47,.25),(-2.59,-52.06,.21),(-2.61,-55.19,.21),(-3.02,-55.83,.19),(-3.04,-56.81,.28),(-2.51,-57.89,.23),(-1.89,-56.18,.24),(-2.77,-57.38,.21),(-9.47,-53.76,.17),(-9.90,-54.64,.22),(-9.47,-55.15,.16)]):grasses(x,z,h,i)
 cols={}
 for role in (180,181,182,183,184,185,187):
  a=Image.open(P/'materials'/f'{role}-base.png');r=[round(v)for v in ImageStat.Stat(a.convert('RGB'),mask=a.getchannel('A')).mean];cols[role]=r[0]<<16|r[1]<<8|r[2]
 for q in G:
  if q[5] in cols:q[2]=cols[q[5]]
  if q[5] in (180,181,182,183,184,185,187):
   vv=[fit(np.array(pt)) for pt in q[0]];n=unit(np.cross(vv[1]-vv[0],vv[-1]-vv[0]))
   if len(set(tuple(a.round(5))for a in vv))>=3 and float(n@n)>.98:
    q[0]=[a.round(5).tolist()for a in vv];q[1]=n.round(5).tolist()

 mats={192:{'name':'Summer susuki / Miscanthus narrow living lamina','color':0x657644,'roughness':.69,'metallic':0,'metresPerRepeat':1,'twoSided':True,'translucency':.21}}
 cut=[[r['x'],r['z'],r['radius']*2,r['radius']*2,r['ground']+2.3,r['ground'],r['name']+' trunk contact']for r in rootrows if r['type']=='tree']
 out={'schema':'Yomichi render faces 1','units':'metres, Y-up','geo':G,'cut':cut,'removeObjects':[],'materials':mats,'sourceSHA256':hashlib.sha256(src.read_bytes()).hexdigest(),'roots':rootrows,'bedFootprints':borderrows,'counts':dict(stats)}
 (P/'north-side-gardens.json').write_text(json.dumps(out,separators=(',',':')));print(len(G),stats,collections.Counter(r['type']for r in rootrows))
if __name__=='__main__':main()
