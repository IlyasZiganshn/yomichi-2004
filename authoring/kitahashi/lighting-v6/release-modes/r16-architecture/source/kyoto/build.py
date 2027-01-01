"""R16 authoring: measured parcel dimensions, individual physical shell reconstruction.
No source atlas retained on near buildings; all windows are apertures in 3D wall construction.
World placements and collision/route are untouched. Seven public CC0 PBR scan sets reused by hash."""
import ast, math, json, gzip, struct, hashlib, collections, random, sys
from pathlib import Path
import numpy as np
from scipy.spatial import ConvexHull
ROOT=Path('r16-base');HERE=Path('r16-kyoto');OUT=HERE/'out';OUT.mkdir(exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
def read(p):
 raw=gzip.decompress(p.read_bytes());l=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+l]);b=raw[28+l:]
 def a(i):
  x=d['accessors'][i];v=d['bufferViews'][x['bufferView']];dt=np.dtype({5126:'f4',5125:'u4',5123:'u2',5121:'u1'}[x['componentType']]);n={'SCALAR':1,'VEC3':3,'VEC2':2,'VEC4':4}[x['type']];return np.ndarray((x['count'],n),dtype=dt,buffer=b,offset=v.get('byteOffset',0)+x.get('byteOffset',0),strides=(v.get('byteStride',dt.itemsize*n),dt.itemsize)).copy()
 return raw,d,a
