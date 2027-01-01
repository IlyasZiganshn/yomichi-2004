#!/usr/bin/env python3
"""R16 original ten buildings: individual architectural plans and construction.
Local metres, y-up, street +Z. Content-addressed CC0 photos already in R15.
No old mesh decorators, no facade-photo planes. Actual wall holes, reveals, glazing,
floors, shelves/rooms, roof volumes, gutters, service engineering; existing collisions.
"""
from pathlib import Path
import numpy as np, math, random, gzip, struct, json, hashlib, io, sys
from PIL import Image,ImageDraw,ImageFont,ImageEnhance
root=Path('../r16-base');out=Path('out');(out/'architecture').mkdir(parents=True,exist_ok=True)
ids=['arch-house1','arch-house2','arch-house3','arch-apartments','arch-inn','arch-kyodojo','arch-kyomanga','arch-kyorest','arch-flowers','arch-heiwa']
placements=json.load(open(root/'imports/placements.json'));old={x['id']:x for x in placements['models']}
src=gzip.decompress((root/'imports/architecture/kyoto-east-r15.glb.gz').read_bytes());n=struct.unpack_from('<I',src,12)[0];d=json.loads(src[20:20+n]);catalog={}
for im in d['images']:
 if 'facade-model-maps' in im.get('uri',''):
  catalog[im['name']]=im
# sources already freely released, exact filenames and SHA verified below
scans={'plaster':('painted_plaster_wall',(2,2)), 'white':('white_plaster_02',(1,1)), 'wood':('old_planks_02',(2,2)), 'cedar':('japanese_cedar_planks',(1.1,1.1)), 'roof':('grey_roof_tiles',(3,3)), 'metal':('metal_plate_02',(2,2))}
for k,(asset,_) in scans.items():
 for role in ('diff','nor_gl','arm'):
  im=catalog[asset+' '+role];sha=im['extras']['yomichiRaster']['id'];b=(root/'imports/facade-model-maps'/(sha+'.jpg')).read_bytes();assert hashlib.sha256(b).hexdigest()==sha
FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';BOLD='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def font(sz,b=False):return ImageFont.truetype(BOLD if b else FONT,sz,index=0)
def img_noise(w,h,col,seed):
 a=np.random.default_rng(seed).normal(0,2.1,(h,w,1));return Image.fromarray(np.clip(np.array(col)[None,None,:]+a,0,255).astype(np.uint8),'RGB')
def norm(x):
 x=np.asarray(x,dtype=float);return x/max(np.linalg.norm(x),1e-30)
# exact per-model old envelope from source bounds (not collision slab)
bounds={}
for id in ids:
 r=gzip.decompress((root/'imports'/old[id]['url']).read_bytes());n=struct.unpack_from('<I',r,12)[0];q=json.loads(r[20:20+n]);a=[q['accessors'][p['attributes']['POSITION']] for m in q['meshes'] for p in m['primitives']]
 bounds[id]=[np.min([a['min'] for a in a],axis=0),np.max([a['max'] for a in a],axis=0)]
