"""Rebuild specific retained legacy railway-court surfaces as measured physical construction.

Runtime source geometry and surface atlas remain byte-for-byte unchanged. Selected old
surface IDs are excluded from draw packets only; aperture wall geometry is reinstated
at the exact original extents with actual openings, reveals, glass and curtains.
"""
from pathlib import Path
import json,gzip,hashlib,math,struct,collections,random
import numpy as np
ROOT=Path(__file__).resolve().parent; BASE=ROOT/'r16-base'; OUT=ROOT/'out'; OUT.mkdir(exist_ok=True)
source=json.load(gzip.open(ROOT/'rail-court.json.gz','rt'))['geo']
world=json.load(open(BASE/'world.json'))
raw=gzip.decompress((BASE/'scene.bin.gz').read_bytes())
P=np.ndarray((len(raw)//28,3),np.float32,buffer=raw,strides=(28,4)).reshape(-1,3,3)
F=np.ndarray((len(raw)//28,),np.int8,buffer=raw,offset=15,strides=(28,)).reshape(-1,3)[:,0]
sha=lambda b:hashlib.sha256(b).hexdigest()
# Use same existing public CC0 hash-addressed PBR resources as R15, not new downloads.
gb=gzip.decompress((BASE/'imports/architecture/kyoto-east-r15.glb.gz').read_bytes())
gd=json.loads(gb[20:20+struct.unpack_from('<I',gb,12)[0]])
images=[];textures=[];materials=[];verts=collections.defaultdict(list);normals=collections.defaultdict(list);uvs=collections.defaultdict(list);tangents=collections.defaultdict(list)
mapidx={}
for j in range(4,22):
 im=gd['images'][j];k=im['name'];assert sha((BASE/'imports/facade-model-maps'/im['uri'].split('/')[-1]).read_bytes())==im['extras']['yomichiRaster']['id']
 mapidx[k]=len(images);images.append(im);textures.append({'sampler':0,'source':len(images)-1})
class Mat:
 def __init__(self,name,base,metal,rough,scan=None,span=1,alpha=None,normal=.20):
  self.i=len(materials);self.span=span;self.name=name
  m={'name':name,'pbrMetallicRoughness':{'baseColorFactor':[*base,alpha if alpha is not None else 1.0],'metallicFactor':metal,'roughnessFactor':rough},'doubleSided':False}
  if scan:
   t=mapidx[scan+' diff']; n=mapidx[scan+' nor_gl']; r=mapidx[scan+' arm']
   m['pbrMetallicRoughness'].update({'baseColorTexture':{'index':t},'metallicRoughnessTexture':{'index':r}})
   m['normalTexture']={'index':n,'scale':normal};m['occlusionTexture']={'index':r,'strength':.38}
  if alpha is not None:m['alphaMode']='BLEND';m['doubleSided']=True
  materials.append(m)
wood=Mat('Kosen timber | aged sugi cladding',(.55,.48,.40),0,.87,'japanese_cedar_planks',1.1)
wooddark=Mat('Kosen timber | weathered posts/fascia',(.34,.25,.19),0,.89,'old_planks_02',2.)
joinery=Mat('Kosen timber | stained cedar joinery',(.47,.35,.24),0,.75,'old_planks_02',1.8)
lime=Mat('Kosen walls | traditional lime plaster',(.74,.71,.64),0,.93,'painted_plaster_wall',2.)
ochre=Mat('Kosen apartments | sand mortar finish',(.75,.68,.53),0,.94,'painted_plaster_wall',2.)
white=Mat('Kosen fabrication | painted mineral siding',(.72,.73,.69),0,.88,'white_plaster_02',1.)
cement=Mat('Kosen masonry | patched plinth and concrete sill',(.45,.45,.42),0,.9,'white_plaster_02',1.)
metal=Mat('Kosen services | weathered grey alloy',(.63,.65,.65),.55,.76,'metal_plate_02',2.,normal=.12)
bronze=Mat('Kosen sash | dark bronze anodised metal',(.19,.17,.132),.65,.35)
ivory=Mat('Kosen sash | pale anodised aluminium',(.48,.47,.40),.52,.38)
dark=Mat('Kosen gaskets | dark resilient seal',(.025,.025,.022),0,.9)
glass=Mat('Kosen actual single glass panes',(.34,.42,.44),0,.10,alpha=.135)
curtain1=Mat('Kosen cloth | warm hemmed muslin',(.53,.49,.39),0,.96)
curtain2=Mat('Kosen cloth | pale green woven curtain',(.36,.42,.34),0,.95)
opaqueglass=Mat('Kosen translucent high vent privacy glass',(.34,.39,.365),0,.35)
paint=Mat('Kosen services | old ivory powder coat',(.68,.67,.59),0,.76)
pipe=Mat('Kosen gutter | dark galvanised downpipe',(.205,.22,.21),.42,.57)
copper=Mat('Kosen service | bronzed pipe and brackets',(.32,.22,.11),.6,.54)
metalwall=Mat('Kosen repair shop | aged zinc sheet',(.5,.51,.51),.56,.78,'metal_plate_02',2.,normal=.12)
# Clay relief uses true roof geometry; a muted scan reproduces variegated ceramic finish.
# UV globally continuous with metre-scale scan; normal scale kept low so tile relief isn't doubled.
tiles=[Mat('Kosen fired kawara | batch '+str(i),(.73*d,.77*d,.80*d),0,.86,'grey_roof_tiles',3.,normal=.11) for i,d in enumerate([.87,.92,.97,1.0,1.03])]
ridge=Mat('Kosen fired kawara | rounded ridge and end caps',(.16,.17,.17),0,.59)
gert=Mat('Kosen old roof | rain gutter',(.27,.24,.20),.34,.65)
frontcedar=Mat('Kosen visible wooden joinery | oiled cedar worn natural grain',(.82,.74,.65),0,.79,'old_planks_02',1.8,normal=.24)
frontdark=Mat('Kosen visible cladding | weathered sugi narrow boards',(.63,.55,.47),0,.88,'japanese_cedar_planks',1.1,normal=.24)
frontplaster=Mat('Kosen visible upper render | warm mineral lime',(.75,.72,.65),0,.91,'painted_plaster_wall',2,normal=.18)
frontcement=Mat('Kosen concrete | weathered mineral aggregate',(.60,.57,.53),0,.91,'white_plaster_02',1.,normal=.29)
mat_by_id={130:wood,132:lime,140:white,162:ochre}
parts=collections.Counter();cur_part=''
def unit(v):
 a=np.asarray(v,np.float64);return a/np.linalg.norm(a)
def tri(m,p,uv=None,N=None):
 a,b,c=np.asarray(p,np.float64);cr=np.cross(b-a,c-a)
 if np.linalg.norm(cr)<1e-9:raise ValueError(('degenerate',cur_part,p))
 n=unit(cr)
 if N is not None and np.dot(n,N)<0:b,c=c,b;n=-n; uv=None if uv is None else [uv[0],uv[2],uv[1]]
 if uv is None:
  ax=np.argmax(abs(n)); ij=([2,1] if ax==0 else [0,2] if ax==1 else [0,1])
  uv=np.array([a[ij],b[ij],c[ij]])/m.span
 uv=np.array(uv,float)
 d=uv[1]-uv[0];e=uv[2]-uv[0];det=d[0]*e[1]-d[1]*e[0]
 if abs(det)<1e-12:raise ValueError(('degenerate uv',cur_part,p,uv))
 t=unit(((b-a)*e[1]-(c-a)*d[1])/det);bt=((c-a)*d[0]-(b-a)*e[0])/det
 w=1. if np.dot(np.cross(n,t),bt)>0 else -1.
 verts[m.i].extend([a,b,c]);normals[m.i].extend([n]*3);uvs[m.i].extend(uv);tangents[m.i].extend([[*t,w]]*3);parts[cur_part]+=1
def face(m,p,uv=None,N=None):
 tri(m,[p[i] for i in (0,1,2)],None if uv is None else [uv[i] for i in (0,1,2)],N)
 tri(m,[p[i] for i in (0,2,3)],None if uv is None else [uv[i] for i in (0,2,3)],N)
def box(m,lo,hi):
 x,y,z=lo;X,Y,Z=hi
 assert min(X-x,Y-y,Z-z)>1e-6,(cur_part,lo,hi)
 ps=[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)]
 for f in [(0,3,2,1),(4,5,6,7),(0,4,7,3),(1,2,6,5),(0,1,5,4),(3,7,6,2)]:face(m,[ps[i] for i in f])
def tube(m,a,b,r,sides=10,cap=True):
 a=np.array(a);b=np.array(b);e=unit(b-a);u=unit(np.cross(e,(1,0,0) if abs(e[0])<.9 else (0,1,0)));v=np.cross(e,u)
 ring=[r*(u*math.cos(2*math.pi*i/sides)+v*math.sin(2*math.pi*i/sides)) for i in range(sides)]
 for i,R in enumerate(ring):
  S=ring[(i+1)%sides];face(m,[a+R,a+S,b+S,b+R],[[i/sides,0],[(i+1)/sides,0],[(i+1)/sides,np.linalg.norm(b-a)/m.span],[i/sides,np.linalg.norm(b-a)/m.span]])
  if cap:
   tri(m,[a,a+S,a+R],[[0,0],[math.cos((i+1)*2*math.pi/sides),math.sin((i+1)*2*math.pi/sides)],[math.cos(i*2*math.pi/sides),math.sin(i*2*math.pi/sides)]])
   tri(m,[b,b+R,b+S],[[0,0],[math.cos(i*2*math.pi/sides),math.sin(i*2*math.pi/sides)],[math.cos((i+1)*2*math.pi/sides),math.sin((i+1)*2*math.pi/sides)]])
# Exact source triangles matched by vertex tuple (float32, canonical unordered; verify live).
def tkey(a):
 return tuple(sorted(tuple(float(x) for x in t) for t in np.asarray(a,np.float32)))
lookup=collections.defaultdict(list)
# Restrict matching to the three bounded court buildings, including side walls/rear.
center=P.mean(1)
filter=(F>=0)&(center[:,1]>0.06)&(center[:,1]<6.6)&(center[:,2]>-49.1)&(center[:,2]<-30.9)&(center[:,0]>-11)&(center[:,0]<10.2)
for i in np.where(filter)[0]:lookup[tkey(P[i])].append(int(i))
masks=set();wallreceipts=[];cutboxes=[];matchdrifts=[];candidate_ids=np.where(filter)[0];pc=P[candidate_ids];cc=pc.mean(1)
def matchwall(qs):
 ids=[]
 for q in qs:
  v=np.array(q[0],np.float32)
  for ij in [(0,1,2),(0,2,3)]:
   t=v[list(ij)]
   if np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))<1e-6:continue
   keys=lookup[tkey(t)]
   if len(keys)!=1:
    poss=candidate_ids[np.linalg.norm(cc-t.mean(0),axis=1)<.018]
    dist=[]
    for ii in poss:
     a=np.array(sorted(tuple(x) for x in P[ii]));b=np.array(sorted(tuple(x) for x in t));e=float(np.linalg.norm(a-b,axis=1).max())
     if e<=.014:dist.append((e,int(ii)))
    if len(dist)!=1:raise ValueError(('source triangle mismatch',q[3],keys,dist))
    keys=[dist[0][1]];matchdrifts.append({'id':keys[0],'sourceName':q[3],'cornerDeltaMax':dist[0][0]})
   i=keys[0]
   if i in masks:raise ValueError(('repeat source id',i,q[3]))
   ids.append(i);masks.add(i)
 return ids

def wall(name,spanwindows,side,m=None,frames=bronze,cloth=curtain1):
 global cur_part
 qs=[q for q in source if q[3].endswith(' | '+name)]
 assert len(qs)==6,(name,len(qs))
 a=np.array([p for q in qs for p in q[0]]);lo=a.min(0);hi=a.max(0)
 ax=0 if hi[0]-lo[0]<.3 else 2;u=2 if ax==0 else 0
 assert side in (-1,1)
 ids=matchwall([q for q in qs if abs(q[1][ax])>.99]);assert len(ids)==4
 lo=P[ids].min((0,1)).astype(float);hi=P[ids].max((0,1)).astype(float)
 a0,a1=lo[u],hi[u];h0,h1=lo[1],hi[1];outer=hi[ax] if side>0 else lo[ax];inner=lo[ax] if side>0 else hi[ax]
 m=m or mat_by_id[qs[0][5]]
 wr=[];pts=[]
 for c,w,bot,top in spanwindows:
  L,R=c-w/2,c+w/2
  assert L>a0+.1 and R<a1-.1 and bot>h0+.1 and top<h1-.10
  wr.append((L,R,bot,top))
 for i,(x,X,y,Y) in enumerate(wr):
  for X0,X1,Y0,Y1 in wr[:i]:assert max(x,X0)>=min(X,X1) or max(y,Y0)>=min(Y,Y1)
 cutboxes.append({'axis':ax,'lo':lo.tolist(),'hi':hi.tolist()})
 cur_part='wall shell : '+name
 def v(U,H,D):
  p=[0.,H,0.];p[u]=U;p[ax]=D;return p
 def q(U,V,H,J,D,N):
  face(m,[v(U,H,D),v(V,H,D),v(V,J,D),v(U,J,D)],N=N)
 N=[0.,0.,0.];N[ax]=side
 NN=[-k for k in N]
 us=sorted(set([a0,a1]+[x for r in wr for x in r[:2]]));hs=sorted(set([h0,h1]+[h for r in wr for h in r[2:]]))
 for x,X in zip(us,us[1:]):
  for y,Y in zip(hs,hs[1:]):
   c=(x+X)/2;d=(y+Y)/2
   if any(l<c<r and b<d<t for l,r,b,t in wr):continue
   q(x,X,y,Y,outer,N);q(x,X,y,Y,inner,NN)
 def reveal(mat,l,r,b,t,d0,d1,edge):
  if edge in [0,1]:
   U=[l,r][edge];F=[v(U,b,d0),v(U,t,d0),v(U,t,d1),v(U,b,d1)]
   n=[0.,0.,0.];n[u]=1 if edge==0 else -1
  else:
   H=[b,t][edge-2];F=[v(l,H,d0),v(r,H,d0),v(r,H,d1),v(l,H,d1)]
   n=[0.,1 if edge==2 else -1,0.]
  face(mat,F,N=n)
 # Retain exact native perimeter interfaces at the edges/floor/ceiling; only both broad wall faces are replaced.
 def lbox(mat,l,r,b,t,d0,d1):
  A=np.array(v(l,b,d0));B=np.array(v(r,t,d1));box(mat,np.minimum(A,B),np.maximum(A,B))
 def ring(mat,l,r,b,t,th,d0,d1):
  lbox(mat,l,r,b,b+th,d0,d1);lbox(mat,l,r,t-th,t,d0,d1)
  lbox(mat,l,l+th,b+th,t-th,d0,d1);lbox(mat,r-th,r,b+th,t-th,d0,d1)
 for j,(l,r,b,t) in enumerate(wr):
  cur_part='actual aperture : '+name+' '+str(j+1)
  for edge in range(4):reveal(m,l,r,b,t,outer,inner,edge)
  # Entire sash sits INSIDE the wall; opening geometry includes the depth reveal.
  d0=outer-side*.032;d1=outer-side*.091
  ring(frames,l+.002,r-.002,b+.002,t-.002,.042,d0,d1)
  for i in range(2):
   L=l+.046+(r-l-.092)*i/2+0.003;R=l+.046+(r-l-.092)*(i+1)/2-0.003
   B=b+.046;T=t-.046
   D0=outer-side*(.048+.017*i);D1=D0-side*.032
   ring(frames,L,R,B,T,.021,D0,D1)
   # Single actual clear glass panel, recessed behind the frame profile.
   Dg=D1+side*.005;gp=[v(L+.0215,B+.022,Dg),v(R-.0215,B+.022,Dg),v(R-.0215,T-.022,Dg),v(L+.0215,T-.022,Dg)]
   face(glass,gp,[[0,0],[1,0],[1,1],[0,1]],N)
  # Rain drip above lintel and projecting sill. Deliberately anchored at outer plane.
  lbox(frames,l-.040,r+.040,t+.010,t+.035,outer+side*.048,outer+side*.007)
  lbox(cement,l-.030,r+.030,b-.036,b-.008,outer+side*.046,outer+side*.003)
  # A physical folded fabric screen behind one or both leaves: no painted facade.
  D=inner-side*.075
  cp=cloth
  left=l+.065;right=r-.060
  # A small gap at centre and a three-dimensional pleated fabric, interior side.
  for L,R in [(left,(l+r)/2-.025),((l+r)/2+.03,right)]:
   Nf=12
   for k in range(Nf):
    u0=L+(R-L)*k/Nf;u1=L+(R-L)*(k+1)/Nf
    dA=D-side*(.022*(k%2));dB=D-side*(.022*((k+1)%2))
    face(cp,[v(u0,b+.075,dA),v(u1,b+.075,dB),v(u1,t-.048,dB),v(u0,t-.048,dA)],[[k/Nf,0],[(k+1)/Nf,0],[(k+1)/Nf,1],[k/Nf,1]],N)
  tube(bronze,v(l-.04,t+.03,inner-side*.07),v(r+.04,t+.03,inner-side*.07),.012,8)
  # Side timber storm shutters or window guard according to dwelling.
  if frames is joinery:
   cur_part='timber rain shutter boxes : '+name
   W=.15
   if l-W-.02>a0:
    lbox(wooddark,l-W-.02,l-.02,b-.018,t+.028,outer+side*.007,outer+side*.086)
    lbox(joinery,l-W-.015,l-.025,t+.028,t+.046,outer-side*.002,outer+side*.096)
 wallreceipts.append({'name':qs[0][3],'bounds':[lo.tolist(),hi.tolist()],'windows':wr,'removed_ids':ids})
# Morita: retain annex/loading party wall; corners retain original envelopes. Ground side + rear; upstairs screened glass.
wall('wooden dwelling left end',[(-34.95,1.40,1.08,2.12)],-1,wood,joinery)
wall('wooden dwelling rear',[(-8.37,1.40,1.07,2.17)],-1,wood,joinery)
wall('upper tansu room left end',[(-33.35,1.12,3.60,4.67),(-36.46,1.15,3.60,4.67)],-1,lime,joinery)
wall('upper tansu room right end',[(-34.44,1.18,3.65,4.65)],1,lime,joinery,curtain2)
wall('upper tansu room rear',[(-8.47,1.32,3.60,4.64)],-1,lime,joinery)
# Sheet metal shop: high industrial sliding light; keep the L-leg party wall intact.
wall('main fabrication hall right end',[(-34.22,1.42,1.62,2.56),(-36.3,.90,1.91,2.59)],1,white,ivory,curtain2)
wall('main fabrication hall rear',[(8.15,1.24,2.11,2.61)],-1,white,ivory,curtain2)
wall('subordinate L leg left end',[(-35.83,1.18,1.12,2.06)],-1,wood,bronze)
wall('subordinate L leg rear',[(5.61,.75,1.09,1.94)],-1,wood,bronze)
# Apartment unit windows, separate service windows and privacy screens. No changes to stairs/entries.
wall('shared residential ground floor left end',[(-45.63,1.15,1.03,2.17)],-1,ochre,bronze)
wall('shared residential ground floor right end',[(-44.91,.76,1.27,2.23)],1,ochre,bronze)
wall('shared residential ground floor rear',[(-3.22,1.27,1.08,2.21),(-.48,1.2,1.13,2.22)],-1,ochre,bronze,curtain2)
wall('upstairs dwelling left end',[(-45.54,1.31,3.55,4.70)],-1,lime,bronze)
wall('upstairs dwelling right end',[(-45.73,1.28,3.60,4.70)],1,lime,bronze)
wall('upstairs dwelling rear',[(-3.1,1.28,3.55,4.67),(-.47,1.26,3.56,4.67)],-1,lime,bronze,curtain2)
# Roof tiles: finite staggered courses, each individually cut to the host roof footprint.
# Existing baked roof = membrane/deck only. Relief top lies physically 20..65mm above it.
rng=random.Random(516)
def clip_polygon(poly,clip):
 # convex CCW polygon in roof local coordinates
 p=np.array(clip,float)
 if np.sum(p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1])<0:p=p[::-1]
 out=list(poly)
 for A,B in zip(p,np.roll(p,-1,axis=0)):
  old=out;out=[]
  if not old:return []
  e=B-A
  def val(x):return e[0]*(x[1]-A[1])-e[1]*(x[0]-A[0])
  for x,y in zip(old,old[1:]+old[:1]):
   a,b=val(x),val(y)
   if a>=-1e-9:out.append(x)
   if (a>0)!=(b>0) and abs(a-b)>1e-12:out.append(np.array(x)+(np.array(y)-x)*(a/(a-b)))
 return out
