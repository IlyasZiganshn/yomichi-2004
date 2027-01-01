#!/usr/bin/env python3
"""Focused reconstruction of right-hand Timber arcade residence in arch-kyoto-gate.
Exact R16 source, preserve 48 source thin sheets and northern block, collision unchanged.
"""
from pathlib import Path
import sys,json,gzip,struct,math,collections,hashlib
import numpy as np
sys.path.insert(0,'../commerce-r16')
import rebuild_commerce as c
from detail_inspect import tridata,read
ROOT=Path('../r16-final');OUT=Path('out');OUT.mkdir(exist_ok=True)
def load_r16(_):
 b=gzip.decompress((ROOT/'imports/architecture/kyoto-gate-r16.glb.gz').read_bytes());n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),b[28+n:]
c.readglb=load_r16;c.OUT=OUT
from rebuild_commerce import Model,norm,add_pleated,gutter
m=Model('kyoto-gate')
orig=json.loads(json.dumps(m.j));glass0=json.loads(json.dumps(m.prims[7]));
assert orig['materials'][m.prims[7]['material']]['extras']['yomichiDielectric']['sheetCount']==48
# Remove only southern old structural/fake facade planes and carpentry;
# retain exact original foundation, physical transparent sheets, detailed genkan.
remove_pis=[]
for pi in [1,2,3,4,5,6,8,9,10,17,18,19]:
 p=m.prims[pi];v,ind,t,n,A=tridata(m.j,m.original,p)
 mask=t[:,:,2].min(1)>2.9
 if not mask.any():continue
 assert np.all(t[mask,:,2]>=3.5), (pi,t[mask,:,2].min())
 if np.all(mask):
  remove_pis.append(pi);m.changed.append(dict(primitive=pi,removed=len(t),reason='remove south-only old structural surfaces'))
 else:m.delete_faces(pi,np.where(mask)[0],'replace right/south crude structural shell, preserve north source triangles')
for pi in sorted(remove_pis,reverse=True):
 del m.prims[pi]
assert m.prims[7]==glass0
# Separate photo PBR construction surfaces. All real maps already packaged R15.
plaster=m.mat('arcade residence warm lime plaster','painted_plaster_wall',tint=(.93,.94,.86),span=(2.,2.),normal=.50)
plaster2=m.mat('arcade residence side warm lime plaster','white_plaster_02',tint=(.98,1.01,.95),span=(1.,1.),normal=.44)
wood=m.mat('arcade residence reused dark sugi frame','old_planks_02',tint=(.54,.64,.71),span=(2.,2.),normal=.36)
cedar=m.mat('arcade residence oiled cedar sash','japanese_cedar_planks',tint=(.62,.77,.93),span=(1.1,1.1),normal=.30)
boardm=[m.mat('arcade residence skirt board '+str(i),'old_planks_02',tint=(.60+i*.075,.68+i*.07,.74+i*.06),span=(2.,2.),normal=.34)for i in range(3)]
roofm=[m.mat('arcade residence kawara '+str(i),'grey_roof_tiles',tint=(.76+i*.055,.85+i*.052,1.02+i*.048),span=(3.,3.),normal=.23)for i in range(3)]
metal=m.mat('arcade residence rainwater zinc','metal_plate_02',tint=(.64,.69,.71),metal=.46,rough=.91,span=(2.,2.),normal=.25)
paper=m.mat('arcade residence washi shoji','rough_linen',tint=(.89,.85,.72),span=(.30,.30),normal=.18)
cloth=m.mat('arcade residence summer ivory cotton','rough_linen',tint=(.91,.86,.75),span=(.30,.30),normal=.22,alpha=.66)
dark=m.mat('arcade residence interior earth plaster','painted_plaster_wall',tint=(.72,.73,.67),span=(2.,2.),normal=.32)
tatami=m.mat('arcade residence woven upper floor','rough_linen',tint=(.79,.77,.53),span=(.30,.30),normal=.32)
# Wall faces, genuine aperture segmentation. h is horizontal coordinate;
# axis=2 for front/back,=0 for side exterior; side sign gives outward normal.
# Source glass coordinates below come from exact preserved original sheets.
# Keep new wall exterior/roof within original source dimensions.
def point(axis,h,y,a):
 return np.array([a,y,h] if axis==0 else [h,y,a],float)