class Mesh:
 def __init__(self,id):
  self.id=id;self.mat=[];self.midx={};self.arr={};self.img=[];self.tex=[];self.imgindex={};self.buf=bytearray();self.views=[];self.acc=[];self.scales={};self.plane={};self.removed=0;self.rng=random.Random(sum(map(ord,id))+2004);self.features=[]
  self.initmats()
 def append(self,raw,target=None):
  while len(self.buf)%4:self.buf.append(0)
  off=len(self.buf);self.buf.extend(raw);v={'buffer':0,'byteOffset':off,'byteLength':len(raw)}
  if target:v['target']=target
  self.views.append(v);return len(self.views)-1
 def accessor(self,a,kind,ct,target,limits=False):
  a=np.ascontiguousarray(a);v=self.append(a.tobytes(),target);row={'bufferView':v,'componentType':ct,'count':len(a),'type':kind}
  if limits:row.update(min=a.min(0).tolist(),max=a.max(0).tolist())
  self.acc.append(row);return len(self.acc)-1
 def image(self,name,img=None):
  if name in self.imgindex:return self.imgindex[name]
  if img is None:im=dict(catalog[name])
  else:
   f=io.BytesIO();img.convert('RGB').save(f,format='JPEG',quality=93,subsampling=0,optimize=True)
   im={'name':name,'mimeType':'image/jpeg','bufferView':self.append(f.getvalue())}
  self.img.append(im);self.tex.append({'source':len(self.img)-1,'sampler':0 if img is None else 1});self.imgindex[name]=len(self.tex)-1;return len(self.tex)-1
 def material(self,k,col,scan=None,rough=.86,metal=0,normal=.4,img=None,alpha=None,double=False,scale=None):
  if k in self.midx:return k
  p={'baseColorFactor':list(col),'metallicFactor':metal,'roughnessFactor':rough}
  m={'name':'R16 '+k,'pbrMetallicRoughness':p,'doubleSided':double}
  if scan:
   a,s=scans[scan];p['baseColorTexture']={'index':self.image(a+' diff')};p['metallicRoughnessTexture']={'index':self.image(a+' arm')};m['normalTexture']={'index':self.image(a+' nor_gl'),'scale':normal};m['occlusionTexture']={'index':self.image(a+' arm'),'strength':.32};self.scales[k]=scale or s
  elif img is not None:p['baseColorTexture']={'index':self.image(k,img)}
  if alpha:m['alphaMode']=alpha
  self.midx[k]=len(self.mat);self.mat.append(m);self.arr[k]={'v':[],'n':[],'uv':[],'t':[],'i':[]};return k
 def initmats(self):
  M=self.material
  M('ivory plaster',(1,.98,.92,1),'plaster',1,0,.45)
  M('warm plaster',(1,.91,.74,1),'plaster',1,0,.48)
  M('cool stucco',(.69,.77,.81,1),'plaster',1,0,.40)
  M('gray concrete',(.68,.70,.69,1),'plaster',1,0,.47)
  M('rose render',(.91,.62,.57,1),'plaster',1,0,.45)
  M('green copper tinted plaster',(.50,.70,.57,1),'plaster',1,0,.40)
  M('brick plaster',(.66,.36,.24,1),'plaster',.96,0,.45)
  M('foundation stone',(.35,.36,.35,1),'plaster',1,0,.62)
  M('natural cedar',(.84,.94,1,1),'cedar',1,0,.34)
  M('brown cedar',(.49,.62,.71,1),'cedar',.96,0,.34)
  M('weathered board',(1,.98,.91,1),'wood',1,0,.48)
  M('dark timber',(.72,.68,.66,1),'wood',1,0,.38)
  M('red-brown joinery',(.9,.58,.50,1),'wood',.96,0,.30)
  M('interior wall',(1,.99,.93,1),'plaster',1,0,.25)
  M('room timber',(1,.95,.83,1),'cedar',.92,0,.22)
  M('gray ceramic roof',(1,.98,.96,1),'roof',.91,0,.32)
  M('old roof underside',(.7,.68,.64,1),'wood',1,0,.24)
  M('roof metal',(.9,1,1,1),'metal',.88,.75,.27)
  M('worn steel',(1,1,1,1),'metal',.72,.70,.22)
  M('aluminum sash',(.36,.40,.40,1),None,.39,.72)
  M('brown aluminum',(.15,.10,.075,1),None,.48,.54)
  M('gutters',(.12,.125,.11,1),None,.75,.22)
  M('off-white appliance',(.65,.64,.57,1),None,.72,.04)
  M('black rubber',(.035,.035,.033,1),None,.98)
  M('clear glass',(.63,.73,.76,.115),None,.095,0,alpha='BLEND',double=True)
  M('frosted glass',(.52,.62,.63,1),None,.37,0)
  M('shoji paper',(.83,.79,.65,1),None,.94)
  M('cream curtain',(.76,.72,.59,1),None,.95)
  M('blue curtain',(.19,.29,.32,1),None,.96)
  M('tatami straw',(.49,.46,.28,1),None,.98)
  M('roof-dark seal',(.05,.06,.058,1),None,.87)
  M('blue sign housing',(.07,.15,.28,1),None,.65)
  M('green painted sign',(.13,.29,.22,1),None,.70)
  M('rust red sheet',(.31,.075,.055,1),None,.72)
  M('red flower petal',(.58,.06,.09,1),None,.72,double=True)
  M('white flower petal',(.84,.80,.65,1),None,.72,double=True)
  M('yellow flower petal',(.85,.55,.06,1),None,.74,double=True)
  M('leaf green',(.08,.23,.065,1),None,.90,double=True)
  M('leaf light',(.17,.34,.11,1),None,.87,double=True)
  M('book paper',(.69,.66,.58,1),None,.98)
  M('book navy',(.10,.17,.31,1),None,.83)
  M('book yellow',(.62,.41,.12,1),None,.85)
  M('book green',(.12,.32,.21,1),None,.86)
  M('book red',(.40,.10,.075,1),None,.83)
  M('bowl ceramic',(.83,.80,.72,1),None,.25)
  M('food warm',(.58,.28,.08,1),None,.83)
  M('pot terra',(.40,.19,.10,1),None,.79)
 def uv(self,k,p,n):
  ax=int(np.argmax(np.abs(n)));uax=0 if ax!=0 else 2;vax=1 if ax!=1 else 2
  sx,sy=self.scales.get(k,(1,1));return np.stack([p[:,uax]/sx,-p[:,vax]/sy],axis=1)
 def emit(self,k,p,uv,n):
  # explicit tangent handedness from UV, generated per authored face not runtime guess
  p=np.array(p,float);uv=np.array(uv,float);e1,e2=p[1]-p[0],p[2]-p[0];du,dv=uv[1]-uv[0],uv[2]-uv[0];det=du[0]*dv[1]-dv[0]*du[1]
  if abs(det)<1e-11:raise ValueError(('UV',self.id,k,p.tolist(),uv.tolist()))
  t=(e1*dv[1]-e2*du[1])/det;bt=(e2*du[0]-e1*dv[0])/det;t=norm(t-n*np.dot(n,t));tw=1 if np.dot(np.cross(n,t),bt)>=0 else -1
  o=self.arr[k];j=len(o['v']);o['v']+=p.tolist();o['n']+=[n.tolist()]*len(p);o['uv']+=uv.tolist();o['t']+=[[*t.tolist(),tw]]*len(p)
  for m in range(1,len(p)-1):o['i'] += [j,j+m,j+m+1]
 def face(self,k,pts,n=None,uv=None):
  p=np.array(pts,float);nn=norm(np.cross(p[1]-p[0],p[2]-p[0]))
  if np.linalg.norm(nn)<.9:raise ValueError(('geo',self.id,k,pts))
  if n is not None and np.dot(nn,n)<0:p=p[::-1];nn=-nn;uv=None if uv is None else uv[::-1]
  uv=self.uv(k,p,nn) if uv is None else np.array(uv,float)
  # Exact same-facing coplanar rectangles are settled by union-like partition;
  # this removes overlapped portions caused by touching construction pieces.
  ax=int(np.argmax(np.abs(nn)));others=[j for j in range(3) if j!=ax]
  if len(p)==4 and abs(nn[ax])>1-1e-10 and np.ptp(p[:,ax])<1e-8:
   u=p[:,others];xmin,ymin=u.min(0);xmax,ymax=u.max(0)
   if all((abs(x-xmin)<1e-8 or abs(x-xmax)<1e-8) and (abs(y-ymin)<1e-8 or abs(y-ymax)<1e-8) for x,y in u):
    key=(ax,1 if nn[ax]>0 else -1,round(p[0,ax],7));reg=self.plane.setdefault(key,[]);rects=[(xmin,xmax,ymin,ymax)]
    for ox0,ox1,oy0,oy1 in reg:
     new=[]
     for x0,x1,y0,y1 in rects:
      l=max(x0,ox0);r=min(x1,ox1);v=max(y0,oy0);w=min(y1,oy1)
      if r-l<1e-7 or w-v<1e-7:new.append((x0,x1,y0,y1));continue
      self.removed+=1
      for q in [(x0,l,y0,y1),(r,x1,y0,y1),(l,r,y0,v),(l,r,w,y1)]:
       if q[1]-q[0]>1e-6 and q[3]-q[2]>1e-6:new.append(q)
     rects=new
     if not rects:break
    if len(rects)==1 and all(abs(x-y)<1e-8 for x,y in zip(rects[0],(xmin,xmax,ymin,ymax))):
     reg.append(rects[0]);self.emit(k,p,uv,nn);return
    # affine UV interpolation for clipped portions; retain outward winding
    trans=np.linalg.lstsq(np.column_stack((u,np.ones(4))),uv,rcond=None)[0]
    for q in rects:
     x0,x1,y0,y1=q;z=np.zeros((4,3));z[:,ax]=p[0,ax];z[:,others]=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)];uv2=np.column_stack((z[:,others],np.ones(4)))@trans
     if np.dot(np.cross(z[1]-z[0],z[2]-z[0]),nn)<0:z=z[::-1];uv2=uv2[::-1]
     self.emit(k,z,uv2,nn);reg.append(q)
    return
  self.emit(k,p,uv,nn)
 def box(self,k,x0,x1,y0,y1,z0,z1,faces=None):
  if min(x1-x0,y1-y0,z1-z0)<1e-6:raise ValueError(('box',self.id,k,x0,x1,y0,y1,z0,z1))
  a,b,c,d=(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0);e,f,g,h=(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)
  for side,pts,n in [('b',[b,a,d,c],(0,0,-1)),('f',[e,f,g,h],(0,0,1)),('l',[a,e,h,d],(-1,0,0)),('r',[f,b,c,g],(1,0,0)),('t',[d,h,g,c],(0,1,0)),('d',[a,b,f,e],(0,-1,0))]:
   m=faces.get(side,k) if faces else k
   if m is not None:self.face(m,pts,n)
 def cylinder(self,k,a,b,r0,r1=None,N=10,caps=True):
  a=np.asarray(a,float);b=np.asarray(b,float);axis=norm(b-a);r1=r0 if r1 is None else r1
  x=norm(np.cross(axis,[0,1,0] if abs(axis[1])<.8 else [0,0,1]));y=norm(np.cross(axis,x))
  q=[]
  for i in range(N):
   rad=math.cos(i*2*math.pi/N)*x+math.sin(i*2*math.pi/N)*y;q.append((a+r0*rad,b+r1*rad,rad))
  for i in range(N):
   j=(i+1)%N;p0,p1,rad=q[i];q0,q1,rad2=q[j]
   self.face(k,[p0,q0,q1,p1],rad+rad2,[(i/N,0),((i+1)/N,0),((i+1)/N,np.linalg.norm(b-a)),(i/N,np.linalg.norm(b-a))])
  if caps:
   for center,rs,end,n in [(a,r0,0,-axis),(b,r1,1,axis)]:
    for i in range(N):
     j=(i+1)%N
     self.face(k,[center,q[i][end],q[j][end]],n)
 def signmat(self,name,text,sub,ratio=4,bg=(211,207,186),ink=(49,42,36),seed=1,vertical=False):
  h=256;w=max(120,round(h*ratio));im=img_noise(w,h,bg,seed);d=ImageDraw.Draw(im)
  d.rectangle((6,6,w-7,h-7),outline=ink,width=3)
  if vertical:
   h=im.height;sz=min(w-28,int((h-24)/len(text)))-4;f=font(sz,True)
   for j,c in enumerate(text):
    bb=d.textbbox((0,0),c,font=f);d.text(((w-(bb[2]-bb[0]))/2,12+j*(h-24)/len(text)),c,font=f,fill=ink)
  else:
   fs=min(140,int((w-36)/max(len(text),1)*.95));f=font(fs,True);bb=d.textbbox((0,0),text,font=f)
   d.text(((w-(bb[2]-bb[0]))/2,16 if sub else (h-(bb[3]-bb[1]))/2-10),text,font=f,fill=ink)
   if sub:
    ff=font(min(45,int((w-28)/max(len(sub),1)*.9)));bb=d.textbbox((0,0),sub,font=ff);d.text(((w-(bb[2]-bb[0]))/2,190),sub,font=ff,fill=ink)
  return self.material(name,(1,1,1,1),rough=.85,img=im)
 def export(self):
  pr=[];pts=[];tri=0;used=set();mr=[];remap={}
  for k,o in self.arr.items():
   if not o['i']:continue
   used.add(k);v=np.array(o['v'],'<f4');n=np.array(o['n'],'<f4');uv=np.array(o['uv'],'<f4');tan=np.array(o['t'],'<f4');idx=np.array(o['i'],'<u4');pts.append((v.min(0),v.max(0)));tri+=len(idx)//3
   m=self.mat[self.midx[k]];remap[k]=len(mr);mr.append(m)
   a={'POSITION':self.accessor(v,'VEC3',5126,34962,True),'NORMAL':self.accessor(n,'VEC3',5126,34962)}
   if m['pbrMetallicRoughness'].get('baseColorTexture'):a['TEXCOORD_0']=self.accessor(uv,'VEC2',5126,34962)
   if m.get('normalTexture'):a['TANGENT']=self.accessor(tan,'VEC4',5126,34962)
   pr.append({'attributes':a,'indices':self.accessor(idx,'SCALAR',5125,34963),'material':remap[k],'mode':4})
  lo=np.min([a[0]for a in pts],axis=0);hi=np.max([a[1]for a in pts],axis=0);oldlo,oldhi=bounds[self.id]
  if np.any(lo<oldlo-.0008) or np.any(hi>oldhi+.0008):raise ValueError(('envelope',self.id,lo.tolist(),hi.tolist(),oldlo.tolist(),oldhi.tolist()))
  # Remove unused map declarations, remap actual image/texture indexes. Every declared asset useful.
  ti=set()
  for m in mr:
   p=m['pbrMetallicRoughness']
   for a in [p.get('baseColorTexture'),p.get('metallicRoughnessTexture'),m.get('normalTexture'),m.get('occlusionTexture')]:
    if a:ti.add(a['index'])
  tr={v:j for j,v in enumerate(sorted(ti))};textures=[];images=[]
  for i in sorted(ti):
   t=self.tex[i];textures.append({'source':len(images),'sampler':t['sampler']});images.append(self.img[t['source']])
  for m in mr:
   p=m['pbrMetallicRoughness']
   for a in [p.get('baseColorTexture'),p.get('metallicRoughnessTexture'),m.get('normalTexture'),m.get('occlusionTexture')]:
    if a:a['index']=tr[a['index']]
  doc={'asset':{'version':'2.0','generator':'Yomichi R16 architectural reconstruction','extras':{'license':'Original geometry and artwork; bundled Poly Haven CC0 shared photos'}},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':self.id+' R16 complete building','mesh':0}],'meshes':[{'primitives':pr}],'materials':mr,'textures':textures,'images':images,'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497},{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}],'accessors':self.acc,'bufferViews':self.views,'buffers':[{'byteLength':len(self.buf)}]}
  j=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode();j+=b' '*((-len(j))%4);b=bytes(self.buf);b+=b'\0'*((-len(b))%4)
  raw=struct.pack('<III',0x46546c67,2,12+8+len(j)+8+len(b))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(b),0x004e4942)+b;z=gzip.compress(raw,compresslevel=9,mtime=0)
  url=old[self.id]['url'];(out/url).write_bytes(z);(out/url.removesuffix('.gz')).write_bytes(raw);sha=hashlib.sha256(raw).hexdigest()
  return {'url':url,'sourceSha256':sha,'adaptedSourceSha256':sha,'decodedBytes':len(raw),'transferBytes':len(z),'gzipSha256':hashlib.sha256(z).hexdigest(),'triangles':tri,'primitives':len(pr),'images':len(images),'bounds':[lo.tolist(),hi.tolist()],'oldBounds':[oldlo.tolist(),oldhi.tolist()],'coplanarFacePartitions':self.removed,'features':self.features}