def roof_tiles(q):
 global cur_part
 P=np.array(q[0],float);P=np.unique(P,axis=0) if False else P[:3] if np.all(P[-1]==P[-2]) else P
 N=unit(q[1]);seed=np.array([0,1,0.])
 # Uphill tangent projected vertically; row follows eaves.
 U=unit(np.cross(seed,N)); V=unit(np.cross(N,U))
 if V[1]<0:U=-U;V=-V
 O=P[0];c=np.array([[np.dot(p-O,U),np.dot(p-O,V)] for p in P]);u0,v0=c.min(0);u1,v1=c.max(0)
 tiles_made=0
 # Each tile is a contoured finite slab, with smooth trough/rib section, and separated overlap line.
 # 26cm nominal width, 29cm exposed pitch; roof scan contributes only fine texture variation.
 cols=int(math.ceil((u1-u0)/.252));rows=int(math.ceil((v1-v0)/.287))
 dx=(u1-u0)/cols;dy=(v1-v0)/rows
 def v(x,y,h):return O+U*x+V*y+N*h
 for j in range(rows):
  for i in range(cols):
   L=u0+i*dx+.002;R=u0+(i+1)*dx-.002;B=v0+j*dy+.001;T=v0+(j+1)*dy-.002
   # Tiles tucked against existing ridge/hip caps by 35mm, no coincident ridge.
   if j==rows-1:T-=.031
   mat=rng.choices(tiles,weights=[1,2,4,4,1],k=1)[0]
   profile=[.043,.028,.025,.039,.059,.043]
   hit=False
   # Piecewise-linear curved surface strips clipped exactly to the measured pitch polygon.
   for k in range(5):
    a=L+(R-L)*k/5;b=L+(R-L)*(k+1)/5
    poly=clip_polygon([np.array([a,B]),np.array([b,B]),np.array([b,T]),np.array([a,T])],c)
    if len(poly)<3:continue
    # prevent degenerate polygon after clipping
    top=[];uv=[]
    for p in poly:
     x,y=p; h=profile[k]+(profile[k+1]-profile[k])*(x-a)/(b-a)+.009*(T-y)/(T-B)
     top.append(v(x,y,h));uv.append([(x-u0)/3.,(y-v0)/3.])
    for p in range(1,len(top)-1):
     if np.linalg.norm(np.cross(top[p]-top[0],top[p+1]-top[0]))<1e-9:continue
     tri(mat,[top[0],top[p],top[p+1]],[uv[0],uv[p],uv[p+1]],N);hit=True
    # Exposed lower lip normal offset down to old deck; only outer row edge, not invisible seams.
    for a0,b0,A,B0 in zip(poly,poly[1:]+poly[:1],top,top[1:]+top[:1]):
     if (abs(a0[1]-B)<1e-6 and abs(b0[1]-B)<1e-6) or (abs(a0[0]-L)<1e-6 and abs(b0[0]-L)<1e-6) or (abs(a0[0]-R)<1e-6 and abs(b0[0]-R)<1e-6):
      A0=v(*a0,.004);Bbase=v(*b0,.004)
      if np.linalg.norm(A0-Bbase)<1e-6:continue
      face(mat,[A,B0,Bbase,A0],[[0,.02],[np.linalg.norm(A-B0)/3,.02],[np.linalg.norm(A-B0)/3,0],[0,0]])
   if hit:tiles_made+=1
 return tiles_made
