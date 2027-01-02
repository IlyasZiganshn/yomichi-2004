#!/usr/bin/env python3
"""Original west neighborhood extension: road physically supported on exact
source terrain; four individually planned small Japanese homes, real apertures,
eaves and shingles, rain drains; existing trees preserved. Direct-only QA
candidate; new collision/path and optical capture must be verified before use."""
import argparse,collections,gzip,hashlib,json,math,struct,urllib.request
from pathlib import Path
import numpy as np
from cook_terrain import read_model
from compile_world import compile_catalog
from cook_livedin_rooms import Mesh
H=lambda b:hashlib.sha256(b).hexdigest()
ROOT='a80905955b67e06cb09215d7ffd49212c84e74895acc2d1af920d8c88b3db266'
ASPHALT=['837a78bb1e94864c221f847c85480484e953a9ee958772481dd2c501e18def2e','18b91c2a6d83a8fbaa8d7fe84e80a66bd6451e4ec2774a09bf4429498c8f3912','35f582fb66d223d242d294616aec5749affdc6ca0a97067311cd6f247f7ef081']
CONCRETE=['59811fad71658323462287b072eef22ebb857c13bba63eeff34842a4d4dba8fe','0caa2f8681b5c81de775d32deb6ad0644e9f943015faf42e1e7cccfbd6c5c04f','e8c5155a2bd11734143b659b727304ed3a5afaae9e82f379dfc0833728d5fbc4']
WOOD=['1791105a8944bbf7bd06f953ad87c23801eee5391a911cde6e885f688db1551c','a3e549da4d0e91cb51c0f2052b174f12cc7dfeaf87c8433ad44198d0937063bb','7a47ae7b3e057eb8ce217dc36f4a00c7efad34fb2ec14cc3f2b2a4d31dac9bb8']
PLASTER=['3b65de91d65be6680b9ee4e626aa581d4676212f525f88f7f6f2cc07fc2edabf','2c435c341707709fbbf8a4dbbaa5ed32a7f3a50c48ed0a5ef33d9121a51f62ed','19c6b17a1a56f2f6ee5c3b6e377942b3e8d201a8714262bd1de5817fc62707aa']
METAL=['47d511a95b922bece5e7c8eea2ffce58ff36e7cda5045666f4cbc8b577d49d47','154ce2551d48e50df2fe7cf4cd6eb7503e895885510ea6053d59acda6c626669','720b13e27b736d10b1a2202c270829e860aa54db682aaf043628dea7413820c3']
MATS=[('CC0 worn road asphalt',[1,1,1],1,0,ASPHALT,'asphalt_04',2.0),('CC0 cast concrete',[.82,.83,.81],1,0,CONCRETE,'concrete_wall_009',2.2),('CC0 aged Japanese cedar',[.7,.66,.58],1,0,WOOD,None,1.25),('CC0 warm mortar plaster',[.88,.83,.72],1,0,PLASTER,None,1.1),('CC0 weathered metal roofing',[.45,.49,.46],.75,0,METAL,None,1.0),('fired ceramic dark grey',[.26,.27,.25],.68,0,None,None,1.),('painted weathered trim',[.18,.115,.067],.82,0,None,None,1.),('sash aluminium',[.36,.39,.38],.42,.65,None,None,1.),('neutral clear open window sheet',[.90,.94,.95],.11,0,None,None,1.),('interior warm paper and curtain',[.82,.79,.67],.92,0,None,None,1.),('roof timber underside',[.18,.104,.052],.9,0,None,None,1.),('aged galvanised drain and AC casing',[.50,.52,.49],.61,.45,None,None,1.),('matte black drain openings',[.052,.05,.048],.93,0,None,None,1.)]
CENTER=[[-11.55,-20.6],[-28,-20.6],[-34,-20.4],[-37,-18.7],[-41,-17.0],[-46,-17.5],[-54,-19.1],[-61,-18.0],[-67,-16.7],[-73,-16.2],[-75,-12.5]]
# Real 2004-era stylistic diversity, individually defined footprints and facade apertures.
LOTS=[
 {'id':'W6 cedar family home','box':[-35.5,-30.5,-30,-23.3],'side':1,'height':2.62,'roof':'tile','front':[(.08,.32,.18,2.13,'door'),(.45,.87,.87,2.02,'window')],'wall':2},
 {'id':'W7 mortar two-story home','box':[-52.8,-48.7,-25.2,-22.1],'side':1,'height':4.9,'roof':'tile','front':[(.05,.30,.18,2.12,'door'),(.43,.89,.86,2.08,'window'),(.10,.45,3.02,4.35,'window'),(.57,.90,3.12,4.35,'window')],'wall':3},
 {'id':'W8 low metal-roof workshop','box':[-61,-56,-26.7,-22.6],'side':1,'height':2.85,'roof':'metal','front':[(.09,.41,.18,2.28,'door'),(.48,.91,.64,2.29,'window')],'wall':3},
 {'id':'W9 postwar cedar terrace','box':[-40,-34.6,-13.5,-9.2],'side':-1,'height':4.6,'roof':'metal','front':[(.64,.86,.18,2.12,'door'),(.09,.51,.81,2.15,'window'),(.18,.79,3.02,4.14,'window')],'wall':2},
 {'id':'W10 compact concrete residence','box':[-53,-47,-13.2,-9.2],'side':-1,'height':4.75,'roof':'flat','front':[(.07,.29,.18,2.25,'door'),(.44,.90,.67,2.25,'window'),(.09,.44,3.11,4.28,'window'),(.57,.89,3.11,4.28,'window')],'wall':1},
 {'id':'W11 small plaster house','box':[-64,-58,-12.8,-9.2],'side':-1,'height':2.72,'roof':'tile','front':[(.08,.30,.18,2.14,'door'),(.42,.88,.73,2.00,'window')],'wall':3}]