# Building helper with actual plan and apertures, not projected onto full box.
class Build:
 def __init__(self,m,x0,x1,zb,zf,walltop,t=.17):
  self.m=m;self.x0=x0;self.x1=x1;self.zb=zb;self.zf=zf;self.top=walltop;self.t=t;self.b=m.box;self.F=m.face
 def p(self,s,u,y,d):
  if s=='f':return (u,y,self.zf-d)
  if s=='b':return (-u,y,self.zb+d)
  if s=='r':return (self.x1-d,y,-u)
  return (self.x0+d,y,u)
 def normal(self,s):return {'f':(0,0,1),'b':(0,0,-1),'r':(1,0,0),'l':(-1,0,0)}[s]
 def urange(self,s):
  return {'f':(self.x0,self.x1),'b':(-self.x1,-self.x0),'l':(self.zb+self.t,self.zf-self.t),'r':(-self.zf+self.t,-self.zb-self.t)}[s]
 def box(self,s,k,u0,u1,y0,y1,d0,d1,faceback=None):
  pts=np.array([self.p(s,u,y,d) for u in (u0,u1) for y in (y0,y1) for d in (d0,d1)]);a,b=pts.min(0),pts.max(0)
  faces=None
  if faceback:faces={ {'f':'b','b':'f','r':'l','l':'r'}[s]:faceback}
  self.b(k,a[0],b[0],a[1],b[1],a[2],b[2],faces)
 def plane(self,s,k,u0,u1,y0,y1,d,uv=None):
  self.F(k,[self.p(s,u0,y0,d),self.p(s,u1,y0,d),self.p(s,u1,y1,d),self.p(s,u0,y1,d)],self.normal(s),uv)
 def wall(self,s,holes,outer='ivory plaster',lower=None,lowerH=.95,y0=.16,y1=None):
  y1=self.top if y1 is None else y1;u0,u1=self.urange(s);holes=list(holes)
  for a,b,c,d,*_ in holes:
   assert a>=u0-1e-7 and b<=u1+1e-7 and c>=y0-1e-7 and d<=y1+1e-7 and b>a and d>c, (self.m.id,s,'hole',a,b,c,d,u0,u1,y0,y1)
  ys=sorted({y0,y1,*[j for h in holes for j in h[2:4]],*([lowerH] if lower and y0<lowerH<y1 else [])});xs=sorted({u0,u1,*[j for h in holes for j in h[:2]]})
  for a,b in zip(xs,xs[1:]):
   for c,d in zip(ys,ys[1:]):
    if any(h[0]-1e-8<(a+b)/2<h[1]+1e-8 and h[2]-1e-8<(c+d)/2<h[3]+1e-8 for h in holes):continue
    k=lower if lower and (c+d)/2<lowerH else outer
    self.box(s,k,a,b,c,d,0,self.t,'interior wall')
  # Actual building structure surfaces (trim not replacing a wall).
 def foundation(self):
  self.b('foundation stone',self.x0-.018,self.x1+.018,0,.158,self.zb-.018,self.zf+.018)
 def floor(self,y,k='room timber',h=.075):
  self.b(k,self.x0+self.t,self.x1-self.t,y,y+h,self.zb+self.t,self.zf-self.t)
 def ceiling(self,y):
  self.b('interior wall',self.x0+self.t,self.x1-self.t,y,y+.065,self.zb+self.t,self.zf-self.t)
 def window(self,s,u0,u1,y0,y1,kind='sliding',frame='brown aluminum',panes=2,sill=True,minor=False):
  w=u1-u0;h=y1-y0;t=.052 if minor else .067
  # frame inside the actual hole; sill/reveal extends by 3-8 cm
  for a,b,c,d in [(u0,u0+t,y0,y1),(u1-t,u1,y0,y1),(u0+t,u1-t,y0,y0+t),(u0+t,u1-t,y1-t,y1)]:
   self.box(s,frame,a,b,c,d,-.019,.138)
  if sill:
   self.box(s,'foundation stone' if frame=='aluminum sash' else frame,u0-.045,u1+.045,y0-.035,y0-.005,-.095,.07)
  for j in range(1,panes):
   u=u0+t+(w-2*t)*j/panes;self.box(s,frame,u-.020,u+.02,y0+t,y1-t,.027,.125)
  glass='frosted glass' if kind=='frost' else 'clear glass'
  for j in range(panes):
   a=u0+t+(w-2*t)*j/panes+(0.023 if j else .002);b=u0+t+(w-2*t)*(j+1)/panes-(.023 if j<panes-1 else .002)
   if kind=='shoji':
    self.plane(s,'clear glass',a,b,y0+t+.003,y1-t-.003,.071)
    self.box(s,'shoji paper',a,b,y0+t+.025,y1-t-.025,.22,.239)
    for h0 in np.linspace(y0+t+.1,y1-t-.1,4):self.box(s,'natural cedar',a,b,h0-.01,h0+.01,.202,.218)
    for x in (a+(b-a)/3,a+2*(b-a)/3):self.box(s,'natural cedar',x-.012,x+.012,y0+t,y1-t,.199,.219)
   else:
    self.plane(s,glass,a,b,y0+t+.003,y1-t-.003,.071)
    if kind=='curtain' and j==0:
     self.curtain(s,'cream curtain',a+.021,b-.012,y0+t+.03,y1-t-.02,.28)
  if kind=='lattice':
   for u in np.arange(u0+t+.09,u1-t-.03,.115):
    self.box(s,'dark timber',u-.021,u+.021,y0+.04,y1-.04,-.068,-.025)
   self.box(s,'dark timber',u0,u1,y0+h*.52-.026,y0+h*.52+.026,-.081,-.044)
  if kind in ('sliding','curtain','shoji') and w>1:
   u=u0+w*.50+.065;self.box(s,frame,u-.022,u+.022,y0+h*.45,y0+h*.45+.12,-.034,-.020)
 def curtain(self,s,k,u0,u1,y0,y1,depth):
  n=14
  for i in range(n):
   a=u0+(u1-u0)*i/n;b=u0+(u1-u0)*(i+1)/n;d0=depth+.025*math.sin(i*math.pi/2);d1=depth+.025*math.sin((i+1)*math.pi/2)
   self.F(k,[self.p(s,a,y0,d0),self.p(s,b,y0,d1),self.p(s,b,y1,d1),self.p(s,a,y1,d0)],self.normal(s),[(i/n,1),((i+1)/n,1),((i+1)/n,0),(i/n,0)])
 def door(self,s,u0,u1,y0,y1,kind='timber',frame='dark timber',recess=.15):
  t=.065;h=y1-y0;w=u1-u0
  for a,b,c,d in [(u0,u0+t,y0,y1),(u1-t,u1,y0,y1),(u0+t,u1-t,y1-t,y1)]:
   self.box(s,frame,a,b,c,d,-.018,.20)
  self.box(s,'foundation stone',u0-.06,u1+.06,y0-.035,y0+.023,-.14,.19)
  if kind=='glass':
   self.box(s,frame,u0+t,u1-t,y0+.025,y0+.26,recess,recess+.052)
   self.box(s,frame,u0+t,u1-t,y1-.35,y1-t,recess,recess+.05)
   self.plane(s,'clear glass',u0+t+.015,u1-t-.015,y0+.27,y1-.36,recess+.029)
   self.box(s,frame,u0+w*.53-.018,u0+w*.53+.018,y0+.26,y1-.35,recess-.009,recess+.035)
  elif kind=='lattice':
   self.box(s,'room timber',u0+t,u1-t,y0+.03,y0+.7,recess+.018,recess+.1)
   self.plane(s,'clear glass',u0+t+.012,u1-t-.012,y0+.714,y1-t-.012,recess+.087)
   for u in np.arange(u0+t+.06,u1-t-.02,.125):self.box(s,'dark timber',u-.023,u+.023,y0+.7,y1-t,recess-.04,recess+.024)
   self.box(s,frame,u0+t,u1-t,y0+h*.52-.035,y0+h*.52+.035,recess-.055,recess+.021)
  else:
   self.box(s,'natural cedar' if kind=='timber' else 'worn steel',u0+t,u1-t,y0+.025,y1-t,recess,recess+.062)
   if kind=='timber':
    for y in [y0+.36,y0+h*.43,y1-.45]:self.box(s,'dark timber',u0+t+.02,u1-t-.02,y-.018,y+.018,recess-.016,recess-.003)
  self.box(s,'aluminum sash',u1-.20,u1-.14,y0+.89,y0+1.05,recess-.056,recess-.005)
 def sign(self,s,u0,u1,y0,y1,d,text,sub='',bg=(214,207,184),ink=(59,44,32),vert=False):
  k=self.m.signmat('Original sign '+text,text,sub,(u1-u0)/(y1-y0),bg,ink,sum(map(ord,text)),vert)
  self.box(s,'dark timber',u0-.028,u1+.028,y0-.024,y1+.024,d+.004,d+.056)
  self.plane(s,k,u0,u1,y0,y1,d,[(0,1),(1,1),(1,0),(0,0)])
 def noren(self,s,u0,u1,y0,y1,depth,text='',color=(32,58,73),ink=(230,220,190)):
  # actual four individual cloth panels, gently waved, with distinct hems
  k=self.m.signmat('Original noren '+text,text or ' ', '', (u1-u0)/(y1-y0),color,ink,721+len(text))
  self.m.mat[self.m.midx[k]]['doubleSided']=True
  for k0 in range(4):
   a=u0+(u1-u0)*k0/4+.006;b=u0+(u1-u0)*(k0+1)/4-.006
   for j in range(4):
    x=a+(b-a)*j/4;xx=a+(b-a)*(j+1)/4;d0=depth+.032*math.sin(j*math.pi/2);d1=depth+.032*math.sin((j+1)*math.pi/2)
    self.F(k,[self.p(s,x,y0+.01*math.sin(j),d0),self.p(s,xx,y0+.01*math.sin(j+1),d1),self.p(s,xx,y1,d1),self.p(s,x,y1,d0)],self.normal(s),[((k0+j/4)/4,1),((k0+(j+1)/4)/4,1),((k0+(j+1)/4)/4,0),((k0+j/4)/4,0)])
  self.m.cylinder('dark timber',self.p(s,u0-.045,y1+.025,depth),self.p(s,u1+.045,y1+.025,depth),.024,N=8)
 def ac(self,s,u,yy,d=-.27):
  w=.72;h=.46;self.box(s,'worn steel',u-w/2,u+w/2,yy-.06,yy-.02,d-.015,.01)
  self.box(s,'off-white appliance',u-w/2,u+w/2,yy,yy+h,d,d+.24)
  # vent opening represented by inset dark grille and blade assembly, depth visible
  self.box(s,'black rubber',u-.298,u+.028,yy+.07,yy+.395,d-.009,d-.001)
  for j in range(10):
   self.box(s,'off-white appliance',u-.30,u+.03,yy+.08+j*.031,yy+.088+j*.031,d-.027,d-.011)
  for j in range(4):
   self.box(s,'black rubber',u+.10,u+.29,yy+.115+j*.058,yy+.122+j*.058,d-.007,d-.001)
  self.m.cylinder('gutters',self.p(s,u+.30,yy+h-.09,d+.17),self.p(s,u+.41,yy+h+.13,-.028),.014,N=6)
  self.m.cylinder('gutters',self.p(s,u+.41,yy+h+.13,-.028),self.p(s,u+.41,yy+h+.47,-.028),.014,N=6)
 def meter(self,s,u,yy):
  self.box(s,'off-white appliance',u-.16,u+.16,yy,yy+.33,-.12,-.01)
  self.box(s,'black rubber',u-.10,u+.1,yy+.12,yy+.24,-.126,-.121)
  self.box(s,'frosted glass',u-.09,u+.09,yy+.13,yy+.23,-.132,-.127)
  self.m.cylinder('gutters',self.p(s,u,yy,-.05),self.p(s,u,.27,-.05),.025,N=8)
 def downpipe(self,s,u,yhi,ylo=.26):
  self.m.cylinder('gutters',self.p(s,u,yhi,-.076),self.p(s,u,ylo,-.076),.036,N=9)
  self.m.cylinder('gutters',self.p(s,u,ylo,-.076),self.p(s,u+.07,ylo-.09,-.12),.037,N=9)
  for yy in np.arange(ylo+.3,yhi-.15,1.18):self.box(s,'worn steel',u-.052,u+.052,yy-.018,yy+.018,-.12,-.019)
 def rail(self,s,u0,u1,ybase,depth,h=.91):
  self.m.cylinder('worn steel',self.p(s,u0,ybase+h,depth),self.p(s,u1,ybase+h,depth),.024,N=8)
  self.m.cylinder('worn steel',self.p(s,u0,ybase+.15,depth),self.p(s,u1,ybase+.15,depth),.014,N=8)
  for u in np.linspace(u0,u1,max(3,int((u1-u0)/.125)+1)):
   self.m.cylinder('worn steel',self.p(s,u,ybase+.035,depth),self.p(s,u,ybase+h-.018,depth),.014,N=6)
 def balcony(self,s,u0,u1,y,depth=.65,rail='worn steel'):
  self.box(s,'gray concrete',u0,u1,y-.15,y,-depth,-.008)
  self.rail(s,u0+.034,u1-.034,y,-depth+.037)
  for a in (u0+.04,u1-.04):
   self.m.cylinder('worn steel',self.p(s,a,y+.91,-depth+.04),self.p(s,a,y+.91,-.04),.024,N=7)
   for d in np.linspace(-depth+.08,-.04,5):
    self.m.cylinder('worn steel',self.p(s,a,y+.04,d),self.p(s,a,y+.89,d),.012,N=6)
 def step(self,s,u0,u1,y=.12,d=-.30):
  self.box(s,'foundation stone',u0,u1,.001,y,d,-.005)
 def trim_band(self,s,u0,u1,y,k='dark timber',h=.10,depth=.065):
  self.box(s,k,u0,u1,y,y+h,-depth,-.002)
 def room_partition(self,x,y,z0,z1,h=2.3,t=.12):self.b('interior wall',x,x+t,y,y+h,z0,z1)
 def table(self,cx,cz,y=.23,w=1.0,d=.66,h=.64):
  B=self.b;B('room timber',cx-w/2,cx+w/2,y+h-.045,y+h,cz-d/2,cz+d/2)
  for x in (cx-w/2+.08,cx+w/2-.08):
   for z in (cz-d/2+.07,cz+d/2-.07):B('dark timber',x-.023,x+.023,y,y+h-.05,z-.023,z+.023)
 def stool(self,x,z,y=.22):
  self.m.cylinder('room timber',(x,y+.40,z),(x,y+.446,z),.17,N=14)
  for dx,dz in [(-.095,-.095),(.095,-.095),(.095,.095),(-.095,.095)]:self.m.cylinder('dark timber',(x+dx,y,z+dz),(x+dx*.85,y+.40,z+dz*.85),.017,N=6)
 def bookshelf(self,x0,x1,y,z0,z1,rows=4,height=1.60,depth=.22):
  B=self.b;B('room timber',x0,x0+.036,y,y+height,z0,z1);B('room timber',x1-.036,x1,y,y+height,z0,z1)
  B('dark timber',x0+.036,x1-.036,y,y+height,z0,z0+.018)
  for j in range(rows+1):
   yy=y+j*(height-.035)/rows;B('room timber',x0+.036,x1-.036,yy,yy+.027,z0+.019,z1)
   if j==rows:break
   xx=x0+.045
   while xx<x1-.12:
    w=self.m.rng.uniform(.041,.075);hh=self.m.rng.uniform(.18,.27);k=self.m.rng.choice(['book navy','book yellow','book green','book red','book paper'])
    B(k,xx,xx+w,yy+.029,yy+.029+hh,z0+.04,z1-.012);xx+=w+.006
 def room_furniture(self,y=.23):
  self.table((self.x0+self.x1)*.5,self.zf-1.25,y,w=1.4,d=.65)
  self.stool((self.x0+self.x1)*.5,self.zf-1.8,y)
  x0=self.x0+self.t+.15;self.bookshelf(x0,min(x0+1.45,self.x1-.3),y,self.zb+.25,self.zb+.55,rows=3,height=1.45)
 # Japanese roofs, actual cross-section geometry with eaves and ridge.
 def roof_gable(self,eave,ridge,axis='x',ex=.34,front=None,back=None,mat='gray ceramic roof',tile=True,gablemat='ivory plaster'):
  x0=self.x0-ex;x1=self.x1+ex;z0=self.zb-ex if back is None else back;z1=self.zf+ex if front is None else front
  F=self.F;B=self.b;M=self.m
  if axis=='x':
   u0,u1=x0,x1;v0,v1=z0,z1;vc=(v0+v1)/2;pt=lambda u,v,y:(u,y,v);crosswidth=x1-x0;gablepoints=[[(self.x0,eave,self.zb),(self.x0,ridge,vc),(self.x0,eave,self.zf)],[(self.x1,eave,self.zf),(self.x1,ridge,vc),(self.x1,eave,self.zb)]]
  else:
   u0,u1=z0,z1;v0,v1=x0,x1;vc=(v0+v1)/2;pt=lambda u,v,y:(v,y,u);crosswidth=z1-z0;gablepoints=[[(self.x0,eave,self.zb),(vc,ridge,self.zb),(self.x1,eave,self.zb)],[(self.x1,eave,self.zf),(vc,ridge,self.zf),(self.x0,eave,self.zf)]]
  for pp in gablepoints:F(gablemat,pp)
  # actual pitched solid roof with visible outer underside, physical ceramic scallops.
  Nu=max(6,math.ceil((u1-u0)/.285))*4 if tile else max(5,math.ceil((u1-u0)/.18))*3
  for ve in (v0,v1):
   Nv=max(5,math.ceil(abs(vc-ve)/.34))*2
   # relief waves in 2 axes; one continuous surface, no overlapping tile planes.
   def rpoint(i,j):
    u=u0+(u1-u0)*i/Nu;t=j/Nv;v=ve+(vc-ve)*t;yy=eave+(ridge-eave)*t
    if tile:
     yy+=.022*(1-math.cos(2*math.pi*i/4))/2+.014*(1-math.cos(2*math.pi*j/2))/2
    else:yy+=.008*(1-math.cos(2*math.pi*i/3))/2
    return pt(u,v,yy)
   for i in range(Nu):
    for j in range(Nv):
     p=[rpoint(i,j),rpoint(i+1,j),rpoint(i+1,j+1),rpoint(i,j+1)]
     # use two triangle planes for real warped surface, metric orientation through normal
     F(mat,[p[0],p[1],p[2]],(0,1,0));F(mat,[p[0],p[2],p[3]],(0,1,0))
   # underside is real sloped volume, with wood soffit on lower surface.
   p=[pt(u0,ve,eave-.09),pt(u1,ve,eave-.09),pt(u1,vc,ridge-.09),pt(u0,vc,ridge-.09)]
   F('old roof underside',p,(0,-1,0))
   for i in range(Nu):
    a=rpoint(i,0);b=rpoint(i+1,0);F(mat,[a,b,(b[0],b[1]-.09,b[2]),(a[0],a[1]-.09,a[2])])
   for i in (0,Nu):
    for j in range(Nv):
     a=rpoint(i,j);b=rpoint(i,j+1);F(mat,[a,b,(b[0],b[1]-.09,b[2]),(a[0],a[1]-.09,a[2])])
   # exposed rafter tails under eave, each distinct end and spacing.
   for u in np.arange(u0+.12,u1-.09,.45):
    a=pt(u,ve,eave-.135);b=pt(u,ve+math.copysign(.34,vc-ve),eave-.03)
    M.cylinder('dark timber',a,b,.038,N=4)
   # metal gutter line just underneath each eave. Kept inside roof footprint.
   a=pt(u0+.08,ve,eave-.105);b=pt(u1-.08,ve,eave-.105)
   M.cylinder('gutters',a,b,.042,N=9)
  # Individual ridge cap segments, with modest curvature, authentic geometry.
  for u in np.arange(u0+.08,u1-.06,.285):
   end=min(u+.276,u1-.06)
   if end-u>.02:M.cylinder(mat,pt(u,vc,ridge+.015),pt(end,vc,ridge+.015),.071,N=10)
 def roof_flat(self,y,ex=.17,parapet=.35):
  B=self.b;x0=self.x0-ex;x1=self.x1+ex;z0=self.zb-ex;z1=self.zf+ex
  B('gray concrete',x0,x1,y-.17,y,z0,z1)
  B('roof-dark seal',x0+.035,x1-.035,y+.002,y+.018,z0+.035,z1-.035)
  for a,b,c,d in [(x0,x1,z0,z0+.11),(x0,x1,z1-.11,z1),(x0,x0+.11,z0+.11,z1-.11),(x1-.11,x1,z0+.11,z1-.11)]:
   B('ivory plaster',a,b,y,y+parapet,c,d);B('worn steel',a-.013,b+.013,y+parapet,y+parapet+.025,c-.013,d+.013)
 def roof_hip(self,eave,ridge,ex=.35):
  x0,x1=self.x0-ex,self.x1+ex;z0,z1=self.zb-ex,self.zf+ex;cx=(x0+x1)/2;cz=(z0+z1)/2;dx=(x1-x0)*.22
  # Long ridge with four physical pitched faces, fascia and underside.
  A=(x0,eave,z0);B=(x1,eave,z0);C=(x1,eave,z1);D=(x0,eave,z1);E=(cx-dx,ridge,cz);F=(cx+dx,ridge,cz)
  for p in [[A,B,F,E],[B,C,F],[C,D,E,F],[D,A,E]]:
   self.F('gray ceramic roof',p,(0,1,0));self.F('old roof underside',[(x,y-.095,z)for x,y,z in p],(0,-1,0))
  for a,b in [(A,B),(B,C),(C,D),(D,A)]:
   self.F('gray ceramic roof',[a,b,(b[0],b[1]-.095,b[2]),(a[0],a[1]-.095,a[2])])
   self.m.cylinder('gutters',(a[0],a[1]-.148,a[2]),(b[0],b[1]-.148,b[2]),.046,N=10)
  for a,b in [(A,E),(D,E),(B,F),(C,F),(E,F)]:self.m.cylinder('gray ceramic roof',(a[0],a[1]+.025,a[2]),(b[0],b[1]+.025,b[2]),.06,N=10)
 def canopy(self,s,u0,u1,y,depth=.55,kind='gray ceramic roof',rise=.18):
  # Pitched genuinely roofed porch, two outer caps, soffit, rain gutter and rafter tails.
  d0=-depth;d1=-.012;F=self.F;M=self.m
  A=self.p(s,u0,y,d0);B=self.p(s,u1,y,d0);C=self.p(s,u1,y+rise,d1);D=self.p(s,u0,y+rise,d1)
  F(kind,[A,B,C,D],(0,1,0));F('old roof underside',[(x,yy-.07,z)for x,yy,z in (A,B,C,D)],(0,-1,0))
  for a,b in [(A,B),(B,C),(C,D),(D,A)]:F(kind,[a,b,(b[0],b[1]-.07,b[2]),(a[0],a[1]-.07,a[2])])
  M.cylinder('gutters',(A[0],A[1]-.065,A[2]),(B[0],B[1]-.065,B[2]),.031,N=8)
  for u in np.arange(u0+.15,u1-.1,.48):
   M.cylinder('dark timber',self.p(s,u,y-.11,d0+.06),self.p(s,u,y+rise-.08,d1),.03,N=4)