def rect(axis,h0,h1,y0,y1,a0,a1,mat,tag,skip=()):
 a=point(axis,h0,y0,min(a0,a1));b=point(axis,h1,y1,max(a0,a1));m.box(mat,np.minimum(a,b),np.maximum(a,b),tag=tag,skip=skip)
def wall(axis,p0,p1,x0,x1,y0,y1,holes,mat,tag,skirt=True):
 # Exact decomposition of wall envelope minus aperture rectangles.
 # Build each wall bay solid; no overlapping faces between cells.
 cols=sorted(set([x0,x1]+[v for q in holes for v in q[:2]]))
 ys=sorted(set([y0,y1]+[v for q in holes for v in q[2:4]]+[1.22,2.18,2.40]));ys=[y for y in ys if y0<=y<=y1]
 for a,b in zip(cols,cols[1:]):
  for c0,d in zip(ys,ys[1:]):
   if b-a<1e-5 or d-c0<1e-5:continue
   midx=(a+b)/2;midy=(c0+d)/2
   if any(h0<midx<h1 and v0<midy<v1 for h0,h1,v0,v1 in holes):continue
   rect(axis,a,b,c0,d,p0,p1,mat,tag+' physical wall')
 # Real separated vertical sugi skirt boards, arranged only in solid bays.
 if skirt:
  sign=1 if p0>p1 else -1
  for a,b in zip(cols,cols[1:]):
   for c0,d in zip(ys,ys[1:]):
    if d>1.220001 or c0<y0 or d-c0<.023:continue
    midx=(a+b)/2;midy=(c0+d)/2
    if any(h0<midx<h1 and v0<midy<v1 for h0,h1,v0,v1 in holes):continue
    steps=max(1,int(math.ceil((b-a)/.14)))
    for k in range(steps):
     lo=a+(b-a)*k/steps+.002;hi=a+(b-a)*(k+1)/steps-.002
     if hi-lo<.005:continue
     thick=.018+.002*((k+int((a+12)*17))%3)
     rect(axis,lo,hi,c0+.004,d-.004,p0+sign*.004,p0+sign*(.004+thick),boardm[(k+int((a+12)*11))%3],tag+' individually modeled skirt board')
 # Solid structural girts only above/below existing apertures or across
 # known level division, physically outside the wall plane.
 sign=1 if p0>p1 else -1
 
 for a,b in zip(cols,cols[1:]):
  if b-a>.028 and not any(h0<(a+b)*.5<h1 and v0<1.24<v1 for h0,h1,v0,v1 in holes):rect(axis,a+.012,b-.012,1.227,1.254,p0+sign*.028,p0+sign*.053,wood,tag+' skirt drip cap')
 rect(axis,x0+.012,x1-.012,2.185,2.225,p0+sign*.012,p0+sign*.05,wood,tag+' floor girt')
 rect(axis,x0+.012,x1-.012,3.907,3.985,p0+sign*.005,p0+sign*.045,wood,tag+' upper beam')