_,ref,_=read(ROOT/'imports/architecture/kyoto-south-r15.glb.gz')
maps={i['name']:i for i in ref['images'] if i.get('name')}
assert all(sha((ROOT/'imports/facade-model-maps'/Path(i['uri']).name).read_bytes())==i['extras']['yomichiRaster']['id'] for i in maps.values())
LAY=next(ast.literal_eval(n.value) for n in ast.parse((HERE/'original_survey.py').read_text()).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='layout' for t in n.targets))
catalog=json.loads((ROOT/'imports/credits/ARCHITECTURE-provenance.json').read_text())
W=json.loads((ROOT/'world.json').read_text());P=json.loads((ROOT/'imports/placements.json').read_text());solids={s[-1].removeprefix('Kyoto adapted parcel: '):s for s in W['solids'] if isinstance(s[-1],str) and s[-1].startswith('Kyoto adapted parcel: ')}
# Individual historical facade design briefs: [style, roof type, palette, balcony, street lower facade variant]
BRIEFS={
('south',27):('merchant','gable-width','aged',True,'shop'),
('south',219):('machiya','gable-width','pale',False,'lattice'),
('north',105):('machiya','gable-width','dark',False,'lattice'),
('north',154):('merchant','gable-depth','cream',True,'shop'),
('north',52):('family','gable-width','gray',False,'shutter'),
('northwest',119):('workshop','gable-depth','dark',False,'workshop'),
('northwest',6):('family','gable-width','pale',True,'sliding'),
('northeast',157):('merchant','gable-width','cream',False,'shop'),
('northeast',184):('family','gable-depth','gray',True,'sliding'),
('west',156):('machiya','gable-width','aged',False,'lattice'),
('west',18):('family','gable-width','brown',True,'sliding'),
('west',31):('apartment','gable-depth','cream',True,'doors'),
('east',101):('duplex','gable-width','gray',True,'doors'),
('east',156):('family','gable-depth','pale',False,'shutter'),
('exchange',96):('machiya','gable-width','cream',False,'lattice'),
('exchange',226):('family','gable-depth','brown',True,'sliding'),
('exchange',65):('workshop','gable-width','gray',False,'workshop'),
('exchange-south',240):('apartment','gable-width','pale',True,'doors'),
('exchange-south',1):('family','gable-depth','aged',True,'sliding'),
('exchange-south',4):('duplex','gable-width','brown',True,'doors')}
# physical scan factors: base color in linear glTF space, no photographed shadows.
MAT={
'plaster-cream':('painted_plaster_wall',[1.,.96,.87],2.,.90,0,.28),
'plaster-pale':('white_plaster_02',[.96,.94,.88],1.,.94,0,.30),
'plaster-aged':('painted_plaster_wall',[.79,.74,.66],2.,.90,0,.33),
'plaster-gray':('white_plaster_02',[.76,.79,.79],1,.92,0,.30),
'plaster-brown':('painted_plaster_wall',[.73,.67,.56],2,.94,0,.26),
'plaster-dark':('painted_plaster_wall',[.76,.71,.63],2,.92,0,.24),
'wood-dark':('old_planks_02',[.28,.24,.20],2.,.92,0,.26),
'wood-brown':('old_planks_02',[.57,.44,.31],2.,.90,0,.30),
'wood-gray':('old_planks_02',[.49,.50,.47],2.,.95,0,.26),
'wood-aged':('japanese_cedar_planks',[.47,.40,.34],1.1,.94,0,.26),
'wood-pale':('japanese_cedar_planks',[.63,.55,.45],1.1,.94,0,.24),
'wood-cream':('old_planks_02',[.45,.38,.29],2.,.92,0,.24),
'trim':('old_planks_02',[.29,.22,.16],2.,.89,0,.18),
'roof':('grey_roof_tiles',[.72,.78,.84],3.,.87,0,.30),
'roof-dark':('grey_roof_tiles',[.49,.53,.57],3.,.9,0,.30),
'roof-warm':('grey_roof_tiles',[.79,.70,.63],3.,.9,0,.28),
'stone':('white_plaster_02',[.54,.55,.54],1.,.96,0,.33),
'aluminum':('metal_plate_02',[.64,.65,.63],2.,.62,.55,.13),
'bronze':('metal_plate_02',[.32,.27,.22],2.,.67,.50,.13),
'painted-cream':('metal_plate_02',[.86,.83,.72],2.,.78,.18,.17),
'painted-dark':('metal_plate_02',[.35,.40,.39],2.,.81,.28,.17),
'linen':('rough_linen',[1.,.95,.83],.3,.96,0,.17),
'linen-gray':('rough_linen',[.75,.83,.84],.3,.96,0,.17),
'linen-warm':('rough_linen',[.80,.69,.50],.3,.96,0,.17),
'paper':(None,[.86,.82,.67],1.,.95,0,0),
'dark':(None,[.065,.065,.058],1.,.94,0,0),
'black':(None,[.022,.023,.023],1.,.91,0,0),
'glass':(None,[.84,.92,.95],1.,.19,0,0),
'glass-frost':(None,[.63,.71,.72],1.,.36,0,0)}
# Writer accumulates triangles by material; local positions, exact normal/tangent and physical UV.
class Writer:
 def __init__(self):
  self.parts=collections.defaultdict(list);self.transform=lambda p:p;self.owners=collections.defaultdict(list);self.owner='';self.retained=[]
 def poly(self,key,points,desired,uv=None):
  q=np.array(points,dtype=float);n=np.cross(q[1]-q[0],q[2]-q[0]);ll=np.linalg.norm(n)
  if ll<1e-10:return
  n/=ll
  if n@desired<0:q=q[::-1];n=-n;uv=uv[::-1] if uv is not None else None
  for i in range(1,len(q)-1):
   face=q[[0,i,i+1]]
   if np.linalg.norm(np.cross(face[1]-face[0],face[2]-face[0]))<1e-10:continue
   if uv is None:
    # Physical UV tied to local face orientation, not global world projection. Horizontal lengths follow actual pitch.
    axis=np.argmax(abs(n));uax=0 if axis!=0 else 2;vax=1 if axis!=1 else 2
    u=face[:,uax];v=-face[:,vax];st=np.stack([u,v],axis=1)/MAT[key][2]
   else:st=np.asarray(uv)[[0,i,i+1]]
   world=self.transform(face);wn=self.transform(n[None,:])[0]-self.transform(np.zeros((1,3)))[0];wn/=np.linalg.norm(wn)
   self.parts[key].append((world,wn,st,self.owner));self.owners[self.owner].append(world)
 def box(self,key,x0,x1,y0,y1,z0,z1):
  if min(x1-x0,y1-y0,z1-z0)<1e-5:return
  a,b,c,d=(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0);e,f,g,h=(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)
  for q,n in [([a,b,c,d],(0,0,-1)),([e,h,g,f],(0,0,1)),([a,d,h,e],(-1,0,0)),([b,f,g,c],(1,0,0)),([a,e,f,b],(0,-1,0)),([d,c,g,h],(0,1,0))]:self.poly(key,q,n)
 def tube(self,key,p0,p1,r,seg=8):
  a,b=np.array(p0,float),np.array(p1,float);u=b-a;l=np.linalg.norm(u)
  if l<1e-5:return
  u/=l;v=np.cross(u,[0,0,1] if abs(u[2])<.9 else [0,1,0]);v/=np.linalg.norm(v);w=np.cross(u,v);ring=[(v*math.cos(j*2*math.pi/seg)+w*math.sin(j*2*math.pi/seg))*r for j in range(seg)]
  for j in range(seg):
   k=(j+1)%seg;self.poly(key,[a+ring[j],a+ring[k],b+ring[k],b+ring[j]],ring[j]+ring[k])
  self.poly(key,[a+x for x in ring],-u);self.poly(key,[b+x for x in ring],u)
 def save(self,path,old=None,keep=None):
  buf=bytearray();views=[];acc=[];imgs=[];textures=[];mats=[];prims=[];texids={}
  def append(raw,target=None):
   while len(buf)%4:buf.append(0)
   v={'buffer':0,'byteOffset':len(buf),'byteLength':len(raw)};buf.extend(raw)
   if target:v['target']=target
   views.append(v);return len(views)-1
  def accessor(a,typ,ct=5126,target=34962,limits=False):
   a=np.ascontiguousarray(a);q={'bufferView':append(a.tobytes(),target),'componentType':ct,'count':len(a),'type':typ}
   if limits:q.update(min=a.min(0).tolist(),max=a.max(0).tolist())
   acc.append(q);return len(acc)-1
  def texture(name):
   if name not in texids:
    im=maps[name].copy();imgs.append(im);textures.append({'source':len(imgs)-1,'sampler':0});texids[name]=len(textures)-1
   return texids[name]
  def mat(key):
   asset,color,sc,rough,metal,norm=MAT[key];p={'baseColorFactor':color+[1.],'roughnessFactor':rough,'metallicFactor':metal};m={'name':'R16 physical '+key,'pbrMetallicRoughness':p,'doubleSided':False}
   if asset:
    p['baseColorTexture']={'index':texture(asset+' diff')};p['metallicRoughnessTexture']={'index':texture(asset+' arm')};m['normalTexture']={'index':texture(asset+' nor_gl'),'scale':norm};m['occlusionTexture']={'index':texture(asset+' arm'),'strength':.20}
   if key.startswith('glass'):
    p['baseColorFactor'][-1]=.17 if key=='glass' else .42;m['alphaMode']='BLEND'
   mats.append(m);return len(mats)-1
  # Preserve every original ground/road triangle/material of horizon components; exact extant fallback metadata.
  if old is not None and keep:
   raw,d,a=old
   imgs.extend(d['images']);textures.extend(d['textures']);samplers=d.get('samplers',[])
   # canonical new sampler index 0 may differ original; normalize new samplers later.
   for p,ii in keep:
    if not len(ii):continue
    idx=a(p['indices']).reshape(-1,3)[ii]
    attrs={}
    for k,v in p['attributes'].items():
     q=a(v)[idx].reshape(-1,a(v).shape[1]);attrs[k]=accessor(q.astype('f4'),'VEC'+str(q.shape[1]),limits=k=='POSITION')
    mid=p['material'];mats.append(d['materials'][mid]);prims.append({'attributes':attrs,'indices':accessor(np.arange(len(idx)*3,dtype='u4'),'SCALAR',5125,34963),'material':len(mats)-1})
  start_tex=len(textures)
  for key,parts in self.parts.items():
   if not parts:continue
   q=np.concatenate([f[0]for f in parts]).astype('f4');ns=np.concatenate([np.tile(f[1],(3,1))for f in parts]).astype('f4');uv=np.concatenate([f[2]for f in parts]).astype('f4');tans=[]
   for face,n,st,owner in parts:
    e1,e2=face[1]-face[0],face[2]-face[0];(du1,dv1),(du2,dv2)=st[1]-st[0],st[2]-st[0];det=du1*dv2-du2*dv1
    if abs(det)<1e-12:raise RuntimeError(('uv',key,owner,face,st))
    tangent=(e1*dv2-e2*dv1)/det;binormal=(-e1*du2+e2*du1)/det;tan=tangent-np.dot(tangent,n)*n;tan/=np.linalg.norm(tan);tans.extend([[*tan,1. if np.dot(np.cross(n,tan),binormal)>0 else -1.]]*3)
   attrs={'POSITION':accessor(q,'VEC3',limits=True),'NORMAL':accessor(ns,'VEC3'),'TEXCOORD_0':accessor(uv,'VEC2')}
   if MAT[key][0]:attrs['TANGENT']=accessor(np.asarray(tans,'f4'),'VEC4')
   prims.append({'attributes':attrs,'indices':accessor(np.arange(len(q),dtype='u4'),'SCALAR',5125,34963),'material':mat(key)})
  ss=old[1].get('samplers',[])[:] if old is not None and keep else []
  sam=len(ss);ss.append({'minFilter':9987,'magFilter':9729,'wrapS':10497,'wrapT':10497})
  for t in textures[start_tex:]:t['sampler']=sam
  while len(buf)%4:buf.append(0)
  d={'asset':{'version':'2.0','generator':'Yomichi R16 surveyed exterior reconstruction'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0}],'meshes':[{'primitives':prims}],'materials':mats,'images':imgs,'textures':textures,'samplers':ss,'buffers':[{'byteLength':len(buf)}],'bufferViews':views,'accessors':acc}
  j=json.dumps(d,separators=(',',':')).encode();j+=b' '*((-len(j))%4);raw=struct.pack('<III',0x46546c67,2,12+8+len(j)+8+len(buf))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(buf),0x004e4942)+buf
  zipped=gzip.compress(raw,compresslevel=9,mtime=0);path.write_bytes(zipped)
  return {'rawSha256':sha(raw),'gzipSha256':sha(zipped),'decodedBytes':len(raw),'transferBytes':len(zipped),'newTriangles':sum(len(v)for v in self.parts.values()),'materials':len(mats),'owners':{k:{'triangles':len(v),'bounds':[np.min(v,axis=(0,1)).tolist(),np.max(v,axis=(0,1)).tolist()]}for k,v in self.owners.items()}}