# Individual designs
def house1(m):
 b=Build(m,-2.52,2.52,-6.10,-.47,4.70);b.foundation();b.floor(.18);b.floor(2.53);b.ceiling(2.45);b.ceiling(4.62)
 f=[(-2.07,-.43,.16,2.20),(.04,2.02,.71,2.02),(-1.87,-.43,3.04,4.22),(.24,1.90,3.09,4.25)]
 b.wall('f',f,'ivory plaster','weathered board',1.07)
 b.door('f',*f[0],kind='lattice');b.window('f',*f[1],'curtain',panes=2);b.window('f',*f[2],'shoji',frame='dark timber');b.window('f',*f[3],'sliding')
 b.step('f',-2.13,-.37,.13,-.35);b.canopy('f',-2.34,2.31,2.32,.40,'gray ceramic roof',.16)
 for s,holes in [('l',[(-5.32,-3.98,.91,2.04),(-2.65,-1.25,3.07,4.08)]),('r',[(1.33,2.74,.80,1.92),(3.61,5.34,3.10,4.21)]),('b',[(-1.85,-.63,.75,1.94),(.33,1.83,.16,2.11),(-1.82,-.51,3.05,4.12),(.4,1.95,3.06,4.22)])]:
  b.wall(s,holes,'ivory plaster','weathered board',.86)
  for i,h in enumerate(holes):
   if h[2]<.2:b.door(s,*h,kind='metal',frame='brown aluminum')
   else:b.window(s,*h,'frost' if s=='l' and i==0 else 'curtain')
 b.roof_gable(4.70,5.48,'z',.26,front=-.07,back=-6.37)
 b.downpipe('f',2.35,2.28);b.downpipe('b',-2.36,4.59);b.meter('f',-.16,1.35);b.ac('r',3.00,.32,-.22)
 b.room_partition(.15,.255,-5.86,-2.72,2.17);b.room_furniture(.255);b.room_furniture(2.605)
 m.features=['narrow two-storey plaster house with front-facing gable, independent side service and privacy windows, lattice genkan, sliding shoji, living room layers, real roof relief and soffits, meter and AC']