roofreceipt=[]
for q in source:
 name=q[3].split(' | ')[-1]
 if name.startswith('asymmetric ridge facing railway') and name.endswith(('west slope','east slope')) or name.startswith('asymmetric dark hip roof') and name.endswith(('street pitch','rear pitch','east hip','west hip')):
  cur_part='individually modelled interlocking fired roof tiles : '+name
  roofreceipt.append({'source':q[3],'tiles':roof_tiles(q)})
# Remaining physical details are true solid assemblies, anchored relative to source exterior faces.
# Morita gable rear bargeboards / rafters, dark perimeter battens and real gutters.
cur_part='Morita rear barge and exposed rafter ends'
# two rear boards on the roof end; old source only front barge.
for a,b in [((-10.75,5.21,-38.16),(-8.5254,6.29,-38.16)),((-8.5254,6.29,-38.16),(-6.21,5.21,-38.16))]:
 # fascia board extends back 5cm, top sits beneath roof edges without coplanarity
 A=np.array(a);B=np.array(b);Z=np.array([0,0,-.053]);Y=np.array([0,-.125,0])
 face(wooddark,[A+Z*.1+Y,B+Z*.1+Y,B+Z*.1,A+Z*.1])
 face(wooddark,[A+Z+Y,A+Z,A+Z*.1,A+Z*.1+Y])
 face(wooddark,[B+Z+Y,B+Z*.1+Y,B+Z*.1,B+Z])
 face(wooddark,[A+Z+Y,B+Z+Y,B+Z*.1+Y,A+Z*.1+Y])
 face(wooddark,[A+Z,B+Z,B+Z+Y,A+Z+Y])
 # underside rafters every 0.43m, visible projecting from rear eaves.
 for t in np.linspace(.08,.92,6):
  X=A+(B-A)*t
  box(wooddark,[X[0]-.036,X[1]-.18,-38.12],[X[0]+.036,X[1]-.10,-37.81])