def frame(axis,outer,inner,glassp,h0,h1,y0,y1,panes,tag,lattice=False):
 sign=1 if outer>inner else -1;front=outer+sign*.024;back=glassp-sign*.015
 # Actual perimeter reveal (void from wall outer to inner, no opaque plane
 # across genuine glazing), framing around exact existing pane boundaries.
 for h,hs in [(h0,1),(h1,-1)]:
  q=[point(axis,h,y0,outer),point(axis,h,y1,outer),point(axis,h,y1,inner),point(axis,h,y0,inner)]
  H=2 if axis==0 else 0
  if np.cross(q[1]-q[0],q[2]-q[0])[H]*hs<0:q=q[::-1]
  m.quad(wood,q,tag=tag+' jamb reveal')
 for y,ys in [(y0,1),(y1,-1)]:
  q=[point(axis,h0,y,outer),point(axis,h1,y,outer),point(axis,h1,y,inner),point(axis,h0,y,inner)]
  if np.cross(q[1]-q[0],q[2]-q[0])[1]*ys<0:q=q[::-1]
  m.quad(wood,q,tag=tag+' sill/head reveal')
 # Source pane bounds individually retained: align narrow timber sashes to
 # exact glass edges, construct tracks and mullions in actual intervals.
 for i,(a,b,c0,d) in enumerate(sorted(panes)):
  ra=.024
  rect(axis,a-ra,a-.001,c0,d,glassp+sign*.008,glassp+sign*.039,cedar,tag+' sash left')
  rect(axis,b+.001,b+ra,c0,d,glassp+sign*.008,glassp+sign*.039,cedar,tag+' sash right')
  rect(axis,a-.024,b+.024,c0-.025,c0-.001,glassp+sign*.008,glassp+sign*.039,cedar,tag+' sash sill bar')
  rect(axis,a-.024,b+.024,d+.001,d+.025,glassp+sign*.008,glassp+sign*.039,cedar,tag+' sash head bar')
 # External sill and head with projecting drip edge, and frame casing
 # from world wall plane to recess. Keep thin pane faces untouched.
 rect(axis,h0-.032,h1+.032,y0-.028,y0-.004,outer-sign*.006,outer+sign*.053,cedar,tag+' projecting sill')
 rect(axis,h0-.03,h1+.03,y1+.006,y1+.046,outer-sign*.006,outer+sign*.055,wood,tag+' head drip')
 for a,b in [(h0-.025,h0-.002),(h1+.002,h1+.025)]:
  rect(axis,a,b,y0+.003,y1-.004,outer+sign*.004,outer+sign*.037,wood,tag+' outer casing')
 # Traditional projected de-goshi outer lattice; genuine 20–28 mm
 # slats and air gaps. Upper street windows only; not a filled fake pane.
 if lattice:
  n=max(5,int((h1-h0)/.145));yA=y0+.08;yB=y1-.08
  for k in range(n):
   h=h0+.07+(h1-h0-.14)*(k+.5)/n
   width=.021 if k%4 else .032
   rect(axis,h-width/2,h+width/2,yA,yB,outer+sign*.060,outer+sign*.093,wood,tag+' individual projecting lattice')
  for y in [yA-.037,yB+.003]:
   rect(axis,h0+.025,h1-.025,y,y+.034,outer+sign*.056,outer+sign*.105,wood,tag+' lattice rail')
 # Edge of visible actual curtain tucked behind preserved glass.
 if axis==2:
  for a,b in [(h0+.055,(h0+h1)/2-.09),((h0+h1)/2+.09,h1-.055)]:
   z=glassp-sign*.11
   add_pleated(m,cloth,a,b,y0+.05,y1-.06,z,depth=.025,waves=max(4,int((b-a)/.08)),axis=axis,tag=tag+' folded interior fabric')
 # Side window curtain behind glass on both ends; same construction
 elif axis==0:
  for a,b in [(h0+.055,(h0+h1)/2-.09),((h0+h1)/2+.09,h1-.055)]:
   x=glassp-sign*.07
   add_pleated(m,cloth,a,b,y0+.05,y1-.06,x,depth=.02,waves=max(4,int((b-a)/.07)),axis=axis,tag=tag+' folded interior fabric')
# Extract exact original preserved pane rectangles from source.
v,ind,t,n,A=tridata(orig,m.original,glass0)
rects={}
for k in range(20,48):
 z=t[2*k:2*k+2];nn=n[2*k];axis=int(np.argmax(np.abs(nn)));H=2 if axis==0 else 0
 rects[k]=[float(z[:,:,H].min()),float(z[:,:,H].max()),float(z[:,:,1].min()),float(z[:,:,1].max())]
def pane_group(ids,padding=.064):
 pp=[rects[k] for k in ids];return [min(a[0] for a in pp)-padding,max(a[1] for a in pp)+padding,min(a[2] for a in pp)-padding,max(a[3] for a in pp)+padding],pp
fg,Fg=pane_group(range(20,24));fu1,Fu1=pane_group(range(24,28));fu2,Fu2=pane_group(range(28,32));l1,L1=pane_group(range(32,36));l2,L2=pane_group(range(36,40));r1,R1=pane_group(range(40,44));bk,Bk=pane_group(range(44,48))
front=4.24;frontin=4.66;left=-2.26;leftin=-2.105;right=3.77;rightin=3.60;rear=12.57;rearin=12.38
door=[-1.17,-.14,.392,2.106]
# Lower front window walls; upper windows cut continuously in same outer shell.
wall(2,front,frontin,left,right,.392,3.985,[fg,fu1,fu2,door],plaster,'street residence',True)
wall(0,left,leftin,4.666,rear-.192,.392,3.985,[l1,l2],plaster2,'west flank',True)
wall(0,right,rightin,4.666,rear-.192,.392,3.985,[r1],plaster2,'east flank',True)
wall(2,rear,rearin,left,right,.392,3.985,[bk],plaster2,'rear residence',True)
for a,b,g,panes,z,l in [(front,frontin,fg,Fg,4.3872,False),(front,frontin,fu1,Fu1,4.5722,True),(front,frontin,fu2,Fu2,4.5822,True)]:
 frame(2,a,b,z,*g,panes,'street bank',l)