# Wall plane abstraction uses local outward +z. Front/rear/left/right construction has actual opening holes.
def wall(w,U,H,Y,z,rot,openings,plaster,wood,lower=.85,style='family',th=.15):
 old=w.transform
 def tr(P): 
  P=np.asarray(P);u,y,v=P[:,0],P[:,1],P[:,2]
  if rot==0:q=np.column_stack([u,y,v])
  elif rot==1:q=np.column_stack([v,y,-u])
  elif rot==2:q=np.column_stack([-u,y,-v])
  else:q=np.column_stack([-v,y,u])
  return old(q)
 w.transform=tr
 x0,x1=-U/2,U/2;yb=Y;yt=Y+H
 # Openings described (lo,hi,bottom,top,type); trim into physical masonry body. No underlying full panel.
 for a,b,c,d,t in openings:assert x0+.02<=a<b<=x1-.02 and yb+.01<=c<d<=yt-.02
 xs=sorted(set([x0,x1]+[v for a,b,c,d,t in openings for v in [a,b]]));ys=sorted(set([yb,yt,min(yt,yb+lower)]+[v for a,b,c,d,t in openings for v in [c,d]]))
 for a,b in zip(xs,xs[1:]):
  for c,d in zip(ys,ys[1:]):
   if any(aa<=(a+b)/2<=bb and cc<=(c+d)/2<=dd for aa,bb,cc,dd,t in openings):continue
   k=wood if (c+d)/2<yb+lower and lower>.01 else plaster
   w.box(k,a,b,c,d,z-th,z)
 # Real door/window reveal, structural jamb and head. Frame sits recessed within depth.
 for a,b,c,d,t in openings:
  wide=b-a;hei=d-c;bar=.052 if t in ['lattice','door','shop','garage'] else .038
  outer='trim' if t in ['lattice','door','shop','garage'] or style=='machiya' else 'bronze' if style in ['merchant','family'] else 'aluminum'
  # jamb/head/sill separate volumes, not placed across openings. Frame front z+.014, back z-.09.
  fr=z+.008;bk=z-.095
  w.box(outer,a,b,c,c+bar,bk,fr);w.box(outer,a,b,d-bar,d,bk,fr)
  w.box(outer,a,a+bar,c+bar,d-bar,bk,fr);w.box(outer,b-bar,b,c+bar,d-bar,bk,fr)
  aa,bb,cc,dd=a+bar,b-bar,c+bar,d-bar
  if t=='garage':
   count=max(7,int((dd-cc)/.09))
   for j in range(count):
    c0=cc+(dd-cc)*j/count;d0=cc+(dd-cc)*(j+1)/count
    w.box('painted-dark',aa,bb,c0+.001,d0-.001,z-.12,z-.045+(j%2)*.003)
  elif t=='door':
   w.box(wood,aa,bb,cc,dd,z-.13,z-.04)
   mull=wide*.12
   for j in range(3):
    x=aa+(bb-aa)*(j+1)/4;w.box('trim',x-.018,x+.018,cc+.07,dd-.07,z-.039,z-.014)
   x=bb-.12;w.box('bronze',x-.015,x+.015,cc+hei*.43,cc+hei*.53,z-.035,z+.035)
  else:
   # glass panels, open reveal with a set-back room liner/curtain; avoids fake photograph or flat glass wall.
   num=max(2,int(round(wide/(.75 if t!='lattice' else 1.05))))
   if t=='shop':num=max(2,int(round(wide/1.05)))
   for j in range(num):
    u=aa+(bb-aa)*j/num;v=aa+(bb-aa)*(j+1)/num
    if j>0:w.box(outer,u-.018,u+.018,cc,dd,z-.094,z+.004)
    uu=u+(.018 if j>0 else 0);vv=v-(.018 if j<num-1 else 0)
    # aperture glass sheet; curtained private window or display recession behind.
    glass='glass-frost' if t=='frost' else 'glass'
    w.poly(glass,[(uu,cc,z-.049),(vv,cc,z-.049),(vv,dd,z-.049),(uu,dd,z-.049)],(0,0,1))
    curtain='linen-gray' if (j+int(wide*10))%4==1 else 'linen-warm' if t=='shop' and j%2==0 else 'linen'
    if t=='shop':
     # shallow store interior backing and timber display ledge behind pane.
     w.box('wood-dark',uu,vv,cc,dd,z-.46,z-.41)
     w.box('wood-brown',uu,vv,cc+.12,cc+.18,z-.37,z-.09)
     for k in range(3):
      p=uu+(vv-uu)*(k+.25)/3
      w.box(['paper','painted-cream','wood-gray'][k],p,min(vv-.02,p+.10),cc+.18,cc+.38,z-.30,z-.20)
    else:
     # Real folds break diffuse response; every panel has independently differing fabric.
     count=max(6,int((vv-uu)/.075))
     for m in range(count):
      u0=uu+(vv-uu)*m/count;v0=uu+(vv-uu)*(m+1)/count
      za=z-.125-(m%2)*.016;zb=z-.125-((m+1)%2)*.016
      w.poly(curtain,[(u0,cc,za),(v0,cc,zb),(v0,dd,zb),(u0,dd,za)],(0,0,1))
   if t=='lattice':
    cnt=max(5,int(wide/.113))
    for j in range(cnt):
     u=aa+(j+.5)*(bb-aa)/cnt;w.box('trim',u-.018,u+.018,cc,dd,z+.01,z+.045)
    for h in [cc+hei*.33,cc+hei*.66]:w.box('trim',aa,bb,h-.018,h+.018,z+.045,z+.071)
   elif t in ['window','frost','sliding']:
    mid=cc+(dd-cc)*.53;w.box(outer,aa,bb,mid-.022,mid+.022,z-.030,z+.015)
  # Projected sill and drip edge terminate against structural jambs; within eaves envelope.
  if t not in ['door','garage']:w.box('stone' if style=='family' else 'trim',a-.018,b+.018,c-.038,c-.004,z-.03,z+.070)
 w.transform=old