# Three-dimensional roof drainage construction: half-round open channel and end outlet.
def half_gutter(m,a,b,r=.064):
 a=np.array(a);b=np.array(b);e=unit(b-a);up=np.array([0.,1.,0.]);s=unit(np.cross(e,up))
 for i in range(10):
  t0=math.pi*i/10;t1=math.pi*(i+1)/10
  u=s*math.cos(t0)-up*math.sin(t0);v=s*math.cos(t1)-up*math.sin(t1)
  face(m,[a+u*r,a+v*r,b+v*r,b+u*r])
  face(m,[a+v*(r-.006),a+u*(r-.006),b+u*(r-.006),b+v*(r-.006)])
  if i==0 or i==9:
   k=u if i==0 else v
   face(m,[a+k*r,a+k*(r-.006),b+k*(r-.006),b+k*r])
def downpipe(a,b,wallx=None,wallz=None):
 a=np.array(a);b=np.array(b)
 # physically bend into wall with discrete segments (pipes overlap at elbows intentionally).
 mid=a+(b-a)*.22;mid[0]=b[0];mid[2]=b[2];tube(pipe,a,mid,.037,10);tube(pipe,mid,b,.037,10)
 for y in [b[1]+1.,b[1]+2.4,b[1]+3.7]:
  if y>=mid[1]-.1:continue
  c=np.array([b[0],y,b[2]]);d=c.copy()
  if wallx is not None:d[0]=wallx
  else:d[2]=wallz
  if np.linalg.norm(d-c)>.02:tube(copper,c,d,.012,8)
