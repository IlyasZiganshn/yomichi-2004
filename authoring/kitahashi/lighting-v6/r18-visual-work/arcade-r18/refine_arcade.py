#!/usr/bin/env python3
"""Rebuild the exact old gate's two masonry sleeves and improve substrate finish."""
import sys,struct,gzip,json,hashlib,io,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import numpy as np
sys.path.insert(0,'../commerce-r16')
import rebuild_commerce as c
BASE=Path('../r17-light/imports/infra'); SHARE=BASE.parent/'facade-model-maps'
c.OUT=Path('out');c.OUT.mkdir(exist_ok=True);MAP=c.OUT/'maps';MAP.mkdir(exist_ok=True)
def get(name):
 raw=gzip.decompress((BASE/(name+'.glb.gz')).read_bytes());L=struct.unpack_from('<I',raw,12)[0];return json.loads(raw[20:20+L]),raw[28+L:]
c.readglb=get
maps={}
def save(name,im):
 buf=io.BytesIO();im.convert('RGB').save(buf,'JPEG',quality=94,subsampling=0,optimize=True);b=buf.getvalue();sha=hashlib.sha256(b).hexdigest();(MAP/(sha+'.jpg')).write_bytes(b);maps[name]=dict(name=name,uri='../facade-model-maps/'+sha+'.jpg',mimeType='image/jpeg',extras={'yomichiRaster':{'id':sha,'refs':{}}});return name
def tex(m,name):
 if name in m.new_tex:return m.new_tex[name]
 i=len(m.j['images']);m.j['images'].append(maps[name]);ii=len(m.j['textures']);m.j['textures'].append(dict(source=i,sampler=0));m.new_tex[name]=ii;return ii