def house2(m):
 b=Build(m,-2.48,2.48,-7.23,-.78,5.02);b.foundation();b.floor(.18);b.floor(2.70);b.ceiling(2.62);b.ceiling(4.93)
 f=[(-2.05,-.79,.16,2.26),(-.28,1.96,.62,2.18),(-1.94,-.43,3.12,4.46),(.18,2.03,2.88,4.47)]
 b.wall('f',f,'warm plaster','brown cedar',.76)
 b.door('f',*f[0],kind='timber');b.window('f',*f[1],'curtain',frame='aluminum sash',panes=3);b.window('f',*f[2],'sliding',frame='aluminum sash');b.window('f',*f[3],'curtain',frame='aluminum sash')
 b.step('f',-2.18,-.65,.13,-.42);b.canopy('f',-2.25,-.59,2.44,.64,'roof metal',.13);b.balcony('f',-.12,2.19,2.75,.64)
 # actual sliding shutter boxes along one residential window
 b.box('f','weathered board',-1.94-.28,-1.94-.012,3.10,4.48,-.08,-.015)
 for s,h in [('l',[(-6.47,-5.35,.84,2.01),(-4.52,-2.81,.80,2.02),(-5.75,-4.38,3.04,4.29),(-2.76,-1.54,3.20,4.45)]),('r',[(1.60,2.75,.92,2.11),(4.72,6.36,.65,1.93),(1.63,3.0,3.19,4.28),(4.71,6.29,3.06,4.26)]),('b',[(-1.88,-.68,.81,2.0),(.38,1.62,.16,2.19),(-1.9,-.41,3.15,4.4),(.44,1.83,3.21,4.45)])]:
  b.wall(s,h,'warm plaster','brown cedar',.68)
  for i,o in enumerate(h):
   if o[2]<.2:b.door(s,*o,kind='metal',frame='brown aluminum')
   else:b.window(s,*o,'frost' if i==0 and s=='r' else 'curtain',frame='aluminum sash')
 b.roof_hip(5.02,6.35,.25);b.downpipe('f',-2.33,4.91);b.downpipe('b',2.30,4.91)
 b.ac('f',1.78,2.93,-.27);b.meter('l',-2.08,1.15)
 b.room_partition(-.25,.255,-7.02,-3.65,2.34);b.room_partition(-.25,2.775,-7.02,-3.65,2.12);b.room_furniture(.255);b.room_furniture(2.775)
 # balcony drying bar along eaves, laundry detail absent human
 m.cylinder('worn steel',(-.01,4.34,-.42),(1.97,4.34,-.42),.014,N=8)
 m.features=['hip-roof Showa family home, projecting timber/metal genkan porch, second-floor working balcony and drying bar, aluminum sash windows, side utility/AC, different rear service apertures']