class Terrain:
 def __init__(self,site,manifest,place):
  id='r24-native-soil-replacement';r=next(x for x in place['models']if x['id']==id);o=next(x for x in place['instances']if x['model']==id)
  g,_=read_model(site,manifest,r,o);T=np.concatenate([v[:,:12].copy().view('<f4').reshape(-1,3)[ix]for _,v,ix in g]).astype(float)
  lo=T.min(1);hi=T.max(1);ok=(hi[:,0]>=-80)&(lo[:,0]<=-9)&(hi[:,2]>=-36)&(lo[:,2]<=-7);self.T=T[ok];self.lo=self.T.min(1);self.hi=self.T.max(1)
 def h(self,x,z):
  a=self.T[(self.lo[:,0]-1e-7<=x)&(self.hi[:,0]+1e-7>=x)&(self.lo[:,2]-1e-7<=z)&(self.hi[:,2]+1e-7>=z)]
  assert len(a),(x,z,'no source ground')
  a0=a[:,0];u=a[:,1]-a0;v=a[:,2]-a0;qx=x-a0[:,0];qz=z-a0[:,2];det=u[:,0]*v[:,2]-v[:,0]*u[:,2];good=abs(det)>1e-10;den=np.where(good,det,1)
  s=(qx*v[:,2]-v[:,0]*qz)/den;t=(u[:,0]*qz-qx*u[:,2])/den;g=good&(s>=-1e-6)&(t>=-1e-6)&(s+t<=1+1e-6);Y=a0[:,1]+s*u[:,1]+t*v[:,1]
  assert g.any(),(x,z,'no ground intersection');return float(max(Y[g]))
class District(Mesh):
 def tri(self,k,p,n=None,want=None):
  old=len(self.data[k]);super().tri(k,p,n,want)
  if len(self.data[k])==old:return
  scale=MATS[k][-1]
  for i in range(old,len(self.data[k])):
   a=list(self.data[k][i]);v=np.array(a[3:6]);ax=int(np.argmax(abs(v)));axes=((2,1),(0,2),(0,1))[ax];a[6]=a[axes[0]]/scale*(-1 if v[ax]<0 else 1);a[7]=a[axes[1]]/scale;self.data[k][i]=tuple(a)
def clear(solids,x,z,rad):
 return not any(q[5]<1.6 and q[4]>.24 and abs(x-q[0])<q[2]/2+rad and abs(z-q[1])<q[3]/2+rad for q in solids)