def roof(w,W,D,H,ey,rtype,key,far=False):
 # actual pitched roof and thickness; ridge cap and tile ridges. All within measured outer span.
 x=W/2;z=D/2;cap=.07 if not far else .10;top=H-cap;low=ey
 if rtype=='gable-depth':
  # rotate roof construction by 90°, swap span.
  old=w.transform;w.transform=lambda P:old(np.column_stack([P[:,2],P[:,1],-P[:,0]]));roof(w,D,W,H,ey,'gable-width',key,far);w.transform=old;return
 # front/rear sloping planes. geometry ridge cap separate.
 for sign in [-1,1]:
  a=(-x,top,0);b=(x,top,0);c=(x,low,sign*z);d=(-x,low,sign*z)
  w.poly(key,[a,b,c,d],(0,1,sign*.4))
  # underside and eave fascia (only at roof edge); continuous roof board.
  a0=(-x,top-.12,0);b0=(x,top-.12,0);c0=(x,low-.12,sign*z);d0=(-x,low-.12,sign*z)
  w.poly('trim',[a0,d0,c0,b0],(0,-1,-sign*.4));w.poly('trim',[d,c,c0,d0],(0,0,sign))
  # edge rafters at each gable end
  for s in [-1,1]:w.poly('trim',[(s*x,top,0),(s*x,low,sign*z),(s*x,low-.12,sign*z),(s*x,top-.12,0)],(s,0,0))
  if not far:
   # actual kawara curving barrel runs down pitch; eave cap crests are geometry, not strips in a picture.
   steps=max(12,int(W/.24))
   for k in range(steps):
    xx=-x+(k+.5)*W/steps;rr=.036
    # each row has segmented curved cross section along sloped roof, cap never exceeds local envelope.
    for j in range(4):
     ang0=math.pi*j/4;ang1=math.pi*(j+1)/4
     X0=xx+rr*math.cos(ang0);X1=xx+rr*math.cos(ang1)
     Y0=rr*math.sin(ang0);Y1=rr*math.sin(ang1)
     w.poly(key,[(X0,top-.025+Y0,0),(X1,top-.025+Y1,0),(X1,low+Y1,sign*z),(X0,low+Y0,sign*z)],(0,1,sign*.2))
  # gutter under eave, set in by 5cm so envelope unchanged.
  w.tube('painted-dark',(-x+.045,low-.13,sign*(z-.046)),(x-.045,low-.13,sign*(z-.046)),.039,6)
 w.tube(key,(-x+.075,top-.005,0),(x-.075,top-.005,0),cap,8)

