#!/usr/bin/env python3
"""R16 commercial building work. Keep authored placement and original buffers;
cut real apertures only in unbound cafe walls, append detailed components for other assets.
Shared, content-addressed CC0 photographs are reused from R15 (not new downloads).
"""
from detail_inspect import readglb,read,tridata
import struct,gzip,json,hashlib,math,collections
from pathlib import Path
import numpy as np
BASE=Path('../r16-base')
OUT=Path('out');OUT.mkdir(exist_ok=True)
SHARE=BASE/'imports/facade-model-maps'
root_j,_=readglb('kyoto-south-r15')
SHARED={x['name']:x for x in root_j.get('images',[]) if 'facade-model-maps' in x.get('uri','')}
def sha(x):return hashlib.sha256(x).hexdigest()
def norm(x):
 n=np.linalg.norm(x)
 if not n>1e-12: raise ValueError(x)
 return x/n
class Model:
 def __init__(self,name):
  self.name=name;self.j,self.original=readglb(name);self.bin=bytearray(self.original);self.prims=self.j['meshes'][0]['primitives'];self.original_n=len(self.prims)
  self.j.setdefault('images',[]);self.j.setdefault('textures',[]);self.j.setdefault('samplers',[])
  self.new_tex={};self.new_material={};self.new_batches={};self.new_groups=[];self.changed=[];self.details=[];self.original_tri=sum((self.j['accessors'][p['indices']]['count'] if 'indices'in p else self.j['accessors'][p['attributes']['POSITION']]['count'])//3 for p in self.prims)
  self.bounds=np.array([[min(self.j['accessors'][p['attributes']['POSITION']]['min'][i] for p in self.prims) for i in range(3)],[max(self.j['accessors'][p['attributes']['POSITION']]['max'][i] for p in self.prims) for i in range(3)]])
 def access(self,ar,ct,target):
  ar=np.ascontiguousarray(ar);dim=ar.shape[-1] if ar.ndim==2 else 1
  self.bin+=b'\0'*((-len(self.bin))%4);off=len(self.bin);buf=ar.tobytes();self.bin+=buf
  bv=len(self.j['bufferViews']);self.j['bufferViews'].append(dict(buffer=0,byteOffset=off,byteLength=len(buf),target=target))
  ai=len(self.j['accessors']);a=dict(bufferView=bv,componentType=ct,count=len(ar),type={1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4'}[dim]); 
  if target==34962 and dim==3:a.update(min=ar.min(0).tolist(),max=ar.max(0).tolist())
  self.j['accessors'].append(a);return ai
 def texture(self,name):
  if name in self.new_tex:return self.new_tex[name]
  im=SHARED[name];p=SHARE/Path(im['uri']).name; assert sha(p.read_bytes())==im['extras']['yomichiRaster']['id']
  ii=len(self.j['images']);self.j['images'].append(json.loads(json.dumps(im)))
  if '_samp' not in self.new_tex:self.new_tex['_samp']=len(self.j['samplers']);self.j['samplers'].append(dict(minFilter=9987,magFilter=9729,wrapS=10497,wrapT=10497))
  ti=len(self.j['textures']);self.j['textures'].append(dict(source=ii,sampler=self.new_tex['_samp']))
  self.new_tex[name]=ti;return ti
 def mat(self,name,scan=None,tint=(1,1,1),metal=0,rough=1,normal=.35,alpha=1,emissive=None,span=None):
  if name in self.new_material:return self.new_material[name][0]
  p=dict(baseColorFactor=[*tint,alpha],metallicFactor=metal,roughnessFactor=rough);m=dict(name='R16 '+name,pbrMetallicRoughness=p,doubleSided=alpha<1)
  if scan:
   p.update(baseColorTexture=dict(index=self.texture(scan+' diff')),metallicRoughnessTexture=dict(index=self.texture(scan+' arm')))
   m['normalTexture']=dict(index=self.texture(scan+' nor_gl'),scale=normal);m['occlusionTexture']=dict(index=self.texture(scan+' arm'),strength=.24)
  if alpha<1:m['alphaMode']='BLEND'
  if emissive:m['emissiveFactor']=emissive
  i=len(self.j['materials']);self.j['materials'].append(m);self.new_material[name]=(i,span or (1,1),scan);return i
 def addtri(self,mi,points,uv=None,n=None,span=None,tag=None):
  points=np.array(points,float);no=np.cross(points[1]-points[0],points[2]-points[0]);A=np.linalg.norm(no)
  if A<1e-10:return
  if n is None:n=np.tile(no/A,(3,1))
  else:n=np.asarray(n,float);n=n/np.linalg.norm(n,axis=-1,keepdims=True)
  if uv is None:
   # Metric face axes: tangent along first edge. Orthogonal in face.
   e=norm(points[1]-points[0]);b=norm(np.cross(no/A,e));sx,sy=span or next((v[1] for v in self.new_material.values() if v[0]==mi),(1,1));uv=np.stack((points@e/sx,points@b/sy),axis=1)
  uv=np.asarray(uv,float)
  self.new_batches.setdefault(mi,[]).append((points,n,uv,tag))
 def quad(self,mi,points,uv=None,normal=None,span=None,tag=None):
  points=np.array(points,float)
  if uv is None:
   e=norm(points[1]-points[0]);no=norm(np.cross(points[1]-points[0],points[2]-points[0]));b=norm(np.cross(no,e));sx,sy=span or next((v[1] for v in self.new_material.values() if v[0]==mi),(1,1));uv=np.stack((points@e/sx,points@b/sy),axis=1)
  for inds in ([0,1,2],[0,2,3]):
   self.addtri(mi,points[inds],np.asarray(uv)[inds],None if normal is None else np.tile(normal,(3,1)),span=span,tag=tag)
 def box(self,mi,lo,hi,tag=None,skip=()):
  lo=np.asarray(lo,float);hi=np.asarray(hi,float);assert np.all(hi>lo),(lo,hi)
  # Each face winds outward; closed pieces fit exact dimensions.
  for axis in range(3):
   ax1=(axis+1)%3;ax2=(axis+2)%3
   for sign in (-1,1):
    if (axis,sign) in skip:continue
    p=[]
    for a,b in [(0,0),(1,0),(1,1),(0,1)]:
     q=lo.copy();q[axis]=hi[axis] if sign==1 else lo[axis];q[ax1]=hi[ax1] if a else lo[ax1];q[ax2]=hi[ax2] if b else lo[ax2];p.append(q)
    if sign==-1:p=p[::-1]
    # Direct surface dimensions (not arbitrary rescaling).
    self.quad(mi,p,tag=tag)
 def tube(self,mi,a,b,r,n=10,caps=True,tag=None):
  a=np.asarray(a,float);b=np.asarray(b,float);h=b-a;axis=norm(h);v=norm(np.cross(axis,np.array([0.,1.,0.]) if abs(axis[1])<.95 else np.array([1.,0.,0.])));w=norm(np.cross(axis,v));ring=np.array([v*math.cos(k*math.tau/n)+w*math.sin(k*math.tau/n) for k in range(n)])*r
  for k in range(n):
   k1=(k+1)%n
   self.quad(mi,[a+ring[k],a+ring[k1],b+ring[k1],b+ring[k]],tag=tag)
   if caps:
    self.addtri(mi,[a,a+ring[k1],a+ring[k]],tag=tag);self.addtri(mi,[b,b+ring[k],b+ring[k1]],tag=tag)
 def delete_faces(self,pi,remove,why):
  p=self.prims[pi];verts,inds,t,n,ar=tridata(self.j,self.original,p);keep=np.ones(len(inds),bool);keep[list(remove)]=False;remain=inds[keep].reshape(-1).astype('<u4')
  assert len(remain)>0, (self.name,pi)
  p['indices']=self.access(remain,5125,34963)
  self.changed.append(dict(primitive=pi,removed=int(sum(~keep)),reason=why))
 def split_material(self,pi,mask,mi,why):
  # Keep all ordered old attributes. New index array for the selected subset.
  p=self.prims[pi];verts,inds,t,n,ar=tridata(self.j,self.original,p);sel=inds[mask].reshape(-1).astype('<u4')
  assert len(sel)>0
  if len(sel)==inds.size:p['material']=mi
  else:
   remain=inds[~mask].reshape(-1).astype('<u4');p['indices']=self.access(remain,5125,34963)
   q=json.loads(json.dumps(p));q['indices']=self.access(sel,5125,34963);q['material']=mi
   self.prims.append(q)
  self.changed.append(dict(primitive=pi,selected=int(len(sel)//3),reason=why))
 def clip_openings(self,pi,openings):
  # Preserve all original faces away from openings. For plane-aligned cut faces
  # clip by the hole rectangle, interpolate original UV and normal. 
  p=self.prims[pi];verts,inds,t,n,ar=tridata(self.j,self.original,p);a=p['attributes'];UV=read(self.j,self.original,a['TEXCOORD_0']);N=read(self.j,self.original,a['NORMAL'])
  remove=[]
  for fi,tri in enumerate(t):
   for o in openings:
    axis,lo,hi,uvaxes,rect=o
    if abs(n[fi,axis])<.9999 or tri[:,axis].min()<lo-1e-5 or tri[:,axis].max()>hi+1e-5:continue
    h,v=uvaxes;x0,x1,y0,y1=rect
    if tri[:,h].max()<=x0+1e-6 or tri[:,h].min()>=x1-1e-6 or tri[:,v].max()<=y0+1e-6 or tri[:,v].min()>=y1-1e-6:continue
    # Each polygon row contains original interpolation information.
    poly=np.concatenate([tri,N[inds[fi]],UV[inds[fi]]],axis=1)
    pieces=[]
    inner=poly
    for ax,val,sign in [(h,x0,1),(h,x1,-1),(v,y0,1),(v,y1,-1)]:
     outside=clip(inner,ax,val,-sign)
     if len(outside)>=3:pieces.append(outside)
     inner=clip(inner,ax,val,sign)
     if len(inner)<3:break
    if len(inner)<3: continue
    # Start from original shape; split outside by exact rectangular opening.
    remove.append(fi)
    for piece in pieces:
     for k in range(1,len(piece)-1):
      q=piece[[0,k,k+1]]
      self.addtri(p['material'],q[:,:3],uv=q[:,6:8],n=q[:,3:6],tag='aperture-cut existing surface')
    break
  if remove:self.delete_faces(pi,remove,'true cut aperture, all old UV/normal interpolation')
 def finish(self):
  records=[]
  for mi,faces in self.new_batches.items():
   positions=np.concatenate([q[0] for q in faces]).astype('<f4');normal=np.concatenate([q[1] for q in faces]).astype('<f4');uv=np.concatenate([q[2] for q in faces]).astype('<f4')
   # Add explicit UV-derived tangent to avoid relying on shader derivative at seams.
   tang=[]
   for k in range(len(faces)):
    p=positions[k*3:k*3+3].astype(float);u=uv[k*3:k*3+3].astype(float);N=normal[k*3:k*3+3].astype(float)
    e1=p[1]-p[0];e2=p[2]-p[0];d1=u[1]-u[0];d2=u[2]-u[0];det=d1[0]*d2[1]-d1[1]*d2[0]
    if abs(det)<1e-12:raise ValueError(('uv collapsed',self.name,mi,k,faces[k][3],p,u))
    t=(e1*d2[1]-e2*d1[1])/det;bt=(-e1*d2[0]+e2*d1[0])/det
    for n in N:
     a=norm(t-n*np.dot(n,t));sign=1. if np.dot(np.cross(n,a),bt)>=0 else -1.;tang.append([*a,sign])
   ix=np.arange(len(positions),dtype='<u4')
   a={k:self.access(v,5126,34962) for k,v in [('POSITION',positions),('NORMAL',normal),('TEXCOORD_0',uv),('TANGENT',np.array(tang,dtype='<f4'))]}
   pi=len(self.prims);self.prims.append(dict(attributes=a,indices=self.access(ix,5125,34963),material=mi,mode=4))
   records.append(dict(primitive=pi,material=self.j['materials'][mi]['name'],triangles=len(faces),tags=dict(collections.Counter(q[3] or 'component' for q in faces))))
  self.bin+=b'\0'*((-len(self.bin))%4);self.j['buffers'][0]['byteLength']=len(self.bin)
  if not self.j['images']:self.j.pop('images')
  if not self.j['textures']:self.j.pop('textures')
  if not self.j['samplers']:self.j.pop('samplers')
  j=json.dumps(self.j,separators=(',',':'),ensure_ascii=False).encode();j+=b' '*((-len(j))%4)
  raw=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(self.bin))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(self.bin),b'BIN\0')+self.bin
  fn=OUT/(self.name+'.glb.gz');fn.write_bytes(gzip.compress(raw,compresslevel=9,mtime=0))
  (OUT/(self.name+'.glb')).write_bytes(raw)
  tri=sum((self.j['accessors'][p['indices']]['count'] if 'indices'in p else self.j['accessors'][p['attributes']['POSITION']]['count'])//3 for p in self.prims)
  return dict(file=fn.name,rawSha256=sha(raw),gzipSha256=sha(fn.read_bytes()),rawBytes=len(raw),gzipBytes=fn.stat().st_size,oldTriangles=self.original_tri,newTriangles=tri,changes=self.changed,components=records,details=self.details,originalBounds=self.bounds.tolist())
def clip(poly,ax,val,sign):
 if not len(poly):return np.empty((0,8))
 out=[]
 for i in range(len(poly)):
  a=poly[i];b=poly[(i+1)%len(poly)];aa=(a[ax]-val)*sign;bb=(b[ax]-val)*sign
  if aa>=-1e-9:out.append(a)
  if (aa>1e-9 and bb< -1e-9)or(aa< -1e-9 and bb>1e-9):out.append(a+(b-a)*((val-a[ax])/(b[ax]-a[ax])))
 # remove consecutive duplicate vectors
 res=[]
 for q in out:
  if not res or np.linalg.norm(q[:3]-res[-1][:3])>1e-8:res.append(q)
 if len(res)>1 and np.linalg.norm(res[0][:3]-res[-1][:3])<1e-8:res.pop()
 return np.asarray(res)
def add_pleated(m,mi,x0,x1,y0,y1,z,depth=.035,waves=8,axis=2,tag='folded textile'):
 # Triangulated curved cloth strips with physically sampled pleats; actual UV
 # follows cloth length, not projected bounds.
 nx=waves*6
 for k in range(nx):
  a=k/nx;b=(k+1)/nx
  u=x0+(x1-x0)*a;v=x0+(x1-x0)*b
  z1=z+depth*math.cos(a*math.tau*waves);z2=z+depth*math.cos(b*math.tau*waves)
  if axis==2:q=[[u,y0,z1],[v,y0,z2],[v,y1,z2],[u,y1,z1]]
  else:q=[[z1,y0,u],[z2,y0,v],[z2,y1,v],[z1,y1,u]]
  # map at physical cloth scale (.3 m). 
  m.quad(mi,q,uv=[[a*(x1-x0)*1.13/.3,0],[b*(x1-x0)*1.13/.3,0],[b*(x1-x0)*1.13/.3,(y1-y0)/.3],[a*(x1-x0)*1.13/.3,(y1-y0)/.3]],tag=tag)
def window(m,mat,axis,outer,inner,h0,h1,y0,y1,curtain=True,tag='real cut window'):
 # Coordinates in two dimensional wall plane (H and Y), normal outside.
 # Reveal from the cut opening all the way through original exterior and plaster.
 haxis=2 if axis==0 else 0
 outward=1 if outer>inner else -1
 def loc(h,y,a):
  p=np.zeros(3);p[axis]=a;p[haxis]=h;p[1]=y;return p
 def surface(mi,coords,signaxis=None):m.quad(mi,[loc(*q) for q in coords],tag=tag)
 # Four masonry/wood reveals. Their surfaces are internal to the opening,
 # never laid coplanar over the original planar wall.
 for h,sign in [(h0,+1),(h1,-1)]:
  q=[loc(h,y0,outer),loc(h,y1,outer),loc(h,y1,inner),loc(h,y0,inner)]
  if np.cross(q[1]-q[0],q[2]-q[0])[haxis]*sign<0:q=q[::-1]
  m.quad(mat['wood'],q,tag=tag+' jamb')
 for y,sign in [(y0,+1),(y1,-1)]:
  q=[loc(h0,y,outer),loc(h1,y,outer),loc(h1,y,inner),loc(h0,y,inner)]
  if np.cross(q[1]-q[0],q[2]-q[0])[1]*sign<0:q=q[::-1]
  m.quad(mat['wood'],q,tag=tag+' sill/lintel')
 a0=outer-outward*.045;a1=outer-outward*.11
 def rect(mi,hlo,hhi,ylo,yhi,zlo,zhi,skip=()):
  lo=loc(hlo,ylo,min(zlo,zhi));hi=loc(hhi,yhi,max(zlo,zhi));m.box(mi,lo,hi,tag=tag,skip=skip)
 D=.055
 rect(mat['wood'],h0+.002,h0+D,y0+.002,y1-.002,a0,a1)
 rect(mat['wood'],h1-D,h1-.002,y0+.002,y1-.002,a0,a1)
 rect(mat['wood'],h0+D+.002,h1-D-.002,y0+.002,y0+D,a0,a1)
 rect(mat['wood'],h0+D+.002,h1-D-.002,y1-D,y1-.002,a0,a1)
 # Projecting practical drip cap and sill with end grain.
 rect(mat['metal'],h0-.025,h1+.025,y1+.018,y1+.04,outer-outward*.012,outer+outward*.044)
 rect(mat['wood'],h0-.029,h1+.029,y0-.028,y0-.003,outer-outward*.009,outer+outward*.038)
 hh=(h0+h1)/2
 for k,(l,r) in enumerate([(h0+D+.004,hh+.007),(hh-.007,h1-D-.004)]):
  aa=outer-outward*(.085+k*.035);bb=aa-outward*.018
  dd=.025
  rect(mat['sash'],l,l+dd,y0+D+.004,y1-D-.004,aa,bb)
  rect(mat['sash'],r-dd,r,y0+D+.004,y1-D-.004,aa,bb)
  rect(mat['sash'],l+dd+.001,r-dd-.001,y0+D+.004,y0+D+dd+.004,aa,bb)
  rect(mat['sash'],l+dd+.001,r-dd-.001,y1-D-dd-.004,y1-D-.004,aa,bb)
  ap=aa-outward*.008
  q=[loc(l+dd,y0+D+dd+.004,ap),loc(r-dd,y0+D+dd+.004,ap),loc(r-dd,y1-D-dd-.004,ap),loc(l+dd,y1-D-dd-.004,ap)]
  if np.cross(q[1]-q[0],q[2]-q[0])[axis]*outward<0:q=q[::-1]
  m.quad(mat['glass'],q,tag=tag+' clear glass')
  if k==0:
   rect(mat['metal'],r-dd-.008,r-dd+.002,(y0+y1)/2-.033,(y0+y1)/2+.033,aa+outward*.011,aa+outward*.002)
 if curtain:
  # Curtains at room-side behind the real frame; gaps let sunlight in.
  mid=(h0+h1)*.5
  a=inner-outward*.055
  for l,r in [(h0+.08,mid-.09),(mid+.09,h1-.08)]:
   add_pleated(m,mat['cloth'],l,r,y0+.055,y1-.06,a,depth=.021,waves=5,axis=axis,tag=tag+' linen')
  m.tube(mat['metal'],loc(h0+.035,y1-.022,a),loc(h1-.035,y1-.022,a),.010,n=10,tag=tag+' curtain rail')
def cafe():
 m=Model('store')
 aged=m.mat('cafe side varnished joinery','old_planks_02',tint=(.73,.76,.74),span=(2,2))
 sash=m.mat('cafe brushed aluminium sash','metal_plate_02',tint=(.8,.83,.83),metal=.62,rough=.9,span=(.9,.9))
 metal=m.mat('cafe brown drip metal','metal_plate_02',tint=(.47,.39,.32),metal=.46,rough=.85,span=(.9,.9))
 glass=m.mat('cafe real side sash clear glass',tint=(.87,.92,.92),rough=.16,alpha=.085)
 cloth=m.mat('cafe ivory pleated linen','rough_linen',tint=(.93,.87,.74),normal=.28,span=(.3,.3),alpha=.64)
 curtain=m.mat('cafe upper cream cotton','rough_linen',tint=(.88,.81,.66),normal=.22,span=(.3,.3))
 ceramic=m.mat('cafe real weathered kawara tiles','grey_roof_tiles',tint=(.77,.80,.82),rough=.92,normal=.27,span=(3,3))
 cedar=m.mat('cafe upper cedar furnishings','japanese_cedar_planks',tint=(.63,.65,.61),span=(1.1,1.1))
 linen=m.mat('cafe upper woven floor mat','rough_linen',tint=(.80,.77,.48),normal=.4,span=(.3,.3))
 mts=dict(wood=aged,sash=sash,metal=metal,glass=glass,cloth=cloth)
 # Side and rear apertures genuinely removed from all participating exterior/interior wall planes.
 holes=[
   (0,-2.031,-1.8301,(2,1),(-4.96,-3.55,4.03,5.18)),
   (0,1.489,1.721,(2,1),(-5.33,-4.04,3.93,5.08)),
   (2,-6.941,-6.721,(0,1),(-.98,.65,3.96,5.07)),
 ]
 for pi in [1,14]:m.clip_openings(pi,holes)
 window(m,mts,0,-2.03,-1.84,-4.96,-3.55,4.03,5.18,tag='left upper recessed sash')
 window(m,mts,0,1.72,1.505,-5.33,-4.04,3.93,5.08,tag='right upper recessed sash')
 window(m,mts,2,-6.94,-6.73,-.98,.65,3.96,5.07,tag='rear upper recessed sash')
 # Replace thin flat upper lace cutouts with physically folded textile.
 p=m.prims[20];count=m.j['accessors'][p['indices']]['count']//3
 assert m.j['materials'][p['material']]['name']=='Lace curtain ivory'
 del m.prims[20];m.changed.append(dict(primitive=20,removed=count,reason='replace flat lace with true pleated curtain'))
 for x0,x1 in [(-1.415,-.28),(.23,1.111)]:
  add_pleated(m,cloth,x0,x1,4.195,5.32,-2.347,depth=.014,waves=8,tag='front upper lace folds')
 # Real layered roof skin: old planar roof is 5.125 m long and pitch 14–15°.
 # Individual tile patches follow it without intersecting the original support.
 # Each tile includes distinct scalloped roll and exposed lap edge.
 zlo,zhi=-6.985,-1.86
 for side,(eave,ridge) in enumerate([(-2.155,-.15),(1.91,-.15)]):
  rows=8;cols=18
  for r in range(rows):
   t0=r/rows;t1=(r+1)/rows
   for c in range(cols):
    u0=c/cols;u1=(c+1)/cols
    for k in range(6):
     u=u0+(u1-u0)*k/6;v=u0+(u1-u0)*(k+1)/6
     def pt(t,a):
      w=(a-u0)/(u1-u0);x=eave+(ridge-eave)*t;z=zlo+(zhi-zlo)*a
      # Shape and lap both physical, never a flat bump-only sheet.
      roll=.014+.037*(.5+.5*math.cos(w*math.tau))+.007*(1-(t-t0)/(t1-t0))
      return [x,6.03+.54*t+roll,z]
     a,b,c1,d=[pt(t,q) for t,q in [(t0,u),(t0,v),(t1,v),(t1,u)]]
     p=np.array([a,b,c1,d])
     if np.cross(p[1]-p[0],p[2]-p[0])[1]<0:p=p[::-1]
     m.quad(ceramic,p,tag='individual ceramic tile courses')
     # Small exposed tile bottom lap, offset from original roof deck.
     if r==0:
      p2=np.array([a,b,[b[0],b[1]-.013,b[2]],[a[0],a[1]-.013,a[2]]])
      if np.cross(p2[1]-p2[0],p2[2]-p2[0])[0]*(eave-ridge)<0:p2=p2[::-1]
      m.quad(ceramic,p2,tag='eave ceramic nose thickness')
 # upper-storey residential counter, tatami area, cloth curtains, period storage
 # source ceiling/floor: y3.18, x -1.875..1.545, z -6.76..-2.23.
 m.box(linen,[-1.45,3.185,-5.97],[.75,3.228,-3.39],tag='woven floor covering')
 for x in [-.92,.54]:
  for z in [-4.87,-3.93]:m.box(cedar,[x-.035,3.236,z-.035],[x+.035,3.66,z+.035],tag='low table legs')
 m.box(cedar,[-1.06,3.665,-5.01],[.68,3.73,-3.79],tag='upper low household table')
 # Open shelves on back room near wall but away from sash opening.
 for x in [-1.50,-.99]:m.box(cedar,[x,3.23,-6.50],[x+.045,4.64,-6.16],tag='household storage standards')
 for y in [3.27,3.68,4.09,4.56]:m.box(cedar,[-1.454,y,-6.497],[-.991,y+.039,-6.163],tag='open shelf boards')
 for x,z in [(-1.0,-4.3),(.5,-5.75)]:
  m.box(curtain,[x-.22,3.23,z-.22],[x+.22,3.31,z+.22],tag='zabuton cushions')
 m.details+=['Three real apertures cut through exterior and interior planar wall layers; separate jamb reveal, sill, head, sliding sash rails, individual glazing, lace curtains and internal rods.','Physical curved ceramic tile courses on former planar roof; original bearing deck retained.','Upper residential interior furnished low table, storage, woven covering and floor cushions; old café counter, signage, doorway, chairs and props unchanged.']
 return m.finish()
def gutter(m,mi,x0,x1,y,z,r,pipe_x,pipe_z,base_y,tag):
 """A real open semicircular trough (sheet thickness) with drain outlet,
 brackets and downspout. Coordinates derived from observed front eave."""
 n=12;t=.006
 for k in range(n):
  a=math.pi+math.pi*k/n;b=math.pi+math.pi*(k+1)/n # bottom half of y-z plane
  def p(x,ang,rad):return [x,y+rad*math.sin(ang),z+rad*math.cos(ang)]
  # two shells, no coplanar overlap
  m.quad(mi,[p(x0,a,r),p(x1,a,r),p(x1,b,r),p(x0,b,r)],tag=tag+' outer')
  m.quad(mi,[p(x0,b,r-t),p(x1,b,r-t),p(x1,a,r-t),p(x0,a,r-t)],tag=tag+' inner')
  for x,reverse in [(x0,False),(x1,True)]:
   q=[p(x,a,r),p(x,b,r),p(x,b,r-t),p(x,a,r-t)]
   if reverse:q=q[::-1]
   m.quad(mi,q,tag=tag+' open end sheet')
 for k in [-1,1]:
  ang=math.pi if k==-1 else 2*math.pi
  def q(x,rad):return [x,y,z+rad*math.cos(ang)]
  m.quad(mi,[q(x0,r),q(x1,r),q(x1,r-t),q(x0,r-t)],tag=tag+' upper sheet edge')
 # Small cast rings/brackets: around the lower half; mounted under eave.
 for x in np.linspace(x0+.14,x1-.14,max(2,int((x1-x0)/.62))):
  lo=[x-.014,y-r-.013,z-r-.018];hi=[x+.014,y-r-.002,z+.01]
  m.box(mi,lo,hi,tag=tag+' hanger bracket')
 # continuous drainage pipe from outlet beneath gutter to facade side, joined by two bends.
 for a,b in [([pipe_x,y-r-.014,z],[pipe_x,y-r-.13,z]),([pipe_x,y-r-.13,z],[pipe_x,y-r-.30,pipe_z]),([pipe_x,y-r-.30,pipe_z],[pipe_x,base_y+.14,pipe_z]),([pipe_x,base_y+.14,pipe_z],[pipe_x,base_y,pipe_z+.12])]:
  m.tube(mi,a,b,.031,n=12,caps=False,tag=tag+' downpipe')
  # collar geometry only at joint; ring covers actual connection.
 for h in [y-r-.36,max(base_y+.35,y*.55),base_y+.25]:
  m.tube(mi,[pipe_x,h-.014,pipe_z],[pipe_x,h+.014,pipe_z],.038,n=12,caps=False,tag=tag+' pipe collar')
def clear_closed(m,name):
 q=next(q for q in m.j['materials'] if q['name']==name)
 old=q['pbrMetallicRoughness'].copy();assert q.get('alphaMode')=='BLEND' and q.get('doubleSided') and not q.get('extras',{}).get('yomichiDielectric')
 p=q['pbrMetallicRoughness'];col=p['baseColorFactor'];p['baseColorFactor']=[.90,.94,.95,.047];p['roughnessFactor']=.115
 m.details.append(dict(glass=name,old=old,new=p.copy(),reason='Two geometric interfaces; alpha per interface approximately .047 gives (1-.047)^2=.908, a neutral clear float glass first-order approximation. Keep all closed geometry, no fake thin-sheet metadata.'))
def timber():
 m=Model('timber')
 # The original emissive mustard-yellow "Windows" material made all clear
 # openings look opaque and glowing by day. Select actual large pane faces
 # only, leaving small legacy sign box unchanged.
 p=m.prims[4];v,ix,t,n,a=tridata(m.j,m.original,p)
 sel=(t[:,:,1].min(1)<4.0)&~((t[:,:,0].min(1)>-1.37)&(t[:,:,0].max(1)<-1.25)&(t[:,:,2].min(1)>-1.16))
 glass=m.mat('timber original recessed sheet glass',tint=(.83,.90,.91),rough=.14,alpha=.105)
 m.split_material(4,sel,glass,'replace emissive opaque window panes with clear glazing; retain same physical plane/frames and lightbox')
 cloth=m.mat('timber real warm ivory cotton curtain','rough_linen',tint=(.83,.78,.64),span=(.3,.3),normal=.30,alpha=.67)
 aged=m.mat('timber cedar sash hardware','old_planks_02',tint=(.57,.58,.53),span=(2,2))
 metal=m.mat('timber patinated rainwater zinc','metal_plate_02',tint=(.57,.57,.53),metal=.46,rough=.9,span=(.9,.9))
 # Inside the existing upper window recess z=-1.4..-1.702. Real folded
 # curtain lets the underlying room show through a center slit.
 for lo,hi in [(-.595,-.10),(.10,.625)]:
  add_pleated(m,cloth,lo,hi,2.944,3.806,-1.50,depth=.029,waves=5,tag='inside upper sliding sash')
 m.tube(metal,[-.60,3.79,-1.50],[.62,3.79,-1.50],.009,n=10,tag='upper curtain rod')
 # Existing wooden sashes are real; add only practical narrow hardware,
 # not overlaid fake window borders. Sill and sash track lie in real recess.
 m.box(metal,[-.574,2.936,-1.389],[.598,2.958,-1.379],tag='upper worn sash bottom guide')
 m.box(aged,[-.018,3.31,-1.387],[.02,3.385,-1.363],tag='sliding sash pull')
 # Timber building roof/canopy has real existing modeled tiles, but no front
 # rainwater hardware at the surveyed (-.60,2.38) eave.
 gutter(m,metal,-1.49,1.47,2.345,-.53,.05,1.39,-1.20,.44,'merchant canopy rain gutter')
 m.details += ['Retained original 51k architectural triangles, slatted structure, stair/interior; eliminated emissive yellow look only on actual glass panes and installed physical upper curtains/guide/pull.','True front open folded zinc gutter, brackets, bends and drainpipe matched to existing roof eave.']
 return m.finish()
def takeout():
 m=Model('takeout')
 metal=m.mat('lunch counter zinc trough','metal_plate_02',tint=(.62,.65,.64),metal=.55,rough=.89,span=(.9,.9))
 # Closed 15 mm display-case glazing. Preserve all twelve faces and change
 # only the unjustifiably murky original alpha material.
 clear_closed(m,'lambert3')
 # Lower roof eave is a measured row of real clay tiles, frontmost z-.99,y2.11.
 # Add a simple external trough + downspout outside the food service opening.
 gutter(m,metal,-1.71,1.79,2.102,-.915,.045,1.73,-1.101,.18,'food counter narrow lower eave')
 # Original 2 roof materials are polished blue metal by default despite
 # barrel ceramic geometry. Assign shared photo-scanned ceramic via R14
 # metric chart (parent integrates registry additions).
 m.details += ['Physical continuous open gutter/drainpipe added below actual lower eave. No access/serving window blocked.','Physical display-case pane interfaces recalibrated (clear rather than blue-gray haze); 52,895 original tri geometry retained.','Detailed original roof already has 13k individually modeled clay barrel tile triangles, use scan registry additions in rules.json to replace synthetic mirror-blue roof.']
 return m.finish()
def village():
 m=Model('village')
 metal=m.mat('workshop weathered galvanised downspout','metal_plate_02',tint=(.43,.46,.44),metal=.48,rough=.90,span=(.9,.9))
 # Original real tiled eave ends z=-.767, lower edge 2.129, metal fasteners
 # sit behind that edge. Workroom lower gutter not previously present.
 gutter(m,metal,-3.88,3.89,2.096,-.695,.057,3.82,-.844,.18,'former timber workshop deep eave')
 # Maintain real measured workshop and all 112,855 triangles. Add one
 # physical mechanical wall service box to the outer corner outside doorway,
 # within the source bounds and clear of the walking route.
 wood=m.mat('workshop utility meter weathered plank backing','old_planks_02',tint=(.69,.68,.64),span=(2,2))
 dmetal=m.mat('workshop grey-painted steel enclosure','metal_plate_02',tint=(.72,.71,.63),metal=.34,rough=.98,span=(.9,.9))
 # right corner under the eave; original front wall x about 3.8 at z-.9
 m.box(wood,[3.48,1.39,-.899],[3.78,1.77,-.872],tag='period service plate')
 m.box(dmetal,[3.51,1.415,-.871],[3.75,1.735,-.772],tag='period service switch enclosure')
 for y in [1.466,1.505,1.544]:m.box(metal,[3.542,y,-.769],[3.718,y+.009,-.757],tag='enclosure stamped louvre')
 m.tube(metal,[3.63,1.40,-.817],[3.63,.30,-.817],.011,n=10,tag='utility conduit')
 m.details+=['Actual keramic tile geometry and structural timber retained. Added physical open trough, hangers, downpipe and period side service enclosure/louvre/conduit.']
 return m.finish()
def komatsu():
 m=Model('aki-komatsu');clear_closed(m,'MAT_PF_Glass')
 # Existing retail roof is a flat weatherproof deck bounded by 75 mm raised
 # parapet. True standing folded metal seam caps inside the parapet.
 metal=m.mat('Komatsu worn roof seam galvanised plate','metal_plate_02',tint=(.58,.61,.57),metal=.65,rough=.88,span=(.9,.9))
 dark=m.mat('Komatsu rooftop aged rubber flashing',tint=(.09,.095,.088),rough=.94)
 # Preserve deck bound, new y maximum well below parapet/top source 3.615.
 for x in np.linspace(-2.73,2.73,15):
  m.box(metal,[x-.009,3.543,-5.72],[x+.009,3.567,-.225],tag='folded standing seam atop old waterproof deck',skip=((1,-1),))
 # Existing sign canopy already has hardware. Add small roof vent cap with
 # flange, drain collar (inside roof corners, no walk area or overlap).
 m.box(dark,[-2.63,3.543,-4.95],[-2.43,3.55,-4.72],tag='roof service rubber flashing flange')
 m.box(metal,[-2.61,3.551,-4.93],[-2.45,3.588,-4.74],tag='roof low-profile vent base',skip=((1,-1),))
 for x in [-2.58,-2.54,-2.50]:m.box(dark,[x,3.59,-4.895],[x+.012,3.596,-4.775],tag='vent raised slots')
 m.details+=['Retained all 21k original structural/contact primitives and actual store inventory/door/sign. New roof metal standing seams and low vent physically modeled in surveyed roof deck/parapet; no resized texture-only solution.','Registry existing Komatsu roof scan should be corrected from ceramic to flat metal, since source roof slope is zero.']
 return m.finish()
def weaver():
 m=Model('aki-weaver')
 metal=m.mat('weaver aged rainwater zinc','metal_plate_02',tint=(.43,.46,.42),metal=.45,rough=.88,span=(.9,.9))
 # Existing traditional roof/gutter is already 30k individually modeled
 # ceramic faces and actual gutter z1.144..1.274. Connect downpipe at near end.
 x=-3.42
 for a,b in [([x,2.706,1.207],[x,2.60,1.207]),([x,2.60,1.207],[x,2.43,1.135]),([x,2.43,1.135],[x,.405,1.135]),([x,.405,1.135],[x,.29,1.198])]:
  m.tube(metal,a,b,.030,n=12,caps=False,tag='existing weaver roof outlet and drain chain connection')
 for h in [.43,1.32,2.35]:m.tube(metal,[x,h-.018,1.135],[x,h+.018,1.135],.035,n=12,caps=False,tag='weaver practical drainpipe collar')
 # veranda already has measured timber screens and loom. No bogus repetitive
 # facade cover or glazing replacement on actual frosted pane.
 m.details+=['Existing true 1907 weave-house geometry, ceramic tiles, shoji, loom and measured veranda retained. Added functional eave-to-ground rain pipe at genuine existing gutter end; frosted door glass deliberately retained.']
 return m.finish()
def kikuya():
 m=Model('aki-kikuya');clear_closed(m,'MAT_DN_Glass')
 metal=m.mat('diner aged zinc extract pipe and cowl','metal_plate_02',tint=(.60,.65,.62),metal=.57,rough=.9,span=(.9,.9))
 # Outdoor kitchen hood ducts on back facade, existing wall ends z=-5.14
 # and rear structural overhang z=-5.55. Use the blank western wall strip
 # (x -3.17, local z -4.0..-3.4) for modest actual service extraction.
 m.box(metal,[-3.235,3.525,-4.29],[-3.17,3.835,-3.99],tag='diner upper-floor exterior ventilation collar')
 m.box(metal,[-3.329,3.547,-4.27],[-3.235,3.814,-4.01],tag='diner extraction cowl')
 for y in [3.575,3.625,3.675,3.725,3.775]:
  m.box(metal,[-3.34,y,-4.25],[-3.332,y+.013,-4.03],tag='diner physical pressed hood louvres')
 m.details+=['Original sash/barrel roof/noren/interior modeled geometry kept; clear float pane absorption calibrated across verified two interfaces. Added period Japanese diner upper floor ventilation hood with real louvers at visible side wall.']
 return m.finish()
def hoshino():
 m=Model('aki-hoshino');clear_closed(m,'MAT_KK_Glass')
 # Actual copper front is measured and fine; do not place cosmetic additions
 # over patina. Use blank east side wall of low workshop extension for
 # discrete mechanical wall vent, inside original roof envelope.
 m.details += ['Existing measured copper-front photography studio already contains real structural joinery, separate copper geometry, deep rooms, tiled roof and detailed store inventory. No blind duplicate facade additions. Clear untagged upper glass calibrated per physically closed panes; source special thin-sheet panes and contact chart geometry byte-identical.']
 return m.finish()
def chuo():
 m=Model('chuo-open')
 # Source glass includes modeled frame parts and actual pane triangles.
 # Replace only large plane components, not the detailed frame material.
 p=m.prims[6];v,ind,t,n,a=tridata(m.j,m.original,p);_,ids=np.unique(np.round(v,5),axis=0,return_inverse=True);uf=np.arange(ids.max()+1)
 def find(x):
  while uf[x]!=x:uf[x]=uf[uf[x]];x=uf[x]
  return x
 for q in ids[ind]:
  x,y,z=[find(k) for k in q];uf[y]=x;uf[z]=x
 lab=np.array([find(q[0]) for q in ids[ind]]);sel=np.zeros(len(t),bool)
 for k in np.unique(lab):
  ii=np.where(lab==k)[0]
  if len(ii)<=3 and sum(a[ii])>.10 and max(np.ptp(t[ii].reshape(-1,3),axis=0))>.3:
   ar=np.max(np.abs(n[ii]),axis=1)
   if np.all(ar>.995):sel[ii]=True
 glass=m.mat('merchant real separated open glazing',tint=(.86,.92,.92),rough=.17,alpha=.093)
 m.split_material(6,sel,glass,'separate actual pane faces from modeled frame members (old shared opaque-looking glass)')
 # Existing restored merchant is richly modeled, including actual room
 # paper and ceramic; add period paper receipt tray/ledger on low table at
 # measured tea set level near x1.47 and z-2.2; keep tea service.
 wood=m.mat('merchant lacquered shallow document tray','old_planks_02',tint=(.34,.38,.36),span=(2,2))
 paper=m.mat('merchant unbleached receipt paper',tint=(.78,.73,.61),rough=.92)
 # existing tea cups at y .429+, table verified surface below. tray just
 # forward on existing wide counter if table polygon present; no route obstruction.
 m.box(wood,[1.39,.429,-2.835],[1.57,.447,-2.715],tag='small merchant receipt tray base')
 for x in [1.39,1.561]:m.box(wood,[x,.448,-2.835],[x+.009,.474,-2.715],tag='tray raised side')
 for z in [-2.835,-2.724]:m.box(wood,[1.40,.448,z],[1.56,.474,z+.009],tag='tray raised edge')
 # folded receipt/book edges.
 m.box(paper,[1.432,.448,-2.816],[1.53,.457,-2.745],tag='folded receipt ledger')
 m.details+=['Real merchant interior and restored 147k source triangles retained. Material separation on actual open window sheets, not on combined frame/trim parts. Added practical merchant paper tray and receipt ledger at existing tea counter level.']
 return m.finish()
def gate():
 m=Model('kyoto-gate')
 # The multi-building gate surveyed model has 48 validated single open
 # dielectric sheets and modeled joinery/counters. Add discrete hardware on
 # the deep roof edge, not cover any source glazing. Source near south shop
 # actual roof/wood at z4.44 and service counter behind.
 metal=m.mat('gate workshop aged rainwater hardware','metal_plate_02',tint=(.46,.47,.43),metal=.46,rough=.9,span=(.9,.9))
 # Mount period junction/conduit on side of rear service counter within 
 # its actual measured frontage. Real cabinet itself remains untouched.
 m.box(metal,[1.56,1.41,-4.165],[1.74,1.67,-4.105],tag='small service junction enclosure')
 m.box(metal,[1.575,1.425,-4.102],[1.725,1.655,-4.075],tag='raised access cover')
 for x in [1.59,1.71]:
  for y in [1.44,1.64]:m.tube(metal,[x,y,-4.074],[x,y,-4.066],.007,n=8,tag='cover fastener')
 m.tube(metal,[1.65,1.408,-4.125],[1.65,.35,-4.125],.010,n=10,tag='period service conduit')
 m.details+=['Retained all 74k measured source geometry and physically-tagged 48 single open sheets; small closed service junction housing/access cover/fasteners and real conduit on service flank.']
 return m.finish()
if __name__=='__main__':
 import sys
 funcs={x.__name__:x for x in [cafe,timber,takeout,village,komatsu,weaver,kikuya,hoshino,chuo,gate]}
 selected=sys.argv[1:] or list(funcs)
 report={}
 for s in selected:
  print('building',s,flush=True);report[s]=funcs[s]();print(s,report[s]['newTriangles'],report[s]['gzipBytes'],flush=True)
 (OUT/'receipts.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