def path_samples():
 P=np.array(CENTER,float);dense=[P[0]]
 for i in range(1,len(P)-1):
  a,b,c=P[i-1:i+2];du=b-a;dv=c-b;u=np.linalg.norm(du);v=np.linalg.norm(dv);du/=u;dv/=v
  # Tangent continuous quadratic fillet at bend, no abrupt miter/overlap.
  cut=min(2.6,.43*u,.43*v);a=b-du*cut;c=b+dv*cut
  start=dense[-1];n=max(2,math.ceil(np.linalg.norm(a-start)/.04));dense.extend(start+(a-start)*t for t in np.linspace(0,1,n+1)[1:])
  for t in np.linspace(0,1,max(40,math.ceil(2*cut/.04)))[1:]:dense.append((1-t)**2*a+2*(1-t)*t*b+t*t*c)
 start=dense[-1];n=max(2,math.ceil(np.linalg.norm(P[-1]-start)/.04));dense.extend(start+(P[-1]-start)*t for t in np.linspace(0,1,n+1)[1:])
 q=np.asarray(dense);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]
 x=np.linspace(0,s[-1],math.ceil(s[-1]/.35)+1)
 return np.stack([np.interp(x,s,q[:,i])for i in range(2)],1)
def lane(mesh,terrain,solids):
 samples=path_samples();rows=[];route=[]
 for i,p in enumerate(samples):
  tangent=samples[min(i+1,len(samples)-1)]-samples[max(i-1,0)];tangent/=np.linalg.norm(tangent);normal=np.array([-tangent[1],tangent[0]])
  points=[]
  for off in (-2.13,-1.93,-1.73,0.,1.73,1.93,2.13):
   x,z=p+normal*off;assert clear(solids,x,z,.025),(x,z,'road strikes original collider')
   # True source ground support, low physical paved elevation. Center slight crown.
   y=terrain.h(x,z)+(.045 if abs(off)<1.8 else .018)+.014*(1-abs(off)/2.13)
   points.append((x,y,z))
  assert clear(solids,*p,.25);route.append([float(p[0]),float(points[3][1]),float(p[1])]);rows.append(points)
 for a,b in zip(rows,rows[1:]):
  p=np.array([a[0],a[-1],b[-1],b[0]])[:,[0,2]];e=np.roll(p,-1,axis=0)-p;cr=e[:,0]*np.roll(e,-1,axis=0)[:,1]-e[:,1]*np.roll(e,-1,axis=0)[:,0]
  assert np.all(cr>0) or np.all(cr<0),'nonconvex/self-crossing paved strip'
  for j in range(len(a)-1):mesh.quad(0 if j in (2,3)else 1,a[j],a[j+1],b[j+1],b[j],[0,1,0])
  # Lower physical edge skirts into original terrain, not floating ribbons.
  for j in (0,6):
   aa=np.array(a[j]);bb=np.array(b[j]);cc=bb.copy();cc[1]-=.065;dd=aa.copy();dd[1]-=.065;mesh.quad(1,aa,bb,cc,dd,[0,0,-1 if j==0 else 1])
 polys=[np.array([a[0],a[-1],b[-1],b[0]])[:,[0,2]]for a,b in zip(rows,rows[1:])]
 def overlap(p,q):
  for r in (p,q):
   for v in np.roll(r,-1,axis=0)-r:
    axis=np.array([-v[1],v[0]]);a=p@axis;b=q@axis
    if min(a.max(),b.max())-max(a.min(),b.min())<1e-8:return False
  return True
 for i,p in enumerate(polys):
  for j,q in enumerate(polys[i+2:],i+2):
   if np.any(p.max(0)<q.min(0))or np.any(q.max(0)<p.min(0)):continue
   assert not overlap(p,q),('paved strip self-intersection',i,j)
 length=float(np.linalg.norm(np.diff(samples,axis=0),axis=1).sum());assert 65<length<80
 return route,length,rows