cur_part='Morita side eaves gutters and downpipes'
half_gutter(gert,(-10.81,5.15,-31.60),(-10.81,5.10,-38.10))
half_gutter(gert,(-6.14,5.15,-31.60),(-6.14,5.10,-38.10))
downpipe((-10.81,5.08,-38.0),(-10.53,.17,-37.80),wallx=-10.48)
downpipe((-6.14,5.09,-38.05),(-6.36,.16,-37.8),wallx=-6.43)
cur_part='Apartment rear rainwater channel and side gutters'
# Front gutter retained; side/rear gutters added, keeping hip and tile edges.
half_gutter(gert,(-4.74,5.11,-48.865),(1.36,5.10,-48.865))
half_gutter(gert,(-4.875,5.10,-42.8),(-4.875,5.08,-48.71))
half_gutter(gert,(1.485,5.10,-42.8),(1.485,5.08,-48.71))
downpipe((-4.81,5.05,-48.78),(-4.67,.18,-48.58),wallz=-48.54)
downpipe((1.42,5.06,-48.8),(1.12,.18,-48.59),wallz=-48.54)
# Real wall service units with physical fan rings, fins, brackets. Orientation away from collision path.
def ac(side,x,z,y):
 # face normal along +/- X. Top and side metal case, fan opening actual ring.
 d=x;X=x+side*.275;W=.76;H=.53
 p0=min(d,X);p1=max(d,X);front=X
 box(paint,[p0,y,z-W/2],[p1,y+.045,z+W/2])
 box(paint,[p0,y+H-.039,z-W/2],[p1,y+H,z+W/2])
 for c in [-1,1]:
  L=z+c*.358-.017;R=L+.034
  box(paint,[p0,y+.045,L],[p1,y+H-.039,R])
 # back plate inset, real top grille and physical fan geometry dark behind fins
 box(dark,[min(d+side*.018,d+side*.036),y+.06,z-.35],[max(d+side*.018,d+side*.036),y+H-.052,z+.35])
 C=np.array([front-side*.025,y+.267,z-.13]);N=np.array([side,0,0]);a=0.191
 for i in range(24):
  t0=2*math.pi*i/24;t1=2*math.pi*(i+1)/24
  p=np.array([0.,math.sin(t0),math.cos(t0)]);q=np.array([0.,math.sin(t1),math.cos(t1)])
  face(paint,[C+p*a,C+q*a,C+q*(a-.014),C+p*(a-.014)])
 # axle and 5 individual broad twisted fan blades.
 tube(metal,C-N*.075,C-N*.018,.044,12)
 for i in range(5):
  t=math.pi*2*i/5;a0=np.array([0,math.sin(t),math.cos(t)]);a1=np.array([0,math.sin(t+.64),math.cos(t+.64)])
  face(dark,[C-N*.065+a0*.048,C-N*.065+a0*.167,C-N*.082+a1*.178,C-N*.083+a1*.065])
 # mesh grille bars (thin cylindrical physical rods)
 for k in range(-7,8):
  zz=z-.13+k*.024; lim=math.sqrt(max(.0,.18**2-(zz-(z-.13))**2))
  tube(metal,[front+side*.002,y+.267-lim,zz],[front+side*.002,y+.267+lim,zz],.0032,6)
 for k in range(9):
  yy=y+.092+k*.043
  box(metal,[min(front-side*.022,front),yy,z+.125],[max(front-side*.022,front),yy+.012,z+.345])
 # L-shaped wall feet and service pipe, no entry obstruction.
 for Z in [z-.24,z+.24]:
  box(metal,[p0,y-.055,Z-.024],[p1,y-.025,Z+.024])
  tube(metal,[d,y-.04,Z],[front-side*.03,y-.13,Z],.013,8)
 tube(copper,[d+side*.08,y+.08,z+.41],[d+side*.08,y-.245,z+.41],.012,8)
 tube(pipe,[d+side*.08,y-.245,z+.41],[d+side*.018,y-.245,z+.41],.018,8)
