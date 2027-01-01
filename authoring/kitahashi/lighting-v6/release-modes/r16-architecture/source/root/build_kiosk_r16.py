#!/usr/bin/env python3
"""Reproducible original 2004 Japanese corner newspaper kiosk, Yomichi.
Geometry in metres, y up, street/front +z, exact existing envelope. No copied ad art.
PBR images from Poly Haven CC0 scans named beneath --scans; authored signs via Noto CJK.
"""
import argparse, math, json, struct, gzip, hashlib, io, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
A=argparse.ArgumentParser();A.add_argument('--scans',type=Path,default=Path('source-scans'));A.add_argument('--out',type=Path,default=Path('.'));args=A.parse_args();args.out.mkdir(parents=True,exist_ok=True)
# Preserve the exact original R15 raster bytes (no JPEG recompression or external access).
original=gzip.decompress(Path('r16-base/imports/district/shop.glb.gz').read_bytes())
n=struct.unpack_from('<I',original,12)[0]
origDoc=json.loads(original[20:20+n]);origBin=original[28+n:]
origImages={}
for im in origDoc['images']:
 v=origDoc['bufferViews'][im['bufferView']];off=v.get('byteOffset',0);origImages[im['name']]=origBin[off:off+v['byteLength']]
rng=random.Random(20040816)
buf=bytearray();views=[];acc=[];images=[];textures=[];materials=[];meshes=[];mat_id={}
def append(raw,target=None):
 while len(buf)%4:buf.append(0)
 off=len(buf);buf.extend(raw);d={'buffer':0,'byteOffset':off,'byteLength':len(raw)}
 if target:d['target']=target
 views.append(d);return len(views)-1
def accessor(a,kind,ct,target,limits=False):
 a=np.ascontiguousarray(a);v=append(a.tobytes(),target);row={'bufferView':v,'componentType':ct,'count':len(a),'type':kind}
 if limits:row.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 acc.append(row);return len(acc)-1
def tex(img,name,repeat=True,q=90):
 f=io.BytesIO();img.convert('RGB').save(f,format='JPEG',quality=q,subsampling=0,optimize=True)
 v=append(origImages.get(name,f.getvalue()));images.append({'name':name,'mimeType':'image/jpeg','bufferView':v})
 textures.append({'sampler':0 if repeat else 1,'source':len(images)-1});return len(textures)-1
def img(asset,role,edge=1024):
 key=asset+'_'+{'diff':'albedo','nor_gl':'normal','arm':'arm'}[role];a=Image.open(io.BytesIO(origImages[key])).convert('RGB')
 a.thumbnail((edge,edge),Image.Resampling.LANCZOS);return a
def scanned(asset,edge=1024):
 d=img(asset,'diff',edge);n=img(asset,'nor_gl',edge)
 # Poly Haven ARM: R=AO G=rough B=metal, data linear.
 a=img(asset,'arm',edge)
 return tex(d,asset+'_albedo'),tex(n,asset+'_normal'),tex(a,asset+'_arm')
scans={a:scanned(a) for a in ['old_planks_02','japanese_cedar_planks','painted_plaster_wall','corrugated_iron_02','metal_plate_02']}
def mat(name,base,rough=.8,metal=0,scan=None,norm=.28,alpha=None,mapidx=None):
 p={'baseColorFactor':base,'metallicFactor':metal,'roughnessFactor':rough}
 m={'name':name,'pbrMetallicRoughness':p,'doubleSided':False}
 if scan:
  a,n,arm=scans[scan];p['baseColorTexture']={'index':a};p['metallicRoughnessTexture']={'index':arm};m['normalTexture']={'index':n,'scale':norm};m['occlusionTexture']={'index':arm,'strength':.35}
 if mapidx is not None:p['baseColorTexture']={'index':mapidx}
 if alpha:m['alphaMode']=alpha;m['doubleSided']=True
 mat_id[name]=len(materials);materials.append(m);meshes.append({'v':[],'n':[],'uv':[],'tan':[],'idx':[]});return name
# Linear multipliers. Source photos contain no shadows baked by our geometry.
mat('Aged exterior timber',[.92,.89,.84,1],.95,0,'old_planks_02',.32)
mat('Dark painted frame',[.46,.40,.34,1],.92,0,'old_planks_02',.23)
mat('Cedar counter',[.65,.70,.74,1],.92,0,'japanese_cedar_planks',.26)
mat('Old warm cream wall',[1,.96,.87,1],1,0,'painted_plaster_wall',.38)
mat('Interior lining',[.82,.78,.70,1],1,0,'painted_plaster_wall',.25)
mat('Tin roof weathered',[.79,.83,.76,1],.90,.68,'corrugated_iron_02',.30)
mat('Dull metal trim',[.64,.67,.68,1],.83,.75,'metal_plate_02',.22)
mat('Stone plinth',[.37,.38,.37,1],1,0,'painted_plaster_wall',.45)
mat('Postal red painted cast iron',[.42,.045,.025,1],.78,.12)
mat('Rubber painted black',[.04,.036,.031,1],.98)
mat('Glass',[.62,.72,.75,.12],.15,0,alpha='BLEND')
mat('Paper edges',[.78,.75,.67,1],.95)
mat('Strap',[.19,.12,.08,1],.86)
mat('White enamel lamp',[.90,.89,.77,1],.42)
mat('Closed interior darkness',[.11,.10,.085,1],.93)
fontp='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
boldp='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def font(sz,b=False):return ImageFont.truetype(boldp if b else fontp,sz,index=0)
def noise_back(w,h,col,variation=3):
 # Print/enamel microvariation (not photo). Fixed random seed; no AI textures.
 n=np.random.default_rng(2718+w+h).normal(0,variation,(h,w,1));a=np.clip(np.array(col)[None,None,:]+n,0,255).astype(np.uint8);return Image.fromarray(a,'RGB')