def house(dst,lot,terrain,solids):
 x0,x1,z0,z1=lot['box'];cx=(x0+x1)/2;frontZ=z1 if lot['side']==1 else z0;W=x1-x0;D=z1-z0;H0=lot['height'];sgn=lot['side']
 points=[[x,z]for x in (x0,(x0+x1)/2,x1)for z in (z0,(z0+z1)/2,z1)]
 ground=[terrain.h(*q)for q in points];base=max(ground)+.12;low=min(ground)-.10
 assert max(ground)-min(ground)<.5 and all(clear(solids,*q,.04)for q in points)
 local=District()
 # local house x∈[0,W], front z=0, back z=-D, actual floor datum.
 local.box(1,.03,W-.03,low-base,.12,-D+.03,-.03)
 local.box(2,.15,W-.15,.121,.155,-D+.15,-.15)
 def panel(xlen,height,op,transform,mat):
  thick=.17;xs=sorted(set([0,xlen]+[xlen*q for a,b,c,d,e in op for q in(a,b)]));ys=sorted(set([.12,height]+[q for a,b,c,d,e in op for q in(c,d)]))
  def Q(k,a,b,c,d,n):local.quad(k,*[transform(q)for q in(a,b,c,d)],transform(n,True))
  for x,xx in zip(xs,xs[1:]):
   for y,yy in zip(ys,ys[1:]):
    if any(x>=xlen*a-1e-6 and xx<=xlen*b+1e-6 and y>=c-1e-6 and yy<=d+1e-6 for a,b,c,d,e in op):continue
    Q(mat,(x,y,0),(xx,y,0),(xx,yy,0),(x,yy,0),(0,0,1))
    Q(3,(x,y,-thick),(x,yy,-thick),(xx,yy,-thick),(xx,y,-thick),(0,0,-1))
  for a,b,y,yy,kind in op:
   x=a*xlen;xx=b*xlen
   Q(6,(x,y,0),(x,yy,0),(x,yy,-thick),(x,y,-thick),(1,0,0));Q(6,(xx,y,-thick),(xx,yy,-thick),(xx,yy,0),(xx,y,0),(-1,0,0))
   Q(1,(x,y,-thick),(xx,y,-thick),(xx,y,0),(x,y,0),(0,1,0));Q(6,(x,yy,0),(xx,yy,0),(xx,yy,-thick),(x,yy,-thick),(0,-1,0))
   # Real recessed frame and glazing/door geometry at distinct depth.
   z=-.115;w=.055
   if kind=='door':
    Q(2,(x+.02,y+.025,z),(xx-.02,y+.025,z),(xx-.02,yy-.025,z),(x+.02,yy-.025,z),(0,0,1))
    for xj in (x+.11,(x+xx)/2,xx-.11):Q(6,(xj-.014,y+.04,z+.018),(xj+.014,y+.04,z+.018),(xj+.014,yy-.04,z+.018),(xj-.014,yy-.04,z+.018),(0,0,1))
    # Real inset jamb faces and a physical nickel pull, not printed lines.
    for xa,xb,ya,yb in ((x,x+.055,y,yy),(xx-.055,xx,y,yy),(x+.055,xx-.055,yy-.065,yy)):
     Q(6,(xa,ya,z+.032),(xb,ya,z+.032),(xb,yb,z+.032),(xa,yb,z+.032),(0,0,1))
    hx=xx-.13;hy=min(y+.92,yy-.2)
    a=transform((hx,hy-.075,z+.048));b=transform((hx,hy+.075,z+.048))
    local.pipe(7,a,b,.012,12)
    for dy in (-.075,.075):local.pipe(7,transform((hx,hy+dy,z+.012)),transform((hx,hy+dy,z+.048)),.012,12)

   else:
    Q(8,(x+w,y+w,z),(xx-w,y+w,z),(xx-w,yy-w,z),(x+w,yy-w,z),(0,0,1))
    for xa,xb,ya,yb in [(x,x+w,y,yy),(xx-w,xx,y,yy),(x+w,xx-w,y,y+w),(x+w,xx-w,yy-w,yy),((x+xx)/2-.022,(x+xx)/2+.022,y+w,yy-w)]:
     Q(7,(xa,ya,z+.018),(xb,ya,z+.018),(xb,yb,z+.018),(xa,yb,z+.018),(0,0,1))
    # Solid exterior sill with projecting drip edge and top flashing.
    for sy,mat in ((y-.018,7),(yy+.018,6)):
     Q(mat,(x-.025,sy,.035),(xx+.025,sy,.035),(xx+.025,sy,-.13),(x-.025,sy,-.13),(0,1,0))
     Q(mat,(x-.025,sy-.024,.035),(xx+.025,sy-.024,.035),(xx+.025,sy,.035),(x-.025,sy,.035),(0,0,1))
    # Inset curtain covers a different part of every window, not a fake painted pane.
    for i in range(14):
     start=.38 if lot['roof']=='tile' else (.57 if lot['roof']=='metal' else .48);span=1-start
     aa=x+w+(xx-x-2*w)*(start+i*span/14);bb=x+w+(xx-x-2*w)*(start+(i+1)*span/14);za=-.27+.025*math.sin(i*math.pi/2);zb=-.27+.025*math.sin((i+1)*math.pi/2)
     Q(9,(aa,y+w,za),(bb,y+w,zb),(bb,yy-w,zb),(aa,yy-w,za),(0,0,1))
 # Transform 4 distinct source facade planes (front/back/left/right).
 front=lambda q,n=False:tuple(q)
 back=lambda q,n=False:(-q[0]+(0 if n else W),q[1],-q[2]-(0 if n else D))
 left=lambda q,n=False:(-q[2],q[1],-q[0])
 right=lambda q,n=False:(q[2]+(0 if n else W),q[1],q[0]-(0 if n else D))
 side=[(.25,.62,.95,2.05,'window')];rear=[(.13,.46,.75,2.05,'window'),(.58,.86,.80,2.05,'window')]
 if H0>3:side=side+[(.42,.75,3.03,H0-.5,'window')];rear+= [(.16,.44,3.08,H0-.5,'window')]
 panel(W,H0,lot['front'],front,lot['wall']);panel(W,H0,rear,back,lot['wall']);panel(D,H0,side,left,lot['wall']);panel(D,H0,side,right,lot['wall'])
 if H0>3:local.box(2,.17,W-.17,2.53,2.62,-D+.17,-.17)
 local.box(10,.17,W-.17,H0-.06,H0,-D+.17,-.17)
 # Real interior division and restrained household/workshop furnishings.
 # Split back room blocks unnatural straight-through sightlines, leaves
 # doorway around the partition. Different use by original house type.
 local.box(3,.20,W*.64,.16,min(H0-.10,2.42),-D*.59-.055,-D*.59+.055)
 local.box(6,W*.64,W*.66,.16,min(H0-.10,2.42),-D*.59-.075,-D*.59+.075)
 local.box(2,.26,min(W*.43,1.8),.16,.84,-D*.53,-D*.53+.35)
 local.box(2,.25,min(W*.43,1.8),.855,.89,-D*.53-.018,-D*.53+.37)
 # A table or workshop bench, separate legs, top and shelves.
 tx0,tx1=W*.52,W*.84;tz0,tz1=-D*.47,-D*.25
 if lot['roof']=='metal':tz0,tz1=-D*.55,-D*.30
 ht=.84 if 'workshop' in lot['id'] else .66
 local.box(2,tx0,tx1,ht,ht+.045,tz0,tz1)
 for xx in (tx0+.045,tx1-.075):
  for zz in (tz0+.045,tz1-.075):local.box(6,xx,xx+.035,.16,ht,zz,zz+.035)
 if H0>3:
  local.box(3,.20,W*.64,2.64,H0-.10,-D*.60-.055,-D*.60+.055)
  local.box(2,W*.65,W-.28,2.64,3.20,-D*.45,-D*.45+.32)

 # Structural eaves, individually shaped roofs; no generic repeated cube.
 if lot['roof']=='flat':
  local.box(1,-.15,W+.15,H0,H0+.19,-D-.15,.15)
  for aa,bb,cc,dd in [(-.13,W+.13,-D-.13,-D-.01),(-.13,W+.13,.01,.13),(-.13,-.01,-D-.01,.01),(W+.01,W+.13,-D-.01,.01)]:local.box(1,aa,bb,H0+.19,H0+.36,cc,dd)
 else:
  E=.26;rise=.34*D/2 if lot['roof']=='tile'else .23*D/2;mid=-D/2
  for sign in (-1,1):
   zE=.28 if sign==1 else -D-.28;span=abs(zE-mid);cols=math.ceil((W+2*E)/.265);rows=math.ceil(span/.235)
   for j in range(rows):
    za=zE+(mid-zE)*j/rows;zb=zE+(mid-zE)*(j+1)/rows
    for i in range(cols):
     xa=-E+(W+2*E)*i/cols;xb=-E+(W+2*E)*(i+1)/cols
     prof=[.034,.008,.015,.034]if lot['roof']=='tile'else [.025,.001,.001,.025]
     for k in range(3):
      a=xa+(xb-xa)*k/3;b=xa+(xb-xa)*(k+1)/3;ya=H0+rise*j/rows;yb=H0+rise*(j+1)/rows
      local.quad(5 if lot['roof']=='tile'else 4,(a,ya+prof[k]+.012,za),(b,ya+prof[k+1]+.012,za),(b,yb+prof[k+1],zb),(a,yb+prof[k],zb),[0,1,0])
     # Exposed ceramic row lip face to create real shadows.
     if lot['roof']=='tile':
      ya=H0+rise*j/rows;local.quad(5,(xa,ya+.034,za),(xb,ya+.034,za),(xb,ya+.046,za),(xa,ya+.046,za),[0,0,sign])
   # Model continuous eave soffit/fascia behind the separate gutter.
   local.box(10,-E,W+E,H0-.065,H0+.018,min(0 if sign==1 else -D,zE),max(0 if sign==1 else -D,zE))
   local.box(6,-E,W+E,H0-.075,H0+.048,zE-.024,zE+.024)
   local.pipe(11,(-.27,H0-.04,zE+sign*.055),(W+.27,H0-.04,zE+sign*.055),.042,20)
   xx=.06 if sign==1 else W-.06;local.pipe(11,(xx,H0-.04,zE+sign*.055),(xx,.27,zE+sign*.055),.032,16)
  local.pipe(5 if lot['roof']=='tile'else 4,(-E,H0+rise+.04,mid),(W+E,H0+rise+.04,mid),.072,20)
  for xx in (0,W):
   local.tri(lot['wall'],[(xx,H0,0),(xx,H0+rise,mid),(xx,H0,-D)],want=[-1 if xx==0 else 1,0,0])
 # Original mailbox, entry landing, A/C fan grilles as real components.
 door=next(q for q in lot['front']if q[-1]=='door');da,db=door[0]*W,door[1]*W
 local.box(1,max(.02,da-.08),min(W-.02,db+.08),.02,.12,.015,.28)
 if lot['height']>3 or lot['roof']=='metal':
  # Shallow sloped projecting entry awning over actual doorway.
  y=door[3]+.16;zz=.53 if lot['height']>3 else .36
  a,b=max(.02,da-.12),min(W-.02,db+.12)
  local.quad(4,(a,y+.075,.01),(b,y+.075,.01),(b,y,zz),(a,y,zz),[0,1,0])
  local.quad(10,(a,y+.035,.01),(a,y-.04,zz),(b,y-.04,zz),(b,y+.035,.01),[0,-1,0])
  local.box(6,a,b,y-.045,y+.005,zz-.02,zz+.015)
  for x in (a+.04,b-.04):local.pipe(7,(x,y-.28,.025),(x,y-.045,zz-.05),.012,12)

 local.box(4,W*.35,W*.35+.31,.96,1.17,.007,.10)
 local.box(12,W*.36,W*.35+.3,1.12,1.142,.101,.107)
 if W>4:
  xx=W-.73;local.rounded(11,(xx,.27,.025),(xx+.55,.79,.25),.024)
  for j in range(8):local.box(12,xx+.07,xx+.48,.33+j*.048,.35+j*.048,.252,.258)
 # Convert actual source-relative geometry to world; invert both X and Z for
 # south-facing counterpart to preserve right-handed triangle winding.
 for k,vs in local.data.items():
  for a in vs:
   x,y,z,nx,ny,nz,u,v=a;dst.data[k].append((cx+sgn*(x-W/2),base+y,frontZ+sgn*z,sgn*nx,ny,sgn*nz,u,v))
 return {'id':lot['id'],'bounds':[[x0,low,z0],[x1,base+H0+1.1,z1]],'sourceGroundMinMax':[min(ground),max(ground)],'base':base,'solid':[(x0+x1)/2,(z0+z1)/2,W,D,H0+1.0,base]}