cur_part='Apartment period outdoor AC units and condensate lines'
ac(1,1.095,-47.14,1.10)
ac(-1,-4.645,-47.0,.37)
cur_part='Morita outdoor 2004 wall mounted compressor'
ac(-1,-10.495,-32.82,.38)
cur_part='Sheet metal workshop outdoor ventilation louvres'
# Real small aluminium service vent, layered louvers in framed face. Mounted away from side windows.
for x,z,y in [(9.842,-33.0,2.1),(4.548,-36.95,1.13)]:
 side=1 if x>8 else -1
 front=x+side*.07;d0=x+side*.008
 box(dark,[min(d0,front),y,z-.22],[max(d0,front),y+.36,z+.22])
 for k in range(8):
  yy=y+.033+k*.041;face(metal,[(front,yy,z-.21),(front,yy,z+.21),(front-side*.031,yy+.022,z+.21),(front-side*.031,yy+.022,z-.21)])
# Japanese service meters / conduits at actual visible sides.
def meter(side,x,z,y):
 # cabinet face on side; tinted plastic electrical reading window, round analog dial.
 X=x+side*.075
 box(paint,[min(x,X),y,z-.126],[max(x,X),y+.245,z+.126])
 # clear dial plane separated from cabinet face, physical dark rim and reading face
 D=X+side*.013
 tube(bronze,[X,y+.145,z],[D,y+.145,z],.067,16)
 tube(ivory,[D,y+.145,z],[D+side*.002,y+.145,z],.054,16)
 tube(dark,[D+side*.003,y+.146,z],[D+side*.003,y+.178,z+.022],.004,6)
 tube(pipe,[x+side*.025,y,z],[x+side*.025,.22,z],.012,8)