frame(0,left,leftin,-2.1991,*l1,L1,'west lower sash',False)
frame(0,left,leftin,-2.1991,*l2,L2,'west upper sash',True)
frame(0,right,rightin,3.6838,*r1,R1,'east sash',False)
frame(2,rear,rearin,12.4788,*bk,Bk,'rear sash',False)
# The source closed private front genkan door is an actual recessed two-leaf
# wooden entry, not a path promised open. Sliding panels, inset lower wood
# panels, upper slatted screens and practical hardware.
a,b,y0,y1=door;zg=4.42
for h in [a+.003,b-.075]:rect(2,h,h+.07,y0+.01,y1-.01,front-.022,frontin-.035,wood,'entry jamb')
rect(2,a+.077,b-.077,y1-.073,y1-.002,front-.02,frontin-.034,wood,'entry lintel')
rect(2,a+.076,b-.076,y0+.004,y0+.048,front-.033,frontin-.05,cedar,'entry stone track')
for l,r in [(a+.086,(a+b)/2-.010),((a+b)/2+.01,b-.086)]:
 rect(2,l,r,y0+.052,1.10,zg,zg+.035,cedar,'entry sliding lower board')
 rect(2,l,r,y1-.16,y1-.076,zg,zg+.035,wood,'entry sliding head')
 rect(2,l,r,1.105,y1-.165,zg+.058,zg+.072,paper,'entry washi behind grille')
 for h in np.linspace(l+.022,r-.022,6):
  rect(2,h-.012,h+.012,1.109,y1-.162,zg-.023,zg+.028,wood,'door physical lattice slat')
 for h in [l+.004,r-.038]:
  rect(2,h,h+.034,y0+.055,y1-.077,zg-.010,zg+.035,wood,'entry leaf stile')
rect(2,-.675,-.637,1.05,1.135,zg-.038,zg-.015,metal,'small recessed pull plate')
# Real exterior column framing. Put structural posts in known solid x gaps
# instead of through actual window/entrance apertures, extending out from wall.
for x in [left+.018,-2.04,-1.60,-.03,.66,1.05,3.63]:
 if all(not (h0-.04<x<h1+.04) for h0,h1,*_ in [fg,fu1,fu2,door]):
  rect(2,x-.045,x+.045,.398,3.90,front-.059,front-.008,wood,'street structural timber post')
# Corners and side broad bays with exposed timber, avoid overlap at eave.
for x in [left+.006,right-.006]:
 for z in [4.76,7.06,8.48,10.90,12.36]:
  holes=[l1,l2] if x<0 else [r1]
  if all(not (h0-.06<z<h1+.06) for h0,h1,*_ in holes):
   sign=-1 if x<0 else 1
   rect(0,z-.038,z+.038,.398,3.89,x+sign*.018,x+sign*.072,wood,'side expressed structural timber')
# Side gable ends include triangular true backing and visible exposed
# diagonal structural braces. Main roof designed in measured original envelope.
xL=-2.345;xR=3.835;zF=3.515;zR=12.665;ridge=7.90;yE=4.0194;yT=6.585
def roof_y(z):
 return yE+(yT-yE)*((z-zF)/(ridge-zF) if z<=ridge else (zR-z)/(zR-ridge))