def cook(site,out,cache):
 manifestRaw=(site/'manifest.sha256.json').read_bytes();assert H(manifestRaw)==ROOT;manifest=json.loads(manifestRaw);place=json.loads((site/'imports/placements.json').read_bytes());world=json.loads((site/'world.json').read_bytes());terrain=Terrain(site,manifest,place)
 # Exact source static native AABBs; the original legacy collision list alone
 # missed railway retaining walls. Conservative .30m eave clearance.
 native=gzip.decompress((site/'scene.bin.gz').read_bytes());assert H(native)=='82896e06a00b4c04fbf699acbfcdc110d3df520a1e7d1689a1327e684639e343'
 T=np.frombuffer(native,dtype='<f4').reshape(-1,3,7)[:,:,:3];lo=T.min(1);hi=T.max(1)
 active=np.ones(len(T),bool);active[json.loads((site/'kosen-static-mask.json').read_text())['ids']]=False
 nativeClear=[];catalog=compile_catalog(site,manifest,place)
 for lot in LOTS:
  x0,x1,z0,z1=lot['box'];pad=.30
  top=max(terrain.h(x,z)for x in (x0,x1)for z in(z0,z1))+.12+lot['height']+(.40 if lot['roof']=='flat' else (.34 if lot['roof']=='tile' else .23)*(z1-z0)/2)+.20
  hits=active&(hi[:,0]>=x0-pad)&(lo[:,0]<=x1+pad)&(hi[:,2]>=z0-pad)&(lo[:,2]<=z1+pad)&(hi[:,1]>.18)&(lo[:,1]<top)
  imported=[i['legacyInstanceIndex'] for i in catalog['instances'] if i['model'] not in ('r23-dem-transport-near','r24-native-soil-replacement') and i['bounds'][1][0]>x0-pad and i['bounds'][0][0]<x1+pad and i['bounds'][1][2]>z0-pad and i['bounds'][0][2]<z1+pad and i['bounds'][1][1]>.18 and i['bounds'][0][1]<top]
  nativeClear.append({'id':lot['id'],'obstructingNativeAABBs':int(hits.sum()),'obstructingImportedBounds':imported,'topClearanceY':top});assert not hits.any() and not imported,nativeClear[-1]
 mesh=District();route,length,support=lane(mesh,terrain,world['solids']);plots=[house(mesh,q,terrain,world['solids'])for q in LOTS]
 assert all(clear([q['solid']for q in plots],a,c,.25)for a,b,c in route),'new house blocks road center'
 # Source major tree trunks remain: road samples never cut their actual root centers.
 for o in [place['instances'][111],place['instances'][113]]:
  x,y,z=o['position'];assert min(math.hypot(a-x,c-z)for a,b,c in route)>2.35
 d={'asset':{'version':'2.0','generator':'Yomichi original west lane 2004'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0}],'meshes':[{'primitives':[]}],'materials':[],'buffers':[],'bufferViews':[],'accessors':[],'images':[],'textures':[],'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}]};buf=bytearray();cache.mkdir(parents=True,exist_ok=True)
 def view(data,target=None):
  buf.extend(b'\0'*(-len(buf)%4));j={'buffer':0,'byteOffset':len(buf),'byteLength':len(data)}
  if target:j['target']=target
  i=len(d['bufferViews']);d['bufferViews'].append(j);buf.extend(data);return i
 def acc(a,t):
  a=np.asarray(a,'<f4');i=len(d['accessors']);d['accessors'].append({'bufferView':view(a.tobytes(),34962),'componentType':5126,'count':len(a),'type':t,'min':a.min(0).tolist(),'max':a.max(0).tolist()});return i
 for i,(label,col,r,m,hashes,asset,scale)in enumerate(MATS):
  mat={'name':label,'pbrMetallicRoughness':{'baseColorFactor':[*col,.12 if i==8 else 1],'roughnessFactor':r,'metallicFactor':m}}
  if i==8:mat.update(alphaMode='BLEND',doubleSided=True)
  if i==9:mat['doubleSided']=True
  if hashes:
   for role,h in zip(('diff','nor_gl','arm'),hashes):
    if asset:
     p=cache/f'{asset}-{role}.jpg'
     if not p.exists():
      with urllib.request.urlopen(f'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{asset}/{asset}_{role}_1k.jpg',timeout=60) as f:p.write_bytes(f.read())
    else:p=site/'imports/facade-model-maps'/(h+'.jpg')
    data=p.read_bytes();assert H(data)==h
    im=len(d['images']);d['images'].append({'mimeType':'image/jpeg','bufferView':view(data),'extras':{'yomichiRaster':{'id':h,'refs':{}}}});tx=len(d['textures']);d['textures'].append({'source':im,'sampler':0})
    if role=='diff':mat['pbrMetallicRoughness']['baseColorTexture']={'index':tx}
    if role=='nor_gl':mat['normalTexture']={'index':tx,'scale':.65}
    if role=='arm':mat['pbrMetallicRoughness']['metallicRoughnessTexture']={'index':tx};mat['occlusionTexture']={'index':tx,'strength':.45}
  d['materials'].append(mat)
 counts={}
 for k,vs in sorted(mesh.data.items()):
  a=np.array(vs,'<f4');p=a[:,:3];tri=p.astype(float).reshape(-1,3,3);area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1);assert area.min()>1e-10
  # Exact duplicate faces are removed only if identical geometry and material;
  # no overlapping visible surfaces intentionally added.
  keys=set();keep=[]
  for j,t in enumerate(tri):
   key=tuple(sorted(map(tuple,t)))
   if key not in keys:keys.add(key);keep.append(j)
  a=a.reshape(-1,3,8)[keep].reshape(-1,8);p=a[:,:3];d['meshes'][0]['primitives'].append({'attributes':{'POSITION':acc(p,'VEC3'),'NORMAL':acc(a[:,3:6],'VEC3'),'TEXCOORD_0':acc(a[:,6:],'VEC2')},'material':k,'mode':4});counts[MATS[k][0]]=len(a)//3
 buf.extend(b'\0'*(-len(buf)%4));d['buffers']=[{'byteLength':len(buf)}];j=json.dumps(d,separators=(',',':')).encode();j+=b' '*(-len(j)%4);raw=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(buf))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(buf),b'BIN\0')+buf
 z=gzip.compress(raw,6,mtime=0);out.mkdir(parents=True,exist_ok=True);(out/'west-lane.glb.gz').write_bytes(z)
 report={'schema':'yomichi/west-lane-original/1','sourceManifestSHA256':ROOT,'sourceCollisionSHA256':H((site/'world.json').read_bytes()),'sourceTerrainSHA256':next(q['sourceSha256']for q in place['models']if q['id']=='r24-native-soil-replacement'),'glbSHA256':H(raw),'packedSHA256':H(z),'packedBytes':len(z),'triangles':sum(counts.values()),'materialTriangles':counts,'centerRoute':route,'supportRows':support,'routeLengthM':length,'roadWidthM':3.46,'drainAndShoulderWidthM':.8,'plots':plots,'nativeClearance':nativeClear,'scope':'Original candidate six houses and source-supported asphalt lane. Direct-only, actual route and fresh physical bake required.'}
 (out/'west-lane.json').write_text(json.dumps(report,indent=2)+'\n');print('west',length,report['triangles'],H(raw),len(z))
if __name__=='__main__':
 q=argparse.ArgumentParser();q.add_argument('site',type=Path);q.add_argument('--out',type=Path,required=True);q.add_argument('--cache',type=Path,required=True);a=q.parse_args();cook(a.site,a.out,a.cache)