cur_part='Morita and apartments meter boxes and service conduit'
meter(-1,-10.492,-34.0,1.18)
meter(1,1.092,-44.00,1.31)
meter(1,9.842,-37.12,1.22)
# Sheet-metal rear roof has only broad sheet surface; real folded seam ribs,
# edge fasteners and cap from exact roof plane. Front rib course already authored and retained.
cur_part='Sheet-metal rear roof seam folds and standing cap'
for i in range(15):
 x=6.39+i*(9.94-6.39)/14
 # from measured plane endpoints. Raised folded seam above deck.
 z0,z1=-35.0,-37.62
 for dx,w in [(0,.008)]:
  face(metalwall,[(x-w,3.1505,z0),(x+w,3.1505,z0),(x+w,3.0185,z1),(x-w,3.0185,z1)])
  face(metalwall,[(x-w,3.1285,z0),(x-w,3.1505,z0),(x-w,3.0185,z1),(x-w,2.9965,z1)])
  face(metalwall,[(x+w,3.1285,z0),(x+w,2.9965,z1),(x+w,3.0185,z1),(x+w,3.1505,z0)])
 # fastening heads into rear pan
 for z in [-35.3,-36.3,-37.2]:
  y=3.12+(z+34.94)*(.13/2.73);tube(metal,(x,y+.024,z),(x,y+.033,z),.014,8)
# Existing frontal construction is physically detailed but original static material reproduces
# yellow heavily tinted cedar and unconvincing low-res plaster. Retain exact triangle shapes,
# using calibrated shared photographed PBR maps for visible joinery and masonry only.
front_receipt=[]
front_missing=[]
def front_material(q):
 name=q[3].split(' | ')[-1];mid=q[5];lot=q[3].split(' | ')[0]
 if lot=='Kosen west':
  if mid in [130,131] and any(key in name for key in ('sill and threshold','front timber divider','side panel','street header','closed entry inside niche','entry spaced battens','upper cladding','gable tie','full height living room sash','upstairs square sliding sash','deep bargeboard','unpainted underside','annex weathered post','annex anchored eave purlin','annex canopy tied','rain hood under gable fascia','annex roof well below eaves fascia')):
   return frontdark if mid==130 else frontcedar
  if mid==132 and 'plaster bay' in name:return frontplaster
 if lot=='Kosen rear':
  if mid in [132,162] and any(key in name for key in ('varied ground-floor panels','above doors','upper plaster strips','upper eaves head','upper wall inset toe')):return ochre if mid==162 else frontplaster
  if mid==139 and any(key in name for key in ('projecting continuous balcony slab','post square stone base','under hall sash','outside stair treads','upper stair landing')):return frontcement
 if lot=='Kosen east':
  if mid in [130,140] and any(key in name for key in ('stepped rear L wall','side roof enclosed cement-board','side roof enclosed structural wallhead')):return frontdark if mid==130 else frontplaster
  if mid==139 and any(key in name for key in ('yard pad','short left gate pier')):return frontcement
 return None