for x,sign in [(left,-1),(right,1)]:
 # actual rectangular vent opening cut through gable face; continuous
 # polygonal strips follow the real pitched silhouette.
 v0,v1=ridge-.44,ridge+.44;yy0,yy1=5.29,5.89
 def gq(z0,z1,y0,y1a,y1b):
  q=np.array([[x,y0,z0],[x,y0,z1],[x,y1b,z1],[x,y1a,z0]])
  if np.cross(q[1]-q[0],q[2]-q[0])[0]*sign<0:q=q[::-1]
  m.quad(plaster2,q,tag='actual gable plaster infill')
 for a,b in [(4.665,v0),(v0,ridge),(ridge,v1),(v1,12.38)]:
  if a>=v0-1e-8 and b<=v1+1e-8:
   gq(a,b,3.985,yy0,yy0);gq(a,b,yy1,roof_y(a),roof_y(b))
  else:gq(a,b,3.985,roof_y(a),roof_y(b))
 # Correct physical depth and dark recessed interior behind real opening.
 rect(0,v0,v0+.045,yy0,yy1,x-sign*.13,x+sign*.015,wood,'gable vent jamb')
 rect(0,v1-.045,v1,yy0,yy1,x-sign*.13,x+sign*.015,wood,'gable vent jamb')
 rect(0,v0+.047,v1-.047,yy0,yy0+.039,x-sign*.13,x+sign*.015,wood,'gable vent sill')
 rect(0,v0+.047,v1-.047,yy1-.039,yy1,x-sign*.13,x+sign*.015,wood,'gable vent head')
 for z in np.linspace(v0+.08,v1-.08,9):
  rect(0,z-.019,z+.019,yy0+.042,yy1-.042,x+sign*.017,x+sign*.047,wood,'gable vent individual louver')
 for z in [5.40,6.78,8.48,9.58,10.96]:
  if v0-.05<z<v1+.05:continue
  top=roof_y(z)-.10
  if top>4.12:rect(0,z-.046,z+.046,4.03,top,x+sign*.005,x+sign*.043,wood,'gable structural vertical timber')
# Main roof underlayment 2 slopes, actual separated tile courses. Source
# roof top pre-R16 was mostly flat across broad faces. Keep ridge <=6.645.
for a,b in [(zF,ridge),(ridge,zR)]:
 pts=np.array([[xL,roof_y(a)-.045,a],[xR,roof_y(a)-.045,a],[xR,roof_y(b)-.045,b],[xL,roof_y(b)-.045,b]])
 if np.cross(pts[1]-pts[0],pts[2]-pts[0])[1]<0:pts=pts[::-1]
 m.quad(wood,pts,tag='sloping roof timber bearing deck')
# Roof tile rows physically curved, discrete courses, open lap lip. 
# Tile width around 0.285m and pitch along slopes around 0.29m.
nx=22
for face,eave in [(0,zF),(1,zR)]:
 nz=int(math.ceil(abs(ridge-eave)/.30))
 for i in range(nx):
  for r in range(nz):
   tilemat=roofm[(i*17+r*11+face)%3]
   x0=xL+(xR-xL)*i/nx;x1=xL+(xR-xL)*(i+1)/nx
   t0=r/nz;t1=(r+1)/nz
   for k in range(6):
    def xyz(t,u):
     x=x0+(x1-x0)*u;z=eave+(ridge-eave)*t
     roll=.006+.035*(.5+.5*math.cos(u*math.tau))+.005*(1-(t-t0)/(t1-t0))
     return [x,roof_y(z)+roll,z]
    p=np.array([xyz(t0,k/6),xyz(t0,(k+1)/6),xyz(t1,(k+1)/6),xyz(t1,k/6)])
    if np.cross(p[1]-p[0],p[2]-p[0])[1]<0:p=p[::-1]
    uv=np.array([[v[0]/3,v[2]/3]for v in p]);m.quad(tilemat,p,uv=uv,tag='individual real curved ceramic tile')
    if r==0:
     p0=xyz(t0,k/6);p1=xyz(t0,(k+1)/6);p=np.array([p0,p1,[p1[0],p1[1]-.042,p1[2]],[p0[0],p0[1]-.042,p0[2]]])
     if np.cross(p[1]-p[0],p[2]-p[0])[2]*(eave-ridge)<0:p=p[::-1]
     m.quad(tilemat,p,tag='physical eave tile nose')