def im(x):return Image.open(x).convert('RGB')
# 16 actual whole-clay interior samples; exclude mortar and joints in source photo.
# Bounds in 800-pixel contact preview; coordinate scaled to exact 2K source.
crops=[(83,20,225,51),(250,20,386,51),(416,19,537,51),(558,20,698,49),(164,79,299,107),(329,79,446,106),(473,78,610,107),(636,80,766,108),(84,137,216,163),(246,137,390,165),(417,137,532,164),(562,137,695,165),(165,194,295,226),(325,193,440,220),(475,192,607,220),(631,192,764,221)]
for role in ['diff','nor_gl','arm']:
 src=im('scans/red_brick_03_'+role+'_2k.jpg');atlas=Image.new('RGB',(1024,512));W,H=src.size
 for k,xy in enumerate(crops):
  patch=src.crop(tuple(round(q*(W if i%2==0 else H)/800) for i,q in enumerate(xy))).resize((244,116),Image.Resampling.LANCZOS)
  a=np.pad(np.array(patch),((6,6),(6,6),(0,0)),mode='edge')
  if role=='arm':a[:,:,2]=0 # fired clay is a dielectric; keep measured G roughness
  atlas.paste(Image.fromarray(a),(k%4*256,k//4*128))
 save('Actual fired clay face atlas '+role,atlas)
# Real scanned paint/steel microstructure, restrained: no fabricated large rusty colour patches.
metal=im(SHARE/'47d511a95b922bece5e7c8eea2ffce58ff36e7cda5045666f4cbc8b577d49d47.jpg').resize((512,512))
lum=np.array(metal.convert('L'),float)/255.;blur=np.array(metal.convert('L').filter(ImageFilter.GaussianBlur(12)),float)/255.
# Constrain grayscale microcontrast while preserving photographed scratch and age pattern.
raw=lum-np.median(lum);hi=lum-blur;v=np.clip(.854+.17*raw+.30*hi,.76,.92)
save('Scanned enamel microfinish neutral albedo',Image.fromarray(np.uint8(np.repeat(v[:,:,None],3,2)*255+.5)))
nor=im(SHARE/'154ce2551d48e50df2fe7cf4cd6eb7503e895885510ea6053d59acda6c626669.jpg').resize((512,512))
save('Scanned enamel microfinish tangent normal',nor)
a=np.asarray(im(SHARE/'720b13e27b736d10b1a2202c270829e860aa54db682aaf043628dea7413820c3.jpg').resize((512,512)),float)/255.
g=np.clip(.56+.32*(a[:,:,1]-np.median(a[:,:,1]))-.15*hi,.44,.72);arm=np.stack((np.ones_like(g),g,np.zeros_like(g)),2)
save('Scanned enamel dielectric roughness',Image.fromarray(np.uint8(arm*255+.5)))
# Actual original authored fictional artwork; use source drawing, not upscaling 512px JPEG.
sign=Image.new('RGB',(1240,330),'#244942');d=ImageDraw.Draw(sign);d.rectangle((18,18,1220,308),outline='#a29c77',width=4);p='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc';d.text((620,133),'北橋商店街',font=ImageFont.truetype(p,162,index=0),anchor='mm',fill='#ede5cb');d.text((620,256),'KITAHASHI  ·  SHŌTENGAI',font=ImageFont.truetype(p,31,index=0),anchor='mm',fill='#d3c89f');save('Original Kitahashi gate lettering 1240px',sign)
# Mortar tint from actual brick scan's mortar rows, subtle high-frequency grain.
s=im('scans/red_brick_03_diff_2k.jpg');z=np.array(s.crop((round(80*2048/800),round(59*2048/800),round(221*2048/800),round(67*2048/800))).resize((512,64)),float)/255
gray=np.mean(z,2);gray=np.tile(gray,(8,1));mean=np.median(gray);g=np.clip(.47+.45*(gray-mean),.38,.57)
save('Actual mortar scan fine diffuse',Image.fromarray(np.uint8(np.stack((g*1.035,g,g*.95),2)*255+.5)))
# Explicit tile patches and no coincident backs: bedding substrate is outer mortar,
# all veneer returns run 0.2mm into that substrate without duplicating it.
def tile(m,mi,axis,side,plane,hax,u0,u1,y0,y1,k):
 d=.0078;bev=.0012
 # ring order horizontal and vertical; orientation checked against requested outward normal
 def ring(depth,shrink):
  r=[]
  for u,y in [(u0+shrink,y0+shrink),(u1-shrink,y0+shrink),(u1-shrink,y1-shrink),(u0+shrink,y1-shrink)]:
   q=np.zeros(3);q[axis]=plane-side*depth;q[hax]=u;q[1]=y;r.append(q)
  return np.array(r)
 front=ring(0,bev);lip=ring(bev,0);rear=ring(d,0)
 a=k%4*256+7;b=k//4*128+7
 # Atlas face mapping follows horizontal run and physical vertical direction.
 uv=np.array([[a,b+114],[a+242,b+114],[a+242,b],[a,b]])/np.array([1024,512])
 outward=np.zeros(3);outward[axis]=side
 if np.dot(np.cross(front[1]-front[0],front[2]-front[0]),outward)<0:front=front[::-1];lip=lip[::-1];rear=rear[::-1];uv=uv[::-1]
 m.quad(mi,front,uv=uv,tag='beveled fired clay face')
 # Map returns to narrow strips of same photographed patch, not zero-area UV.
 for i in range(4):
  j=(i+1)%4;w=uv[j]-uv[i];delta=np.array([-w[1],w[0]])*.025;uvv=np.array([uv[i],uv[j],uv[j]+delta,uv[i]+delta])
  m.quad(mi,[front[i],lip[i],lip[j],front[j]],uv=uvv[[0,3,2,1]],tag='clay edge bevel')
  m.quad(mi,[lip[i],rear[i],rear[j],lip[j]],uv=uvv[[0,3,2,1]],tag='clay return')
def patch_material(m):
 for mat in m.j['materials']:
  name=mat.get('name','')
  if ('_ivory' in name or '_red' in name or '_white' in name) and name.startswith('MAT_ARC_'):
   p=mat['pbrMetallicRoughness'];p.update(baseColorTexture=dict(index=tex(m,'Scanned enamel microfinish neutral albedo')),metallicRoughnessTexture=dict(index=tex(m,'Scanned enamel dielectric roughness')),metallicFactor=0,roughnessFactor=1)
   mat['normalTexture']=dict(index=tex(m,'Scanned enamel microfinish tangent normal'),scale=.17)
   m.details.append(name+' actual scanned enamel microfinish; original tint/AO/geometry exact')
  if name=='MAT_ARC_GateSignArtwork':
   mat['pbrMetallicRoughness']['baseColorTexture']=dict(index=tex(m,'Original Kitahashi gate lettering 1240px'))
   m.details.append('original fictional sign vector-style artwork redrawn at 1240px from exact source design')
  # Roof source is a 4mm closed opal polymer shell, not clear window glass.
  if name=='MAT_ARC_RoofPanelOpal':
   p=mat['pbrMetallicRoughness'];p['baseColorFactor'][3]=.27;p['roughnessFactor']=.47
   m.details.append('closed opal polymer, two alpha layers .27 -> nominal 53.3% straight-through transmission; existing 4mm curved shell and structure retained')
for name in ['kitahashi-gate','arcade-entry','arcade-span']:
 m=c.Model(name);patch_material(m)
 if name=='kitahashi-gate':
  # Replace original 216 tris in primitive 7; all other original primitive descriptors kept.
  old=m.prims.pop(7);mi=old['material'];mat=m.j['materials'][mi];mat.pop('occlusionTexture',None);mat['doubleSided']=False;mat['normalTexture']=dict(index=tex(m,'Actual fired clay face atlas nor_gl'),scale=.62);p=mat['pbrMetallicRoughness'];p.update(baseColorTexture=dict(index=tex(m,'Actual fired clay face atlas diff')),metallicRoughnessTexture=dict(index=tex(m,'Actual fired clay face atlas arm')),metallicFactor=0,roughnessFactor=1)
  mortar=m.mat('Arcade sleeve recessed scanned mortar',tint=(1,1,1),rough=.89,span=(.20,.15));m.j['materials'][mortar]['pbrMetallicRoughness']['baseColorTexture']=dict(index=tex(m,'Actual mortar scan fine diffuse'))
  # Actual old veneer extents; preserve original exact outline, including thin chamfer corners.
  x0,x1=-.2845,.2995;y0,y1=.419,2.400
  count=0;rng=np.random.default_rng(20040816)
  for z0,z1 in [(-2.692,-2.108),(2.108,2.692)]:
   lo=np.array([x0+.0076,y0,z0+.0076]);hi=np.array([x1-.0076,y1,z1-.0076])
   m.box(mortar,lo,hi,tag='recessed mortar bedding',skip=[(1,-1),(1,1)])
   for axis,side,plane,hax,U0,U1 in [(0,-1,x0,2,z0+.004,z1-.004),(0,1,x1,2,z0+.004,z1-.004),(2,-1,z0,0,x0+.009,x1-.009),(2,1,z1,0,x0+.009,x1-.009)]:
    span=.226;gap=.0055;dy=(y1-y0)/25
    for row in range(25):
     yy0=y0+row*dy+.004;yy1=y0+(row+1)*dy-.004
     start=U0-(span*.5 if row%2 else 0)
     for j in range(5):
      a=max(U0,start+j*span+gap/2);b=min(U1,start+(j+1)*span-gap/2)
      if b-a<.025:continue
      k=int(rng.integers(16));tile(m,mi,axis,side,plane,hax,a,b,yy0,yy1,k);count+=1
  m.changed.append(dict(primitive=7,removed=216,reason='actual low-relief clay veneer sleeves instead of printed brick joint pattern',tileCount=count))
  # restore original primitive ordering by moving authored replacement face batch into position 7 after serialization.
  m.details.append(f'{count} genuinely beveled fired clay slips; 5.5mm head joints and 5.84mm world bed joints; 7.6mm mortar recess; exact collidable envelope and original granite caps.')
 rec=m.finish()
 if name=='kitahashi-gate':
  fn=c.OUT/(name+'.glb');raw=fn.read_bytes();L=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+L]);B=raw[28+L:]
  P=j['meshes'][0]['primitives'];T=P.pop(11);P.insert(7,T)
  for q in rec['components']:q['primitive']=7 if q['primitive']==11 else 11
  J=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode();J+=b' '*((-len(J))%4)
  raw=struct.pack('<4sII',b'glTF',2,28+len(J)+len(B))+struct.pack('<I4s',len(J),b'JSON')+J+struct.pack('<I4s',len(B),b'BIN\0')+B
  fn.write_bytes(raw);gz=gzip.compress(raw,9,mtime=0);(c.OUT/(name+'.glb.gz')).write_bytes(gz);rec.update(rawSha256=hashlib.sha256(raw).hexdigest(),gzipSha256=hashlib.sha256(gz).hexdigest(),rawBytes=len(raw),gzipBytes=len(gz))
 (c.OUT/(name+'.receipt.json')).write_text(json.dumps(rec,indent=2,ensure_ascii=False))
 print(name,rec['oldTriangles'],rec['newTriangles'],rec['rawSha256'],flush=True)
(MAP/'receipt.json').write_text(json.dumps(maps,indent=2,ensure_ascii=False))