def house3(m):
 b=Build(m,-4.21,4.21,-9.02,-.75,5.05,t=.22);b.foundation();b.floor(.20,'room timber');b.floor(2.65);b.ceiling(2.55);b.ceiling(4.97)
 f=[(-3.55,-1.45,.16,2.40),(-.73,3.45,.46,2.34),(-3.55,-.75,3.05,4.55),(.25,3.45,2.82,4.57)]
 b.wall('f',f,'cool stucco','gray concrete',.47)
 b.door('f',*f[0],kind='glass',frame='aluminum sash');b.window('f',*f[1],'sliding',frame='aluminum sash',panes=4);b.window('f',*f[2],'curtain',frame='aluminum sash',panes=2);b.window('f',*f[3],'curtain',frame='aluminum sash',panes=3)
 b.step('f',-3.68,-1.31,.15,-.45)
 # modern studio's split facade, genuinely raised concrete piers and cantilever balcony.
 b.box('f','gray concrete',-4.10,-3.75,.19,4.95,-.16,-.01);b.box('f','gray concrete',-.56,-.21,.19,4.95,-.13,-.01);b.box('f','gray concrete',3.62,4.05,.19,4.95,-.14,-.01)
 b.balcony('f',.00,3.68,2.73,.62);b.trim_band('f',-3.75,-.56,2.51,'gray concrete',.17,.48)
 for s,h in [('r',[(1.49,3.51,.60,2.26),(5.39,7.34,.73,2.22),(1.63,3.71,3.01,4.52),(5.36,7.52,3.02,4.34)]),('l',[(-7.65,-5.22,.16,2.22),(-4.46,-2.08,.90,2.14),(-7.55,-5.15,3.08,4.37),(-3.72,-1.56,3.08,4.41)]),('b',[(-3.38,-.90,.16,2.21),(.03,3.39,.66,2.25),(-3.46,-.88,3.11,4.36),(.22,3.39,3.09,4.40)])]:
  b.wall(s,h,'cool stucco','gray concrete',.47)
  for o in h:
   if o[2]<.2:b.door(s,*o,kind='metal',frame='aluminum sash')
   else:b.window(s,*o,'curtain' if s!='r' else 'sliding',frame='aluminum sash',panes=2)
 b.roof_flat(5.05,.22,.32);b.ac('r',4.58,.48,-.24);b.ac('l',-4.95,2.90,-.24);b.meter('l',-3.45,1.31);b.downpipe('r',8.02,5.04)
 b.room_partition(-1.25,.28,-8.78,-2.78,2.26);b.room_partition(-1.25,2.73,-8.78,-2.78,2.20)
 # actual studio desk and shelf, worktable and boxes inside, no figures
 for cx in (-2.5,1.0,2.6):b.table(cx,b.zf-1.56,.275,w=1.35,d=.7)
 b.bookshelf(-3.82,-1.48,.275,-8.60,-8.21,rows=4,height=1.78);b.room_furniture(2.725)
 m.features=['modern 1990s concrete/glass studio, asymmetric piers and recessed glazed wall, actual workbenches and books, flat roof parapet, aluminum balcony, rear and side service openings']
def apartments(m):
 b=Build(m,-5.58,5.58,-9.10,-1.05,4.91);b.foundation();b.floor(.18);b.floor(2.55);b.ceiling(2.47);b.ceiling(4.83)
 # real three-room gallery plans, repeated unit typology but varied windows/doors and engineering.
 centers=[-3.65,0,3.65]
 f=[]
 for c in centers:
  f.extend([(c-.98,c-.07,.16,2.15),(c+.21,c+1.24,.82,2.07),(c-.98,c-.07,2.625,4.56),(c+.21,c+1.24,3.16,4.54)])
 b.wall('f',f,'warm plaster','gray concrete',.73)
 for i,o in enumerate(f):
  if i%4 in (0,2):b.door('f',*o,kind='metal',frame='aluminum sash')
  else:b.window('f',*o,'curtain',frame='aluminum sash')
 # continuous second-level real gallery, door landing, floor plate, guard and exterior stair.
 b.balcony('f',-5.36,5.36,2.57,.82)
 # exterior stair at right end (within roof envelope); actual stringers, step treads, continuous rail.
 xstart=4.48;xend=5.24
 for j in range(12):
  y=j*2.55/12;z=-.27-(j*.057);b.b('gray concrete',xstart,xend,y,y+.105,z,z+.18)
 # Stair converted to a realistic short flight running along right side, for view from lane.
 for j in range(13):
  z=-8.64+j*.50;y=j*2.55/13;b.b('gray concrete',5.60,5.98,y,y+.12,z,z+.47)
  m.cylinder('worn steel',(5.965,y+.12,z+.11),(5.965,y+1.02,z+.11),.017,N=6)
 m.cylinder('worn steel',(5.97,.92,-8.60),(5.97,3.48,-2.12),.026,N=9)
 # Rear window units with individual balcony rail and drying supports.
 h=[]
 for c in centers:
  h.extend([(c-1.20,c+1.17,.68,2.08),(c-1.21,c+1.20,2.81,4.35)])
 b.wall('b',h,'warm plaster','gray concrete',.62)
 for i,o in enumerate(h):b.window('b',*o,'curtain',frame='aluminum sash',panes=3)
 # front/rear gable and side windows.
 for s,h2 in [('l',[(-7.45,-5.22,.89,1.97),(-3.93,-2.11,.84,2.08),(-7.43,-5.32,3.16,4.48),(-3.85,-2.0,3.17,4.47)]),('r',[(2.12,3.93,.86,2.0),(5.12,7.39,.85,2.10),(2.16,3.91,3.14,4.38),(5.13,7.34,3.18,4.46)])]:
  b.wall(s,h2,'warm plaster','gray concrete',.68)
  for o in h2:b.window(s,*o,'frost' if o[2]<1.0 and s=='r' else 'curtain',frame='aluminum sash')
 # low hipped apartment roof and face engineering.
 b.roof_hip(4.91,5.65,.23)
 for i,c in enumerate(centers):
  for y in (.29,2.74):b.ac('f',c+1.45,y,-.23)
  b.meter('f',c-.02,.96)
  b.box('f','worn steel',c-.85,c-.36,.91,1.09,-.09,-.009)
  b.room_partition(c-1.63,.255,-8.82,-1.28,2.17);b.room_partition(c-1.63,2.625,-8.82,-1.28,2.14)
  b.table(c,-2.28,.255,w=1.1);b.stool(c,-2.82,.255);b.table(c,-2.28,2.625,w=1.1);b.stool(c,-2.82,2.625)
 b.downpipe('f',-5.35,4.82);b.downpipe('b',5.34,4.82)
 m.features=['six rented flats on two floors, functional street gallery, individual door/window units, real slab and rail, exterior side stair, multiple utility meters and AC, hipped roof, furnished units and rear sash windows']
def inn(m):
 b=Build(m,-3.27,3.27,-4.74,-.63,2.58);b.foundation();b.floor(.18,'room timber');b.ceiling(2.49)
 f=[(-2.98,-1.16,.54,2.20),(-.87,.82,.16,2.23),(1.16,2.98,.52,2.21)]
 b.wall('f',f,'ivory plaster','weathered board',1.01)
 b.window('f',*f[0],'lattice',frame='dark timber',panes=2);b.door('f',*f[1],kind='lattice',frame='dark timber');b.window('f',*f[2],'shoji',frame='dark timber')
 b.step('f',-1.02,.98,.13,-.35)
 b.canopy('f',-3.53,3.53,2.19,.56,'gray ceramic roof',.17)
 b.noren('f',-.91,.85,1.47,2.14,-.39,'旅館')
 b.sign('f',-1.04,1.03,2.34,2.53,-.29,'さくら旅館','',bg=(166,129,88),ink=(49,36,26))
 for s,h in [('l',[(-4.10,-2.97,.62,2.16),(-2.39,-1.08,.54,2.18)]),('r',[(1.02,2.23,.52,2.17),(2.92,4.09,.66,2.17)]),('b',[(-2.94,-1.29,.62,2.17),(-.88,.66,.16,2.17),(1.15,2.96,.68,2.18)])]:
  b.wall(s,h,'ivory plaster','weathered board',1.04)
  for o in h:
   if o[2]<.2:b.door(s,*o,kind='lattice')
   else:b.window(s,*o,'shoji',frame='dark timber')
 b.roof_gable(2.58,3.77,'x',.31,front=-.065,back=-5.08)
 b.downpipe('f',3.12,2.17);b.downpipe('b',-3.04,2.49)
 # rooms separated; actual tatami surfaces with border and low tables behind lattice.
 b.room_partition(-.96,.255,-4.52,-1.84,2.19);b.room_partition(.88,.255,-4.52,-1.84,2.19)
 for x0,x1 in [(-3.01,-1.08),(1.03,3.01)]:
  for i in range(2):
   for j in range(2):
    xe=x0+(x1-x0)*i/2;ze=-4.33+j*1.44;b.b('tatami straw',xe+.01,xe+(x1-x0)/2-.01,.259,.28,ze,ze+1.37)
  b.table((x0+x1)/2,-2.76,.28,w=.93,d=.63,h=.28)
 m.features=['one-storey traditional ryokan terminating east street: three-bay timber front, recessed lattice genkan and shoji, hanging noren, ceramic gabled roof, tatami rooms and low tables, side privacy and rear doors']