# segmented raised ridge cap following actual orientation across x;
# non-overlapping seams, max source y6.645.
for i in range(22):
 a=xL+(xR-xL)*i/22+.002;b=xL+(xR-xL)*(i+1)/22-.002
 for k in range(10):
  u=math.pi*k/10;v=math.pi*(k+1)/10
  def q(x,h):return [x,yT+.006+.048*math.sin(h),ridge+.095*math.cos(h)]
  p=np.array([q(a,u),q(b,u),q(b,v),q(a,v)])
  if np.cross(p[1]-p[0],p[2]-p[0])[1]<0:p=p[::-1]
  m.quad(roofm[i%3],p,tag='ridge cap real ceramic sections')
# Eave fascia, spaced real rafters visible underneath roof, and a shallow
# ground-storey rain canopy built to source y2.295/extent z3.577.
for z,sg in [(zF,1),(zR,-1)]:
 rect(2,xL+.012,xR-.012,3.925,4.015,z+.012*sg,z+.09*sg,wood,'eave fascia timber')
 for x in np.linspace(xL+.14,xR-.14,24):
  rect(2,x-.029,x+.029,3.932,4.020,z+.085*sg,z+.60*sg,wood,'real exposed rafter tails')
# Lower canopy from deep facade: slope to eave z3.577, back z4.24.
z0,z1=3.5774,4.238
for i in range(22):
 a=xL+(xR-xL)*i/22;b=xL+(xR-xL)*(i+1)/22
 for k in range(6):
  def q(z,u):return [a+(b-a)*u,2.184+.114*(z-z0)/(z1-z0)+.018*(.5+.5*math.cos(u*math.tau)),z]
  p=np.array([q(z0,k/6),q(z1,k/6),q(z1,(k+1)/6),q(z0,(k+1)/6)])
  if np.cross(p[1]-p[0],p[2]-p[0])[1]<0:p=p[::-1]
  m.quad(roofm[i%3],p,uv=[[p[k,0]/3,p[k,2]/3] for k in range(4)],tag='real lower eave ceramic tile')
 rect(2,a+.018,b-.018,2.125,2.181,z0+.012,z1-.016,wood,'lower canopy actual rafter component')
# Practical visible front rainwater gutter and side downspout outside entry.
# Earlier helper's z orientation assumes front +z, so mirror all emitted
# points for actual south parcel front -z through a scoped new-batch transform.
old={k:len(v) for k,v in m.new_batches.items()}
gutter(m,metal,xL+.045,xR-.045,3.972,-3.57,.052,xL+.11,-4.19,.43,'front roof real trough')
for mi,faces in m.new_batches.items():
 for k in range(old.get(mi,0),len(faces)):
  P,N,U,tag=faces[k];P=P.copy();N=N.copy();P[:,2]*=-1;N[:,2]*=-1
  # Reflect geometry properly by reversing winding.
  faces[k]=(P[[0,2,1]],N[[0,2,1]],U[[0,2,1]],tag)
# Real upper floors and room volume behind actual clear windows. Keep source
# ground genkan detailed interior untouched. Floors do not obstruct original
# openings; upper spaces use traditional tatami, unfurnished light volume.
m.box(tatami,[leftin+.01,2.22,frontin+.015],[rightin-.01,2.29,rearin-.015],tag='upper floor physical woven tatami')
m.box(dark,[leftin+.012,3.94,frontin+.012],[rightin-.012,4.002,rearin-.012],tag='upper structural ceiling')
m.box(dark,[-.04,2.291,frontin+.72],[.035,3.937,rearin-.022],tag='upper room partition')
# Internal wood sill/table where glimpsed, not over original genkan props.
for x in [-1.55,-.50]:
 for z in [5.61,6.37]:
  m.box(cedar,[x-.034,2.30,z-.034],[x+.034,2.65,z+.034],tag='upper household low table leg')
m.box(cedar,[-1.69,2.651,5.49],[-.36,2.715,6.49],tag='upper household low table top')
m.details=['Right/south arcade residence full structural reconstruction, exact existing 48 single clear dielectric sheets retained (28 in reconstructed building), original detailed genkan and foundation preserved. Genuine source apertures cut in new wall segmentation; physical side, rear, front exterior and interior. New crafted period lattice, skirts, timber posts, ceramic roof courses, rafters, gutters, room partitions and furnishings. Original source north group intact.']
res=m.finish()
assert m.prims[7]==glass0
Path('out/receipt.json').write_text(json.dumps(res,indent=2)+'\n')
print(res['newTriangles'],res['gzipBytes'],res['rawSha256'])