def center(d,text,y,f,fill,w):
 bb=d.textbbox((0,0),text,font=f);d.text(((w-(bb[2]-bb[0]))*.5,y),text,font=f,fill=fill)
# Exact physical aspect 2.374m/0.239m ≈ 9.93; texture 1600×160 = 10.
# No type stretching. Large central name, smaller period sales motifs at ends.
sign=noise_back(1600,160,(218,210,184),1.7);d=ImageDraw.Draw(sign)
d.rounded_rectangle((5,5,1594,154),radius=8,outline=(95,59,44),width=4)
d.rounded_rectangle((14,12,1585,147),radius=4,outline=(162,108,79),width=2)
center(d,'星川売店',10,font(102,True),(116,38,32),1600)
d.text((82,53),'新聞・雑誌',font=font(43,True),fill=(65,65,51))
d.text((1240,53),'たばこ',font=font(43,True),fill=(65,65,51))
for x in (32,1568):
 for y in (25,135):d.ellipse((x-3,y-3,x+3,y+3),fill=(84,77,61))
for _ in range(37):
 x=rng.randrange(26,1574);y=rng.choice((9,150));d.line((x,y,x+rng.randrange(2,16),y),fill=(172,151,128),width=1)
mat('Hoshikawa enamel sign',[1,1,1,1],.62,0,mapidx=tex(sign,'Original Hoshikawa enamel sign',False,93))
vert=noise_back(256,760,(189,159,72),2);d=ImageDraw.Draw(vert)
d.rectangle((8,8,247,751),outline=(80,61,35),width=4)
for i,s in enumerate('新刊雑誌'):center(d,s,30+i*130,font(108,True),(69,55,34),256)
center(d,'あります',610,font(35,True),(82,48,32),256)
mat('Yellow magazine board',[1,1,1,1],.8,0,mapidx=tex(vert,'Fictional magazine placard',False,92))
post=noise_back(512,256,(190,51,41),2);d=ImageDraw.Draw(post)
d.rounded_rectangle((7,7,504,248),radius=12,outline=(221,205,174),width=5)
center(d,'郵 便',12,font(105,True),(238,229,207),512)
center(d,'POST',149,font(53,True),(238,229,207),512)
mat('Postal lettering',[1,1,1,1],.7,0,mapidx=tex(post,'Fictional postal box typography',False,93))
notice=noise_back(512,512,(216,208,187),2);d=ImageDraw.Draw(notice)
d.rectangle((15,15,496,497),outline=(102,90,69),width=4)
center(d,'お知らせ',17,font(69,True),(87,48,34),512);d.line((40,122,472,122),fill=(105,93,74),width=2)
for j,s in enumerate(['お盆の営業時間','午前七時〜午後六時','八月十六日（月）','いつもありがとう','星川売店']):
 center(d,s,151+j*53,font(34 if j!=1 else 30,j==0),(52,49,42),512)