def dojo(m):
 b=Build(m,-4.06,4.06,-7.96,-.58,4.06,t=.20);b.foundation();b.floor(.18);b.ceiling(3.96)
 f=[(-3.62,-1.91,.73,2.32),(-1.35,1.31,.16,2.55),(1.78,3.57,.73,2.32),(-3.54,-.99,2.92,3.66),(.92,3.55,2.92,3.66)]
 b.wall('f',f,'ivory plaster','weathered board',1.08)
 for i,o in enumerate(f):
  if i==1:b.door('f',*o,kind='lattice',frame='dark timber')
  else:b.window('f',*o,'shoji' if i in (3,4) else 'lattice',frame='dark timber',panes=3)
 b.step('f',-1.58,1.54,.15,-.32);b.canopy('f',-1.75,1.75,2.64,.49,'gray ceramic roof',.22)
 b.sign('f',-1.20,1.18,2.72,2.98,-.16,'北橋道場','',bg=(178,151,108),ink=(48,42,29))
 for s,h in [('l',[(-7.35,-5.48,1.69,3.13),(-4.95,-3.14,1.69,3.13),(-2.84,-1.2,1.69,3.13)]),('r',[(1.18,2.85,1.70,3.16),(3.19,4.93,1.70,3.16),(5.48,7.34,1.70,3.16)]),('b',[(-3.48,-1.51,1.66,3.18),(-.77,.69,.16,2.35),(1.35,3.53,1.67,3.17)])]:
  b.wall(s,h,'ivory plaster','weathered board',1.06)
  for o in h:
   if o[2]<.2:b.door(s,*o,kind='timber')
   else:b.window(s,*o,'shoji',frame='dark timber',panes=3)
 # visible vertical timber structural bays, lower sidings, tall gable hall; not repeated house geometry.
 for s in ('l','r'):
  ua,ub=b.urange(s)
  for u in np.linspace(ua+.08,ub-.08,6):b.box(s,'dark timber',u-.047,u+.047,.18,4.02,-.042,-.002)
 b.roof_gable(4.06,5.79,'x',.37,front=-.065,back=-8.34)
 b.downpipe('f',3.91,3.94);b.downpipe('b',3.94,3.94)
 # actual polished practice hall floor and mats folded along back, wall beam and shoe rack.
 for y in [.44,2.38,3.65]:
  b.b('dark timber',b.x0+.21,b.x1-.21,y,y+.083,b.zb+.22,b.zb+.27)
 for i in range(8):b.b('tatami straw',-3.45,-2.22,.262+i*.027,.286+i*.027,-7.4,-6.32)
 b.bookshelf(2.40,3.70,.255,-1.67,-1.29,rows=3,height=1.08)
 m.features=['neighborhood dojo tall single-storey hardwood practice hall rather than same house skeleton, three-bay clerestory, high paper-screen window rhythm, timber frame, deep central gabled entry canopy, mats and shoe shelf, long pitched tiled roof']
def manga(m):
 b=Build(m,-3.00,3.00,-7.15,-.65,6.10,t=.21);b.foundation();b.floor(.18);b.floor(2.92);b.ceiling(2.82);b.ceiling(6.01)
 f=[(-2.58,-1.18,.16,2.45),(-.81,2.56,.54,2.42),(-2.51,-.66,3.34,5.48),(-.26,2.54,3.35,5.46)]
 b.wall('f',f,'ivory plaster','cool stucco',.62);b.door('f',*f[0],kind='glass',frame='aluminum sash');b.window('f',*f[1],'sliding',frame='aluminum sash',panes=4)
 b.window('f',*f[2],'curtain',frame='aluminum sash');b.window('f',*f[3],'curtain',frame='aluminum sash',panes=3)
 b.step('f',-2.70,-1.02,.13,-.35)
 # Period manga-cafe primary horizontal sign and vertical projecting board, no brand imitation.
 b.box('f','blue sign housing',-2.87,2.87,2.54,3.18,-.19,-.025)
 b.sign('f',-2.78,2.78,2.59,3.13,-.204,'北橋まんが喫茶','コミック・インターネット',bg=(32,59,93),ink=(240,225,191))
 b.sign('f',-2.77,-2.12,.63,1.95,-.30,'30分 200円','',bg=(220,216,190),ink=(60,47,34),vert=True)
 b.canopy('f',-2.90,2.84,2.48,.54,'roof metal',.16)
 for s,h in [('l',[(-6.49,-5.20,.65,2.27),(-3.68,-1.49,.66,2.17),(-6.45,-4.88,3.36,5.21),(-3.76,-1.52,3.32,5.32)]),('r',[(1.47,3.15,.70,2.20),(4.29,6.42,.60,2.29),(1.64,3.53,3.35,5.30),(4.25,6.32,3.44,5.30)]),('b',[(-2.51,-1.34,.16,2.23),(-.81,2.53,.66,2.29),(-2.46,-.42,3.41,5.26),(.27,2.51,3.41,5.28)])]:
  b.wall(s,h,'ivory plaster','cool stucco',.64)
  for o in h:
   if o[2]<.2:b.door(s,*o,kind='metal',frame='aluminum sash')
   else:b.window(s,*o,'curtain',frame='aluminum sash',panes=3 if o[1]-o[0]>2 else 2)
 b.roof_flat(6.10,.18,.35);b.downpipe('f',2.89,5.99);b.ac('r',4.05,.30,-.23);b.ac('l',-4.30,3.02,-.23)
 # Actual books at the glass street frontage and period CRT desks, no photos pasted behind glass.
 b.bookshelf(-2.64,-1.32,.255,-5.81,-5.42,rows=5,height=1.90);b.bookshelf(-.70,2.63,.255,-3.0,-2.61,rows=5,height=1.94)
 for y in [.255,2.995]:
  for x in [.5,1.9]:
   b.table(x,b.zf-1.30,y,w=1.05,d=.67)
   b.b('black rubber',x-.28,x+.28,y+.64,y+1.06,b.zf-1.56,b.zf-1.18)
   b.b('gray concrete',x-.23,x+.23,y+.70,y+.99,b.zf-1.175,b.zf-1.16)
   b.stool(x,b.zf-1.80,y)
 m.features=['early-Heisei manga and internet cafe, 2004-style pricing and lettering, broad glass and recessed entry, actual bookshelves and CRT desk stations behind windows, side/rear windows, flat parapet, sheet canopy and utilities']
def restaurant(m):
 b=Build(m,-3.83,3.83,-7.33,-.76,4.64,t=.19);b.foundation();b.floor(.18);b.floor(2.69);b.ceiling(2.60);b.ceiling(4.56)
 f=[(-3.43,-1.37,.63,2.27),(-1.04,.93,.16,2.29),(1.25,3.42,.64,2.23),(-3.28,-1.62,3.01,4.20),(-.98,.84,3.01,4.24),(1.53,3.27,3.01,4.22)]
 b.wall('f',f,'ivory plaster','brown cedar',1.10)
 for i,o in enumerate(f):
  if i==1:b.door('f',*o,kind='lattice')
  else:b.window('f',*o,'lattice' if i==0 else 'sliding' if i==2 else 'shoji',frame='dark timber',panes=2)
 b.step('f',-1.16,1.07,.13,-.44);b.canopy('f',-4.06,4.06,2.40,.69,'gray ceramic roof',.23)
 b.noren('f',-1.13,1.04,1.55,2.42,-.47,'お食事処',(38,63,72),(238,224,186))
 b.sign('f',-2.08,2.05,2.67,2.93,-.17,'お食事処　北橋','',bg=(170,132,88),ink=(49,35,28))
 # actual glazed menu display built in front-recess bay, model bowls/plates inside.
 b.box('f','dark timber',1.36,3.30,.48,.59,-.34,-.082);b.box('f','dark timber',1.36,3.30,1.26,1.32,-.34,-.08)
 for u in (1.36,3.25):b.box('f','dark timber',u,u+.05,.59,1.26,-.34,-.08)
 b.plane('f','clear glass',1.414,3.244,.597,1.252,-.338)
 for u in [1.65,2.15,2.74]:
  p=b.p('f',u,.594,-.21);m.cylinder('bowl ceramic',p,(p[0],p[1]+.05,p[2]),.136,.159,N=14);m.cylinder('food warm',(p[0],p[1]+.051,p[2]),(p[0],p[1]+.066,p[2]),.124,N=14)
 for s,h in [('l',[(-6.62,-4.59,.72,2.20),(-3.87,-1.54,.62,2.12),(-6.49,-4.49,3.00,4.13),(-3.72,-1.57,3.03,4.18)]),('r',[(1.50,3.07,.73,2.12),(4.23,6.67,.16,2.16),(1.43,3.21,3.02,4.15),(4.49,6.47,3.05,4.16)]),('b',[(-3.26,-1.55,.16,2.19),(-.81,1.05,.89,2.15),(1.59,3.31,.78,2.20),(-3.25,-1.53,3.04,4.18),(.07,2.56,3.04,4.18)])]:
  b.wall(s,h,'ivory plaster','weathered board',1.02)
  for o in h:
   if o[2]<.2:b.door(s,*o,kind='metal',frame='brown aluminum')
   else:b.window(s,*o,'shoji' if o[2]>2.8 else 'curtain',frame='dark timber')
 b.roof_gable(4.64,5.91,'x',.28,front=-.075,back=-7.66)
 b.downpipe('f',3.68,2.39);b.downpipe('b',-3.66,4.52);b.ac('r',3.68,.40,-.25)
 # restaurant dining room real furniture, kitchen rear service layout.
 for cx in [-2.25,2.15]:
  for z in [-2.03,-3.52]:
   b.table(cx,z,.255,w=1.05,d=.68);b.stool(cx-.39,z-.56,.255);b.stool(cx+.38,z+.56,.255)
 b.room_partition(-.13,.255,-7.11,-4.48,2.30)
 b.b('worn steel',-.06,2.98,.255,1.06,-6.78,-6.10);b.room_furniture(2.765)
 m.features=['two-storey family restaurant: wide show window with real ceramic sample bowls, centered timber door under noren, external tiled eave, dining tables and stools, back kitchen and service access, individualized shoji floor']