cur_part='exact source-frontal PBR face replacement'
for q in source:
 mat=front_material(q)
 if not mat:continue
 v=np.array(q[0],np.float32)
 for ij in [(0,1,2),(0,2,3)]:
  t=v[list(ij)]
  if np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0]))<1e-6:continue
  poss=lookup[tkey(t)]
  if len(poss)!=1 or poss[0] in masks:
   front_missing.append(q[3]);continue
  i=poss[0]
  # Preserve precisely the native orientation and source geometry. Material uses metric texture coordinates.
  masks.add(i);tri(mat,P[i],N=q[1]);front_receipt.append({'id':i,'sourceName':q[3],'material':mat.name})
# Cut exact positive-area coplanar seams against retained native faces and earlier new faces.
from clip_coplanars import clip_mesh
verts,normals,uvs,tangents,clipstats=clip_mesh(verts,normals,uvs,tangents,P,F,masks)
# Write model with world-positioned geometry (model position 0, identity).
binary=bytearray();views=[];accessors=[];primitives=[]
def attr(A,ty,count,typ,target=None,bounds=False):
 A=np.ascontiguousarray(A); off=len(binary);binary.extend(A.tobytes());binary.extend(b'\0'*((-len(binary))%4));i=len(views);views.append({'buffer':0,'byteOffset':off,'byteLength':A.nbytes,**({'target':target} if target else {})})
 k=len(accessors);v={'bufferView':i,'componentType':ty,'count':count,'type':typ}
 if bounds:v.update({'min':A.min(0).tolist(),'max':A.max(0).tolist()})
 accessors.append(v);return k
allp=[];allu=[];allm=[]
for m in sorted(verts):
 p=np.array(verts[m],np.float32);n=np.array(normals[m],np.float32);u=np.array(uvs[m],np.float32);t=np.array(tangents[m],np.float32)
 assert len(p)%3==0 and len(p)>0
 a={'POSITION':attr(p,5126,len(p),'VEC3',34962,True),'NORMAL':attr(n,5126,len(p),'VEC3',34962),'TEXCOORD_0':attr(u,5126,len(p),'VEC2',34962),'TANGENT':attr(t,5126,len(p),'VEC4',34962)}
 primitives.append({'attributes':a,'material':m,'mode':4});allp.append(p.reshape(-1,3,3));allu.append(u.reshape(-1,3,2));allm.extend([m]*(len(p)//3))
doc={'asset':{'version':'2.0','generator':'Yomichi R16 Kosen measured architecture, physical window and ceramic shell rebuild'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':'Kosen heritage masonry + service assemblies','mesh':0}],'meshes':[{'primitives':primitives}],'buffers':[{'byteLength':len(binary)}],'bufferViews':views,'accessors':accessors,'materials':materials,'textures':textures,'images':images,'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}]}
j=json.dumps(doc,separators=(',',':')).encode();j+=b' '*((-len(j))%4);glb=struct.pack('<III',0x46546c67,2,12+8+len(j)+8+len(binary))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(binary),0x004e4942)+binary
gz=gzip.compress(glb,mtime=0,compresslevel=9)
(OUT/'kosen-legacy-rebuild.glb.gz').write_bytes(gz);(OUT/'kosen-legacy-rebuild.glb').write_bytes(glb)
A=np.concatenate(allp);uv=np.concatenate(allu);np.savez_compressed(OUT/'triangles.npz',tri=A,uv=uv,mat=np.array(allm,int))
# exact rects representing wall now punctured; remove only actual matched old wall planes.
field=json.load(open(BASE/'opaque-rects.json'));drop=[]
for i,rect in enumerate(field['rectangles']):
 axis=rect[0];l=np.array(rect[1:4]);h=np.array(rect[4:7])
 for c in cutboxes:
  L=np.array(c['lo']);H=np.array(c['hi'])
  if axis==c['axis'] and l[axis]>=L[axis]-.002 and h[axis]<=H[axis]+.002 and np.all(l>=L-.003) and np.all(h<=H+.003):
   drop.append(i);break
mask={'version':1,'sceneUncompressedSHA256':sha(raw),'sourceSha':world['sourceSha'],'ids':sorted(masks),'occluderFieldSHA256':sha((BASE/'opaque-rects.json').read_bytes()),'occluderIds':sorted(drop)}
(OUT/'kosen-static-mask.json').write_text(json.dumps(mask,separators=(',',':'))+'\n')
rec={'source':'R15 exact rail-court authoring, no base mesh mutation','mask':mask,'walls':wallreceipts,'sourceCornerDrifts':matchdrifts,'roofPanels':roofreceipt,'coplanarSubtraction':clipstats,'sourceFrontPBR':front_receipt,'sourceFrontPreviouslyRemoved':front_missing,'parts':dict(parts),'triangles':len(A),'degenerateTriangles':int((np.linalg.norm(np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]),axis=1)<1e-8).sum()),'degenerateUVs':int((np.abs((uv[:,1,0]-uv[:,0,0])*(uv[:,2,1]-uv[:,0,1])-(uv[:,1,1]-uv[:,0,1])*(uv[:,2,0]-uv[:,0,0]))<1e-10).sum()),'bounds':[A.min((0,1)).tolist(),A.max((0,1)).tolist()],'glbSHA256':sha(glb),'gzipSHA256':sha(gz),'decodedBytes':len(glb),'transferBytes':len(gz)}
(OUT/'receipt.json').write_text(json.dumps(rec,indent=2));print(json.dumps({k:v for k,v in rec.items() if k not in ('mask','walls','parts')},indent=2));print('mask ids',len(masks),'occluders drop',drop)