def facade_plan(width,lo,hi,variant,style,rng,side=False,story=0):
 # Select distinct bays. Heights scaled to building's actual storey, not arbitrary repeated false windows.
 h=hi-lo;u=width*.5;pad=max(.19,width*.073);a=-u+pad;b=u-pad;avail=b-a
 O=[]
 def one(x0,x1,y0,y1,typ):
  if x1-x0>.45 and y1-y0>.4:O.append((x0,x1,y0,y1,typ))
 if side:
  n=2 if avail>4.4 else 1
  for j in range(n):
   bay=avail/n;x=a+j*bay+bay*.20;win=bay*(.48 if story else .42)
   y0=lo+h*(.24 if story else .30);y1=lo+h*(.76 if story else .72)
   one(x,x+win,y0,y1,'frost' if j==0 and not story else 'window')
 elif story:
  if style=='machiya':
   one(a+avail*.08,b-avail*.12,lo+h*.21,lo+h*.75,'lattice')
  elif style in ['apartment','duplex']:
   n=2 if avail<7 else 3
   for j in range(n):
    bay=avail/n;one(a+j*bay+.10,a+(j+1)*bay-.15,lo+h*.15,lo+h*.82,'sliding')
  elif style=='workshop':
   for j in range(2):
    bay=avail/2;one(a+j*bay+.12,a+(j+1)*bay-.23,lo+h*.30,lo+h*.78,'window')
  else:
   one(a+avail*.05,a+avail*.64,lo+h*.18,lo+h*.81,'sliding')
   if avail>4.6:one(a+avail*.73,b,lo+h*.32,lo+h*.76,'window')
 elif variant=='shop':
  one(a,a+avail*.22,lo+.08,lo+h*.84,'door');one(a+avail*.29,b,lo+h*.18,lo+h*.86,'shop')
 elif variant=='lattice':
  one(a,a+avail*.24,lo+.07,lo+h*.85,'door');one(a+avail*.31,b,lo+h*.11,lo+h*.83,'lattice')
 elif variant=='workshop':
  one(a,a+avail*.64,lo+.07,lo+h*.82,'garage');one(a+avail*.72,b,lo+.07,lo+h*.84,'door')
 elif variant=='doors':
  for j in range(2):
   bay=avail/2;one(a+j*bay,a+j*bay+bay*.32,lo+.07,lo+h*.84,'door');one(a+j*bay+bay*.40,a+(j+1)*bay-.08,lo+h*.25,lo+h*.78,'window')
 elif variant=='shutter':
  one(a,a+avail*.23,lo+.07,lo+h*.85,'door');one(a+avail*.34,a+avail*.71,lo+h*.25,lo+h*.78,'window');one(a+avail*.78,b,lo+h*.27,lo+h*.79,'frost')
 else:
  one(a,a+avail*.29,lo+.07,lo+h*.86,'door');one(a+avail*.37,b,lo+h*.16,lo+h*.80,'sliding')
 return O