def florist(m):
 b=Build(m,-2.79,2.79,-6.32,-.76,6.04,t=.18);b.foundation();b.floor(.18);b.floor(2.83);b.ceiling(2.73);b.ceiling(5.96)
 f=[(-2.50,-.55,.38,2.42),(-.31,1.07,.16,2.42),(1.27,2.51,.36,2.43),(-2.44,-.91,3.29,5.42),(-.63,.83,3.30,5.42),(1.10,2.45,3.29,5.42)]
 b.wall('f',f,'green copper tinted plaster','brick plaster',.58)
 for i,o in enumerate(f):
  if i==1:b.door('f',*o,kind='glass',frame='aluminum sash')
  else:b.window('f',*o,'sliding' if i<3 else 'curtain',frame='aluminum sash',panes=2)
 # Showa kanban style pilaster / molded cornice and recessed street display.
 for x in (-2.67,-.40,1.10,2.62):b.box('f','gray concrete',x-.065,x+.065,.16,5.91,-.13,-.01)
 b.box('f','ivory plaster',-2.78,2.78,5.64,5.75,-.14,-.007)
 b.box('f','ivory plaster',-2.78,2.78,2.48,2.57,-.10,-.005)
 b.sign('f',-2.55,2.55,2.59,2.99,-.158,'花みずき生花店','花束・鉢植え',bg=(45,89,63),ink=(235,229,190))
 b.canopy('f',-2.90,2.9,2.50,.59,'roof metal',.14)
 b.step('f',-.41,1.16,.12,-.39)
 for s,h in [('l',[(-5.56,-4.10,.72,2.32),(-3.64,-1.52,.64,2.18),(-5.49,-4.00,3.32,5.45),(-2.91,-1.53,3.32,5.34)]),('r',[(1.52,3.31,.67,2.25),(4.23,5.67,.16,2.19),(1.58,3.25,3.33,5.42),(4.26,5.52,3.34,5.43)]),('b',[(-2.42,-1.21,.16,2.23),(-.81,2.42,.78,2.20),(-2.41,-.34,3.41,5.31),(.20,2.42,3.35,5.39)])]:
  b.wall(s,h,'warm plaster','brick plaster',.58)
  for o in h:
   if o[2]<.2:b.door(s,*o,kind='metal',frame='aluminum sash')
   else:b.window(s,*o,'curtain',frame='aluminum sash')
 b.roof_flat(6.04,.20,.49);b.downpipe('f',2.68,5.94);b.ac('r',3.79,.37,-.24);b.ac('l',-3.36,3.17,-.22)
 # flower buckets physically formed, individual bouquets and petals, inside facade not on sidewalk.
 for cx,cz,n0 in [(-2.11,-1.04,8),(-1.22,-1.09,7),(1.57,-1.05,8),(2.21,-1.20,9),(-1.85,-1.67,10),(1.95,-1.77,7)]:
  y=.23;m.cylinder('pot terra',(cx,y,cz),(cx,y+.39,cz),.165,.24,N=14)
  for i in range(n0):
   a=m.rng.uniform(0,2*math.pi);rr=m.rng.uniform(.045,.19);tx=cx+math.cos(a)*rr;tz=cz+math.sin(a)*rr;top=y+.39+m.rng.uniform(.25,.58);m.cylinder('leaf green',(cx,y+.37,cz),(tx,top,tz),.008,.006,N=5)
   # geometric petals in successive radial planes, exact varying blossom hue
   k=['red flower petal','white flower petal','yellow flower petal'][i%3]
   for j in range(5):
    aa=j*2*math.pi/5+a;p=(tx+.044*math.cos(aa),top+.017,tz+.044*math.sin(aa))
    q=(tx+.025*math.cos(aa+.8),top+.009,tz+.025*math.sin(aa+.8));r=(tx+.025*math.cos(aa-.8),top+.009,tz+.025*math.sin(aa-.8))
    m.face(k,[(tx,top,tz),r,p,q],(0,1,0))
   mid=(tx,top-.18,tz);tip=(tx+.11*math.cos(a),top-.09,tz+.11*math.sin(a))
   m.face('leaf light',[mid,(tx+.043*math.cos(a+.7),top-.13,tz+.043*math.sin(a+.7)),tip,(tx+.043*math.cos(a-.7),top-.13,tz+.043*math.sin(a-.7))],(0,1,0))
 b.table(0,-3.15,.255,w=1.7,d=.8);b.bookshelf(-2.42,2.42,.255,-5.98,-5.62,rows=3,height=1.67);b.room_furniture(2.905)
 m.features=['Showa-inspired green kanban florist with molded cornices, actual ground window/entry, visible physical pots and individually shaped flower stems and petals, stock room and worktable, second-level sash windows, rear stock door and flat parapet']
def heiwa(m):
 b=Build(m,-2.45,2.45,-3.75,-.62,2.46,t=.15);b.foundation();b.floor(.18);b.ceiling(2.30)
 # front actual food-counter opening, side entrance for stall, half-height cedar returns
 h=[(-2.03,-1.12,.16,2.14),(-.84,2.09,.84,2.15)]
 b.wall('f',h,'warm plaster','weathered board',.90)
 b.door('f',*h[0],kind='glass',frame='dark timber');b.window('f',*h[1],'sliding',frame='brown aluminum',panes=3)
 # Front counter has a serving slot (actual window contains glass in other panes; remove full opacity with blend).
 b.box('f','natural cedar',-.94,2.22,.75,.86,-.36,.17);b.box('f','dark timber',-.94,2.22,.81,.86,-.40,-.36)
 b.canopy('f',-2.69,2.69,2.25,.51,'roof metal',.10)
 b.noren('f',-.97,2.17,1.68,2.23,-.29,'お惣菜',(125,57,40),(235,221,186))
 b.sign('f',-2.14,2.18,2.27,2.45,-.12,'平和食堂','',bg=(218,198,153),ink=(103,50,34))
 b.step('f',-2.12,-1.03,.12,-.25)
 for s,hh in [('l',[(-3.21,-1.21,.86,1.92)]),('r',[(1.05,2.97,.92,2.01)]),('b',[(-1.97,-.95,.16,2.12),(.07,1.95,.78,2.04)])]:
  b.wall(s,hh,'warm plaster','weathered board',.84)
  for o in hh:
   if o[2]<.2:b.door(s,*o,kind='metal',frame='brown aluminum')
   else:b.window(s,*o,'frost',frame='brown aluminum')
 b.roof_gable(2.46,2.77,'x',.26,front=-.07,back=-4.09,mat='roof metal',tile=False,gablemat='warm plaster')
 b.downpipe('f',2.31,2.25);b.meter('l',-2.25,1.12)
 # Actual warm food display equipment and kitchen.
 for x in [-.52,.15,.81,1.49]:
  m.cylinder('bowl ceramic',(x,.872,-.72),(x,.915,-.72),.13,.15,N=12)
  m.cylinder('food warm',(x,.922,-.72),(x,.945,-.72),.118,N=12)
 b.b('worn steel',-.71,2.11,.255,1.02,-3.42,-2.82);b.bookshelf(-2.16,-1.05,.255,-3.42,-3.05,rows=3,height=1.48)
 m.features=['single-level old arcade prepared-food stand, actual serving counter, awning and cloth noren, serving bowls and back kitchenette, clear aperture, side frosted and rear service openings, shallow formed metal roof']
builders=[house1,house2,house3,apartments,inn,dojo,manga,restaurant,florist,heiwa]
receipts={}
for mid,fn in zip(ids,builders):
 m=Mesh(mid);fn(m);rec=m.export();receipts[mid]=rec;print(mid,rec['triangles'],rec['bounds'],'partitions',rec['coplanarFacePartitions'],flush=True)
(out/'receipts.json').write_text(json.dumps(receipts,indent=2,ensure_ascii=False))
# Exact removed facade rules; no dummy materials remain.
reg=json.load(open(root/'imports/facade-surfaces/materials.json'));removed=[x for x in reg['rules'] if x['model'] in ids];(out/'removed-facade-rules.json').write_text(json.dumps(removed,indent=2))