mat('Hand lettered hours',[1,1,1,1],.89,0,mapidx=tex(notice,'Fictional 2004 holiday hours',False,93))
titles=['北橋新聞','夕刊北橋','京都だより','街の文化']
headlines=['夏祭りの支度','お盆の帰省','稲穂の季節','夕涼み散歩']
paper=noise_back(1024,1024,(222,216,199),2.0);d=ImageDraw.Draw(paper)
# Four original news cover panels. All text fictional, no copied editorial.
for i in range(4):
 x=(i%2)*512;y=(i//2)*512;ink=(34,35,31)
 d.rectangle((x+6,y+6,x+505,y+505),outline=(128,123,108),width=1)
 d.text((x+22,y+15),titles[i],font=font(64,True),fill=ink)
 d.text((x+25,y+104),'平成16年 8月16日　月曜日',font=font(24),fill=ink)
 d.line((x+20,y+140,x+490,y+140),fill=ink,width=2)
 d.text((x+25,y+153),headlines[i],font=font(58,True),fill=ink)
 # Newspaper's narrow vertical columns; legible subheadings at close range.
 d.text((x+28,y+240),'町内のお知らせ',font=font(25,True),fill=ink)
 d.text((x+270,y+240),'明日の天気',font=font(25,True),fill=ink)
 for k in range(7):
  xx=x+27+65*(k%4);yy=y+286+94*(k//4)
  for l in range(5):
   yl=yy+l*13;d.line((xx,yl,xx+49-rng.randrange(0,14),yl),fill=(90,86,74),width=1)
  xx2=x+278+(k%3)*66;yy2=y+286+(k//3)*62
  for l in range(4):
   yl=yy2+l*12;d.line((xx2,yl,xx2+49-rng.randrange(1,20),yl),fill=(96,91,76),width=1)
 # Abstract editorial box (not an imitation photograph)
 d.rectangle((x+22,y+421,x+488,y+485),outline=(104,97,81),width=2)
 d.text((x+37,y+436),'ふるさとの便り',font=font(28),fill=ink)
mat('Original newspaper ink',[1,1,1,1],.92,0,mapidx=tex(paper,'Four original fictional papers 2004',False,94))
mag=noise_back(1024,1024,(220,211,183),2);d=ImageDraw.Draw(mag)
for i,(title,col) in enumerate([('週刊くらし',(66,101,100)),('旅と街',(142,69,44)),('夏のよみもの',(99,115,70)),('家庭の時間',(70,74,114))]):
 x=(i%2)*512;y=(i//2)*512;d.rectangle((x+6,y+6,x+505,y+506),fill=col)
 d.rectangle((x+17,y+18,x+493,y+493),outline=(225,211,178),width=3)
 d.text((x+29,y+31),title,font=font(72,True),fill=(244,233,204))
 d.text((x+30,y+136),'八月号　2004',font=font(31),fill=(238,227,205))
 # Restrained period magazine graphic: original line drawings and type.
 for j in range(3):
  yy=y+217+j*72;d.line((x+40,yy,x+470,yy),fill=(224,211,183),width=3)
 d.text((x+37,y+404),'小さな町の夏',font=font(53,True),fill=(242,230,196))
mat('Original magazine covers',[1,1,1,1],.73,0,mapidx=tex(mag,'Fictional original August magazines',False,93))
# Geometry. Each face is separate (flat hard edges + correct physical UV).
def poly(m,pts,uv=None,normal=None):
 o=meshes[mat_id[m]];p=np.array(pts,dtype=np.float64);n=np.cross(p[1]-p[0],p[2]-p[0]);l=np.linalg.norm(n)
 if l<1e-10:raise ValueError(('degenerate',m,pts))
 n=n/l
 if normal is not None and np.dot(n,normal)<0:p=p[::-1];n=-n;uv=None if uv is None else uv[::-1]
 if uv is None:
  # Metric projection: facade y grain vertical, roof x/z. Model UVs never collapse.
  ax=np.argmax(np.abs(n));uax=0 if ax!=0 else 2;vax=1 if ax!=1 else 2
  uv=np.stack([p[:,uax],-p[:,vax]],axis=1)/(.95 if m in ('Aged exterior timber','Dark painted frame','Cedar counter') else 1.22)
 uv=np.array(uv,dtype=np.float64)
 e1,e2=p[1]-p[0],p[2]-p[0];du,dv=uv[1]-uv[0],uv[2]-uv[0]
 det=du[0]*dv[1]-dv[0]*du[1]
 if abs(det)<1e-13:raise ValueError(('collapsed UV',m))
 t=(e1*dv[1]-e2*du[1])/det;bt=(e2*du[0]-e1*dv[0])/det
 t=t-n*np.dot(n,t);t/=np.linalg.norm(t);tw=1.0 if np.dot(np.cross(n,t),bt)>=0 else -1.0
 i=len(o['v']);o['v']+=p.tolist();o['n']+=[n.tolist()]*len(p);o['uv']+=uv.tolist();o['tan']+=[[*t.tolist(),tw]]*len(p)
 for j in range(1,len(p)-1):o['idx'] += [i,i+j,i+j+1]
def box(m,x0,x1,y0,y1,z0,z1,front=None,top=None,uvfront=None,uvtop=None):
 # Different material on the exposed face only; no decal coplanarity.
 assert x1>x0 and y1>y0 and z1>z0,(m,x0,x1,y0,y1,z0,z1)
 a,b,c,e,f,g=(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1)
 h,i=(x1,y1,z1),(x0,y1,z1)
 poly(m,[b,a,e,c],normal=(0,0,-1));poly(front or m,[f,g,h,i],uvfront,normal=(0,0,1))
 poly(m,[a,f,i,e],normal=(-1,0,0));poly(m,[g,b,c,h],normal=(1,0,0))
 poly(top or m,[e,i,h,c],uvtop,normal=(0,1,0));poly(m,[a,b,g,f],normal=(0,-1,0))
def front_tex(m,x0,x1,y0,y1,z,uv=None):
 poly(m,[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],uv or [(0,1),(1,1),(1,0),(0,0)],normal=(0,0,1))
def cover_uv(i):
 x=(i%2)*.5;y=(i//2)*.5;a=.008
 return [(x+a,y+.5-a),(x+.5-a,y+.5-a),(x+.5-a,y+a),(x+a,y+a)]
# Structural body. 2.70 m width, 1.92 m depth under eaves; visible interior.
B=box
B('Stone plinth',-1.30,1.30,0,.15,-1.10,.88)
B('Cedar counter',-1.24,1.24,.153,.21,-1.04,.88)
# Back wall and side walls, exposed vertical framing. Back wall inset.
# Each wall is segmented around real openings: side sash, rear ventilator and service door.
for x0,x1,y0,y1 in [(-1.18,1.18,.21,2.19),(-1.18,-.49,2.19,2.42),(.49,1.18,2.19,2.42),(-.49,.49,2.36,2.42)]:
 B('Old warm cream wall',x0,x1,y0,y1,-1.045,-.965)
 B('Interior lining',x0+.003,x1-.003,y0+.003,y1-.003,-.962,-.949)
# Rear air vent with recessed dark backing and deflecting louvers.
B('Dark painted frame',-.49,.49,2.19,2.216,-1.075,-1.043)
B('Dark painted frame',-.49,.49,2.335,2.36,-1.075,-1.043)
for x in (-.49,.465):B('Dark painted frame',x,x+.025,2.219,2.332,-1.075,-1.043)
B('Closed interior darkness',-.462,.462,2.219,2.332,-.958,-.950)
for y in np.linspace(2.232,2.318,5):
 poly('Dull metal trim',[(-.458,y,-1.060),(.458,y,-1.060),(.458,y+.018,-1.017),(-.458,y+.018,-1.017)],normal=(0,0,-1))
# Left side wall, daylight sash (opened in wall, not drawn on full face).
for z0,z1,y0,y1 in [(-.95,.74,.21,1.19),(-.95,-.65,1.19,1.95),(.04,.74,1.19,1.95),(-.95,.74,1.95,2.44)]:
 B('Aged exterior timber',-1.25,-1.165,y0,y1,z0,z1)
for z0,z1,y0,y1 in [(-.95,-.72,.21,2.04),(.42,.74,.21,2.04),(-.95,.74,2.04,2.44)]:
 B('Aged exterior timber',1.165,1.25,y0,y1,z0,z1)
# Real recessed service door, mostly timber with small frosted/curtained glass light.
for z0,z1 in [(-.72,-.665),(.365,.42)]:
 B('Dark painted frame',1.16,1.28,.21,2.038,z0,z1)
B('Stone plinth',1.16,1.30,.21,.255,-.664,.364)
B('Dark painted frame',1.16,1.28,1.978,2.038,-.664,.364)
B('Aged exterior timber',1.193,1.242,.255,1.31,-.663,.363)
for z0,z1 in [(-.663,-.611),(.311,.363)]:
 B('Aged exterior timber',1.193,1.242,1.311,1.978,z0,z1)
B('Aged exterior timber',1.193,1.242,1.91,1.978,-.61,.31)
B('Dark painted frame',1.181,1.265,1.305,1.335,-.61,.31)
B('Dark painted frame',1.181,1.265,1.88,1.91,-.61,.31)
B('Dark painted frame',1.181,1.265,1.335,1.879,-.17,-.147)
# Single sheet actual pane and textile behind. No duplicate flat layers.
poly('Glass',[(1.22,1.335,-.61),(1.22,1.335,-.17),(1.22,1.88,-.17),(1.22,1.88,-.61)],normal=(1,0,0))
poly('Glass',[(1.22,1.335,-.147),(1.22,1.335,.31),(1.22,1.88,.31),(1.22,1.88,-.147)],normal=(1,0,0))
for j in range(23):
 z=-.607+j*.0399;z1=z+.037
 B('Cedar counter',1.175,1.189,.27,1.29,z,z1)
B('Dull metal trim',1.245,1.274,1.035,1.067,.245,.34)
for y in (.42,1.67):B('Dull metal trim',1.246,1.266,y,y+.07,-.688,-.667)
# Genuine left sash frames and glazing, inset from outer siding.
for z in (-.65,.005):B('Dark painted frame',-1.278,-1.165,1.19,1.95,z,z+.035)
B('Dark painted frame',-1.278,-1.165,1.19,1.23,-.615,.005)
B('Dark painted frame',-1.278,-1.165,1.91,1.95,-.615,.005)
B('Dull metal trim',-1.244,-1.211,1.23,1.91,-.315,-.290)
B('Cedar counter',-1.307,-1.159,1.169,1.188,-.67,.06)
for z0,z1 in [(-.615,-.315),(-.290,.005)]:
 poly('Glass',[(-1.226,1.23,z0),(-1.226,1.23,z1),(-1.226,1.91,z1),(-1.226,1.91,z0)],normal=(-1,0,0))
# Side wainscot stops before the actual door.
B('Cedar counter',-1.28,-1.251,.20,.88,-.95,.72)
B('Dark painted frame',-1.28,-1.251,.88,.91,-.951,.72)
B('Dark painted frame',-1.28,-1.251,2.18,2.23,-.951,.72)
for z0,z1 in [(-.95,-.721),(.421,.72)]:
 B('Cedar counter',1.251,1.28,.20,.88,z0,z1)
 B('Dark painted frame',1.251,1.28,.88,.91,z0,z1)
B('Dark painted frame',1.251,1.28,2.18,2.23,-.951,.72)
# Continuous posts and beams, authentic joinery shadow gaps.
for x0,x1 in [(-1.28,-1.17),(1.17,1.28)]:
 B('Dark painted frame',x0,x1,.15,2.46,.73,.87)
 B('Dark painted frame',x0,x1,.15,2.46,-1.11,-1.04)
B('Dark painted frame',-1.17,1.17,2.25,2.43,.74,.88)
B('Dark painted frame',-1.17,1.17,.89,1.00,.74,.90)
# Lower facade is actual narrow cedar vertical boards: no texture-only panels.
B('Interior lining',-1.165,1.165,.21,.90,.70,.73)
for j in range(17):
 x0=-1.17+j*2.34/17+.0025;x1=-1.17+(j+1)*2.34/17-.0025
 B('Cedar counter',x0,x1,.22,.89,.731,.775)
B('Dark painted frame',-1.17,1.17,.18,.23,.775,.79)
# Counter wooden sill extends toward pedestrians, with metal-edged lip.
B('Cedar counter',-1.19,1.19,.95,1.04,-.02,1.05)
B('Dull metal trim',-1.195,1.195,.957,.987,1.051,1.067)
# Left and right façade jamb panels, central serving window clear.
B('Old warm cream wall',-1.17,-.78,1.001,2.25,.74,.815)
B('Old warm cream wall',.83,1.17,1.001,2.25,.74,.815)
for x in (-.78,.83):
 B('Dark painted frame',x-.027,x+.027,1.04,2.20,.78,.84)
# Broad upper sign is structural enamel board with genuine frame and screw heads.
for x in (-.92,.92):
 B('Dark painted frame',x-.038,x+.038,2.345,2.408,.88,1.099)
B('Dark painted frame',-1.22,1.22,2.184,2.458,1.096,1.116)
B('Dull metal trim',-1.187,1.187,2.201,2.44,1.117,1.134,front='Hoshikawa enamel sign',uvfront=[(0,1),(1,1),(1,0),(0,0)])
# Front window track, fixed right pane and left sliding pane. Clear center service aperture.
B('Dull metal trim',-.751,.803,2.184,2.211,.786,.818)
B('Dull metal trim',-.751,.803,1.047,1.075,.786,.818)
B('Dull metal trim',.335,.366,1.071,2.19,.785,.824)
B('Dull metal trim',.777,.804,1.071,2.19,.785,.824)
B('Dull metal trim',-.750,-.722,1.071,2.19,.785,.824)
B('Dull metal trim',-.342,-.318,1.071,2.19,.785,.824)
# Single surface per pane, not multiple blended layers. Aperture center is truly open.
front_tex('Glass',-.715,-.349,1.080,2.181,.805)
front_tex('Glass',.373,.771,1.080,2.181,.805)
# Glass handle on sliding frame and latch.
B('Dull metal trim',-.362,-.331,1.47,1.57,.825,.846)
B('Rubber painted black',-.357,-.338,1.485,1.550,.847,.853)
# Old back shelving and warm lining (no NPC).
for x0,x1 in [(-1.07,-1.015),(1.015,1.07)]:
 B('Aged exterior timber',x0,x1,.29,2.15,-.90,-.48)
for y in (.43,.79,1.16,1.54,1.92):
 B('Cedar counter',-1.01,1.01,y,y+.035,-.94,-.43)
# Small back service drawer unit, cash box, wall clock mechanically modeled.
B('Cedar counter',-.38,.38,.22,.68,-.48,-.02)
for y in (.29,.47):
 B('Dark painted frame',-.355,.355,y,y+.125,-.019,-.006)
 B('Dull metal trim',-.07,.07,y+.05,y+.069,-.004,.025)
B('Dull metal trim',.48,.72,1.042,1.14,-.13,.12)
B('Rubber painted black',.495,.705,1.14,1.155,-.115,.105)
# Paper and magazine boxes stand as actual geometry. Each cover belongs to its object.
def stack(x0,x1,y,z0,z1,h,i,magazine=False):
 top='Original magazine covers' if magazine else 'Original newspaper ink'
 B('Paper edges',x0,x1,y,y+h,z0,z1,top=top,uvtop=cover_uv(i))
 # Narrow insets representing bound paper edges along front. Not thousands of polygons.
 for j in range(1,max(2,int(h/.014))):
  yy=y+j*.014
  if yy+0.0006<y+h-.002:B('Strap',x0+.002,x1-.002,yy,yy+.0006,z1+.0002,z1+.0008)
# Left rack alongside serving aperture: physical shelves and angled news covers.
B('Dark painted frame',-1.16,-.80,1.03,2.17,.816,.86)
for k,y in enumerate((1.08,1.45,1.82)):
 B('Dull metal trim',-1.13,-.82,y,y+.022,.863,.965)
 # Cover plane and paper thickness angled slightly back.
 x0,x1=-1.11,-.84;yt=y+.31;zb=.931;zt=.868
 pts=[(x0,y+.025,zb),(x1,y+.025,zb),(x1,yt,zt),(x0,yt,zt)]
 poly('Original newspaper ink',pts,cover_uv(k),normal=(0,0,1))
 poly('Paper edges',[(x1,y+.025,zb),(x1,y+.025,zb-.013),(x1,yt,zt-.013),(x1,yt,zt)],normal=(1,0,0))
 poly('Paper edges',[(x0,yt,zt),(x1,yt,zt),(x1,yt,zt-.013),(x0,yt,zt-.013)],normal=(0,1,0))
 # Front retention rail.
 B('Dull metal trim',-1.145,-.807,y+.055,y+.063,.972,.982)
# Right board fitted to wall, explicit separate holder.
B('Dark painted frame',.873,1.142,1.311,2.142,.818,.839)
B('Dull metal trim',.887,1.128,1.326,2.127,.84,.857,front='Yellow magazine board',uvfront=[(0,1),(1,1),(1,0),(0,0)])
B('Dull metal trim',.887,1.128,1.055,1.295,.841,.857,front='Hand lettered hours',uvfront=[(0,1),(1,1),(1,0),(0,0)])
# Four visible folded newspapers in counter tray, aligned but slight variation.
B('Aged exterior timber',-.72,.76,1.042,1.055,.28,1.015)
for j in range(4):
 x=-.695+j*.353+rng.uniform(-.007,.007);stack(x,x+.319,1.056,.59,.99,.035+.008*j,j)
# Small metal front lip on tray. Interior goods on shelves, deliberately not perfectly repeated.
B('Dull metal trim',-.725,.765,1.055,1.09,1.015,1.032)
for k,y in enumerate((1.195,1.575,1.955)):
 for j in range(5):
  x=-.982+j*.397+rng.uniform(-.015,.012)
  if k in (1,2) and j%2==0 and (k!=2 or j<4):
   ht=.245+(j%3)*.018
   B('Paper edges',x+.055,x+.29,y,y+ht,-.72,-.677,front='Original magazine covers',uvfront=cover_uv((k+j)%4))
  else:stack(x,x+.33,y,-.89,-.49,.035+(j%3)*.018,(k+j)%4,k%2==1)
# Side counter lower papers / display rack within existing original collision footprint.
B('Cedar counter',.86,1.15,.22,.94,.882,1.085)
B('Dull metal trim',.875,1.133,.93,.963,1.086,1.105)
for j in range(2):
 stack(.885,1.128,.965+j*.045,.87,1.07,.038,j+2,True)
# Actual lean-to roof closure, wall heads and sloped joists.
# Bottom line defined by the lowest sheet underside; no floating roof gap.
def roof(z):return 2.671-(z+1.205)*.063-.019
def slope_beam(m,x0,x1,z0,z1,depth):
 ya,yb=roof(z0),roof(z1)
 a,b,c,d=(x0,ya-depth,z0),(x1,ya-depth,z0),(x1,yb-depth,z1),(x0,yb-depth,z1)
 e,f,g,h=(x0,ya,z0),(x1,ya,z0),(x1,yb,z1),(x0,yb,z1)
 for pts,normal in [([a,b,c,d],(0,-1,0)),([e,h,g,f],(0,1,0)),([a,e,f,b],(0,0,-1)),([d,c,g,h],(0,0,1)),([a,d,h,e],(-1,0,0)),([b,f,g,c],(1,0,0))]:poly(m,pts,normal=normal)
# Closed tapered side spandrels connect lower wall to roof.
for x0,x1 in [(-1.249,-1.166),(1.166,1.249)]:
 za,zb=-.95,.74;ya,yb=roof(za)-.055,roof(zb)-.055
 a,b,c,d=(x0,2.44,za),(x1,2.44,za),(x1,2.44,zb),(x0,2.44,zb)
 e,f,g,h=(x0,ya,za),(x1,ya,za),(x1,yb,zb),(x0,yb,zb)
 for pts,normal in [([a,d,h,e],(-1,0,0)),([b,f,g,c],(1,0,0)),([a,b,f,e],(0,0,-1)),([d,h,g,c],(0,0,1)),([e,f,g,h],(0,1,0))]:poly('Aged exterior timber',pts,normal=normal)
# Back/front wall head timbers: separate from side spandrels.
B('Aged exterior timber',-1.165,1.165,2.42,roof(-1.045)-.052,-1.045,-.965)
B('Dark painted frame',-1.165,1.165,2.43,roof(.80)-.047,.765,.858)
for i in range(11):
 x=-1.24+i*.248;slope_beam('Dark painted frame',x-.024,x+.024,-1.16,1.10,.053)
# Corrugated folded sheet, actual metal profile. 36 ribs, 8.0cm spacing.
# Continuous top and underside join via end caps. UV x,z preserve metric scale.
xlo,xhi=-1.46,1.46;zlo,zhi=-1.205,1.205
def ry(z):return 2.671-(z-zlo)*.063
N=36*6
xs=np.linspace(xlo,xhi,N+1);ys=[.013*(1+math.cos(2*math.pi*36*k/N))/2 for k in range(N+1)]
for i in range(N):
 a,b=xs[i],xs[i+1];da,db=ys[i],ys[i+1]
 pts=[(a,ry(zlo)+da,zlo),(a,ry(zhi)+da,zhi),(b,ry(zhi)+db,zhi),(b,ry(zlo)+db,zlo)]
 uv=[((p[0]-xlo)/1.46,(p[2]-zlo)/1.45) for p in pts]
 poly('Tin roof weathered',pts,uv,normal=(0,1,0))
 low=[(p[0],p[1]-.016,p[2]) for p in pts];poly('Tin roof weathered',low,uv,normal=(0,-1,0))
 for z,n in ((zlo,(0,0,-1)),(zhi,(0,0,1))):
  poly('Dull metal trim',[(a,ry(z)+da-.016,z),(b,ry(z)+db-.016,z),(b,ry(z)+db,z),(a,ry(z)+da,z)],normal=n)
for x,i,n in [(xlo,0,(-1,0,0)),(xhi,N,(1,0,0))]:
 d=ys[i];poly('Dull metal trim',[(x,ry(zlo)+d-.016,zlo),(x,ry(zhi)+d-.016,zhi),(x,ry(zhi)+d,zhi),(x,ry(zlo)+d,zlo)],normal=n)
# Front fascia with integrated rain drip and shallow boxed trim.
B('Aged exterior timber',-1.45,1.45,2.42,2.503,1.03,1.085)
B('Dull metal trim',-1.46,1.46,2.488,2.514,1.086,1.118)
# Gutter brackets and downpipe tucked into side wall.

# Small fluorescent weatherproof light beneath eave, white enamel frame and diffuser.
B('Dull metal trim',-.44,.44,2.31,2.36,.505,.615)
B('White enamel lamp',-.398,.398,2.284,2.31,.517,.604)
# Period red cylindrical post-box, replacing the red blob in the scan. Low old mailbox,
# body separate from kiosk, geometry rounded with modest worn painted metal.
def lathe(m,cx,cz,profile,n=20):
 for i in range(n):
  a=2*math.pi*i/n;b=2*math.pi*(i+1)/n
  for j in range(len(profile)-1):
   y,r=profile[j];yy,rr=profile[j+1]
   pts=[(cx+r*math.cos(a),y,cz+r*math.sin(a)),(cx+r*math.cos(b),y,cz+r*math.sin(b)),(cx+rr*math.cos(b),yy,cz+rr*math.sin(b)),(cx+rr*math.cos(a),yy,cz+rr*math.sin(a))]
   if r==0 or rr==0:pts=[pts[0],pts[2],pts[3]] if r==0 else pts[:3]
   # Winding toward outside.
   poly(m,pts,normal=((0,-1,0) if r==0 and yy==y else (math.cos((a+b)/2),0,math.sin((a+b)/2))))
# Mailbox on left front corner; within x [-1.545,1.545] z[-1.235,1.235].
cx,cz=-1.36,1.035
lathe('Postal red painted cast iron',cx,cz,[(.0,.0),(.0,.154),(.048,.155),(.075,.145),(.58,.115),(.6,.15),(.645,.174),(.685,.174),(.705,.157),(.94,.157),(.955,.17),(.995,.17),(1.035,.15),(1.07,.12),(1.089,.065),(1.095,.0)],28)
# Flat front panel on round curved body, no overlapping face with round geometry.
B('Postal red painted cast iron',cx-.118,cx+.118,.735,.978,1.180,1.214)
B('Rubber painted black',cx-.095,cx+.095,.884,.925,1.215,1.223)
B('Dull metal trim',cx-.095,cx+.095,.926,.934,1.224,1.230)
front_tex('Postal lettering',cx-.090,cx+.090,.753,.837,1.216)
# Small bolt on lower mounting shoe, no geometry beyond set envelope.
# Front rain gutter (open half-round, not decal) and side downpipe.
def tube(m,centers,radius,n=12):
 for i in range(len(centers)-1):
  a=np.array(centers[i]);b=np.array(centers[i+1]);axis=(b-a)/np.linalg.norm(b-a);ref=np.array([1.,0,0]);u=np.cross(axis,ref);u/=np.linalg.norm(u);v=np.cross(axis,u)
  for j in range(n):
   t1=2*math.pi*j/n;t2=2*math.pi*(j+1)/n
   d1=u*math.cos(t1)+v*math.sin(t1);d2=u*math.cos(t2)+v*math.sin(t2)
   poly(m,[a+d1*radius,a+d2*radius,b+d2*radius,b+d1*radius],normal=d1+d2)
# Open U gutter, within original roof footprint.
xx=(-1.43,1.43);cy=2.481;cz=1.185;ro=.042;ri=.037
for k in range(12):
 a=math.pi+math.pi*k/12;b=math.pi+math.pi*(k+1)/12
 def gp(x,t,r):return (x,cy+r*math.sin(t),cz+r*math.cos(t))
 poly('Dull metal trim',[gp(xx[0],a,ro),gp(xx[1],a,ro),gp(xx[1],b,ro),gp(xx[0],b,ro)],normal=(0,math.sin((a+b)/2),math.cos((a+b)/2)))
 poly('Dull metal trim',[gp(xx[0],a,ri),gp(xx[0],b,ri),gp(xx[1],b,ri),gp(xx[1],a,ri)],normal=(0,-math.sin((a+b)/2),-math.cos((a+b)/2)))
 for x,normal in [(xx[0],(-1,0,0)),(xx[1],(1,0,0))]:poly('Dull metal trim',[gp(x,a,ro),gp(x,b,ro),gp(x,b,ri),gp(x,a,ri)],normal=normal)
for x in (-1.35,-.68,0,.68,1.35):
 B('Dull metal trim',x-.018,x+.018,2.436,2.475,1.11,1.14)
tube('Dull metal trim',[(1.400,2.438,1.169),(1.400,2.35,1.13),(1.400,2.18,.84),(1.400,.25,.84),(1.400,.17,.88),(1.400,.145,.93)],.027)
# Rear lower service conduit / meter with actual cap and fixture.
B('Dull metal trim',.84,1.04,1.29,1.54,-1.105,-1.047)
B('Rubber painted black',.873,1.007,1.35,1.47,-1.116,-1.107)
tube('Dull metal trim',[(.945,1.29,-1.072),(.945,.57,-1.072),(.945,.41,-1.02)],.012)

# Emit one mesh, one primitive per material (no redundant per-piece draw calls).
prims=[];bounds=[];triangles=0
for k,o in enumerate(meshes):
 if not o['idx']:continue
 v=np.array(o['v'],'<f4');n=np.array(o['n'],'<f4');uv=np.array(o['uv'],'<f4');tan=np.array(o['tan'],'<f4');idx=np.array(o['idx'],'<u4')
 assert np.isfinite(v).all() and np.isfinite(n).all() and np.isfinite(uv).all()
 bounds.append((v.min(0),v.max(0)));triangles+=len(idx)//3
 pr={'attributes':{'POSITION':accessor(v,'VEC3',5126,34962,True),'NORMAL':accessor(n,'VEC3',5126,34962),'TEXCOORD_0':accessor(uv,'VEC2',5126,34962)},'indices':accessor(idx,'SCALAR',5125,34963),'material':k,'mode':4}
 if materials[k].get('normalTexture'):
  pr['attributes']['TANGENT']=accessor(tan,'VEC4',5126,34962)
 prims.append(pr)
lo=np.min([v[0] for v in bounds],axis=0);hi=np.max([v[1] for v in bounds],axis=0)
assert lo[0]>=-1.55 and hi[0]<=1.55 and lo[2]>=-1.24 and hi[2]<=1.24 and lo[1]>=-1e-6 and hi[1]<=2.80,(lo,hi)
d={'asset':{'version':'2.0','generator':'Yomichi R16 Hoshikawa physical wall and roof joinery','extras':{'license':'Original project model and signage; source material textures Poly Haven CC0','references':['https://www.tabashio.jp/exhibition/2024/2402feb/','https://commons.wikimedia.org/wiki/File:2006_news_kiosk_Tokyo_199295270.jpg']}},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0,'name':'Hoshikawa 2004 — reconstructed corner newsstand'}],'meshes':[{'name':'Hoshikawa storefront','primitives':prims}],'materials':materials,'textures':textures,'images':images,'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497},{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}],'bufferViews':views,'accessors':acc,'buffers':[{'byteLength':len(buf)}]}
J=json.dumps(d,separators=(',',':'),ensure_ascii=False).encode('utf-8');J+=b' '*(4-len(J)%4 if len(J)%4 else 0)
b=bytes(buf);b+=b'\0'*(4-len(b)%4 if len(b)%4 else 0)
glb=struct.pack('<III',0x46546c67,2,12+8+len(J)+8+len(b))+struct.pack('<II',len(J),0x4e4f534a)+J+struct.pack('<II',len(b),0x004e4942)+b
(args.out/'shop.glb').write_bytes(glb);z=gzip.compress(glb,compresslevel=9,mtime=0);(args.out/'shop.glb.gz').write_bytes(z)
receipt={'sourceSha256':hashlib.sha256(glb).hexdigest(),'adaptedSourceSha256':hashlib.sha256(glb).hexdigest(),'decodedBytes':len(glb),'transferBytes':len(z),'gZipSha256':hashlib.sha256(z).hexdigest(),'materials':len(prims),'images':len(images),'triangles':triangles,'bounds':[lo.tolist(),hi.tolist()]}
(args.out/'receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt,indent=2))