def house(w,owner,W,D,H,base,center,yaw,brief,seed,far=False):
 # local source parcel centre and yaw exactly retained. Eaves fit original measured dimensions.
 style,rtype,palette,balcony,variant=brief;rng=random.Random(seed);w.owner=owner
 rad=math.radians(yaw);M=np.array([[math.cos(rad),0,math.sin(rad)],[0,1,0],[-math.sin(rad),0,math.cos(rad)]])
 old=w.transform;w.transform=lambda P:np.asarray(P)@M.T+np.array([center[0],base,center[1]])
 BW=W*.86;BD=D*.85;ey=H-min(1.85,max(.90,H*.23));walltop=ey-.10
 levels=3 if style=='apartment' and H>7.6 or far and H>10.5 else 2 if H>4.2 else 1
 lower=.18 if far else .22;floor=(walltop-lower)/levels
 plaster='plaster-'+palette;wood='wood-'+palette
 roofmat=['roof','roof-dark','roof-warm'][seed%3]
 w.box('stone',-BW/2,BW/2,0,lower,-BD/2,BD/2)
 records=[]
 for story in range(levels):
  lo=lower+story*floor;hi=lower+(story+1)*floor
  # A continuous structural beam between floors with aligned wall openings.
  for side in range(4):
   U=BW if side%2==0 else BD-.30
   z=BD/2 if side%2==0 else BW/2
   h=hi-lo-(.065 if story<levels-1 else 0)
   openings=facade_plan(U,lo,lo+h,variant if side==0 else 'sliding',style,rng,side=side!=0,story=story)
   if side==2 and story==0 and style in ['family','workshop']:
    a=-U*.18;openings=[(a,a+min(1.0,U*.28),lo+.07,lo+h*.82,'door')]+[(U*.18,min(U*.40,U*.18+1.1),lo+h*.3,lo+h*.76,'window')] if U>3.7 else openings
   wall(w,U,h,lo,z,side,openings,plaster,wood,lower=.80 if story==0 else .06 if palette in ['cream','pale','gray']else h*.42,style=style,th=.15)
   records.append({'side':side,'story':story,'openings':[list(o)for o in openings]})
   if story<levels-1:
    # thin real perimeter beam at floor line continuous, not pasted atop wall.
    oldT=w.transform
    def tr(P,k=side):
     P=np.asarray(P);x,y,v=P[:,0],P[:,1],P[:,2]
     q=[P,np.column_stack([v,y,-x]),np.column_stack([-x,y,-v]),np.column_stack([-v,y,x])][k]
     return oldT(q)
    w.transform=tr;w.box('trim',-U/2,U/2,hi-.065,hi,z-.15,z+.025);w.transform=oldT
 # Gable end infill has triangular real wall below roof; no enormous untextured blank sides.
 if rtype=='gable-width':
  for sign in [-1,1]:w.poly(plaster,[(sign*BW/2,walltop,-BD/2),(sign*BW/2,H-.18,0),(sign*BW/2,walltop,BD/2)],(sign,0,0))
 else:
  for sign in [-1,1]:w.poly(plaster,[(-BW/2,walltop,sign*BD/2),(0,H-.18,sign*BD/2),(BW/2,walltop,sign*BD/2)],(0,0,sign))
 roof(w,W,D,H,ey,rtype,roofmat,far)
 # Real projecting lower eave for traditional merchant homes; 0.075 source D envelope reserved.
 if not far and style in ['merchant','machiya','workshop','duplex']:
  a=-BW/2;b=BW/2;z=BD/2;outer=D/2-.024;yy=lower+floor-.05
  if outer-z>.12:
   w.poly(roofmat,[(a,yy+.19,z),(b,yy+.19,z),(b,yy-.06,outer),(a,yy-.06,outer)],(0,1,.2));w.poly('trim',[(a,yy+.09,z),(a,yy-.16,outer),(b,yy-.16,outer),(b,yy+.09,z)],(0,-1,-.2));w.box('trim',a,b,yy-.17,yy-.06,outer-.025,outer)
   for j in range(5):
    xx=a+(j+.5)*(b-a)/5;w.box('trim',xx-.025,xx+.025,yy-.24,yy+.09,z-.03,z+.08)
 # Recessed balconies fit between wall face & original eave envelope; rails physically constructed.
 if balcony and levels>1:
  xx=BW*.39;z=BD/2;out=D/2-.065;yy=lower+floor+.045
  if out-z>.15:
   w.box('wood-gray',-xx,xx,yy-.095,yy,out-.15,out)
   w.box('bronze',-xx,xx,yy+.74,yy+.79,out-.047,out-.005)
   w.box('bronze',-xx,xx,yy+.09,yy+.13,out-.047,out-.005)
   n=max(5,int(2*xx/.20))
   for j in range(n):
    u=-xx+(j+.5)*2*xx/n;w.box('bronze',u-.017,u+.017,yy+.13,yy+.74,out-.043,out-.01)
 # Gutters downpipes fitted along party wall return (safe within eaves), electric conduits, AC unit.
 if not far:
  x=BW/2+.055;z=BD*.37;w.tube('painted-dark',(x,.24,z),(x,ey-.10,z),.032,8)
  w.box('painted-cream',-BW*.37,-BW*.37+.38,lower+floor*.46,lower+floor*.46+.29,BD/2+.008,BD/2+.10)
  for i in range(4):
   yy=lower+floor*.46+.05+i*.048;w.box('painted-dark',-BW*.37+.04,-BW*.37+.34,yy,yy+.015,BD/2+.101,BD/2+.115)
  if style not in ['machiya','workshop'] and D/2-BD/2>.20:
   x=BW*.22;y=lower+floor+.21;z=BD/2+.025;w.box('painted-cream',x,x+.56,y,y+.34,z,z+.16)
   for j in range(6):
    yy=y+.04+j*.045;w.box('painted-dark',x+.06,x+.49,yy,yy+.013,z+.16,z+.174)
 w.transform=old
 return {'name':owner,'brief':brief,'width':W,'depth':D,'height':H,'bodyWidth':BW,'bodyDepth':BD,'elevation':base,'centerLocal':center,'yaw':yaw,'stories':levels,'frontAndReturnOpenings':records}
def build_near(reg):
 name='arch-kyoto-'+reg;ls=[l for l in LAY if l[0]==reg];inst=next(i for i in P['instances'] if i['model']==name);anchor=inst['position'];w=Writer();records=[]
 for j,l in enumerate(ls):
  _,tile,id,src,x,z,yaw,Wd,Dd,H,label=l;s=solids[label];assert abs(s[4]-H)<1e-6;brief=BRIEFS[(reg,id)]
  records.append(house(w,label,Wd,Dd,H,s[5],[x-anchor[0],z-anchor[2]],yaw,brief,tile*1000+id))
 path=OUT/('kyoto-'+reg+'-r16.glb.gz');r=w.save(path);r.update({'modelId':name,'file':path.name,'placement':inst,'houses':records,'collisionRecords':[solids[l[-1]]for l in ls],'source':'City of Kyoto / MLIT Project PLATEAU CC BY 4.0; measured fictional adaptation original_survey.py'})
 (OUT/(path.stem+'.json')).write_text(json.dumps(r,indent=2));print(name,r['newTriangles'],r['transferBytes'],len(records),flush=True);return r
if __name__=='__main__':
 regs=sys.argv[1:] or ['south','north','northwest','northeast','west','east','exchange','exchange-south']
 receipts=[build_near(r)for r in regs];(OUT/'near-receipt.json').write_text(json.dumps(receipts,indent=2))
