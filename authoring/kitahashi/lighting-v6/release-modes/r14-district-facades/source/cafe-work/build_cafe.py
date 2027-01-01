#!/usr/bin/env python3
"""Original Showa kissaten, physically scanned CC0 PBR surfaces and original lettering.
Local coordinates metres, glTF y-up front +Z. Reuses original arch-store collider,
position and yaw. All plans and Japanese names fictional; no photo atlas reused.
"""
import argparse, math, json, struct, gzip, hashlib, io, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
A=argparse.ArgumentParser()
A.add_argument('--scans',type=Path,default=Path('../facade-scans'))
A.add_argument('--linen',type=Path,default=Path('scans'))
A.add_argument('--metal',type=Path,default=Path('../kiosk-work/source-scans'))
A.add_argument('--out',type=Path,default=Path('out'))
args=A.parse_args();args.out.mkdir(parents=True,exist_ok=True)
rng=random.Random(81604)
buf=bytearray();views=[];acc=[];images=[];textures=[];materials=[];meshes=[];mid={};size={}
def append(raw,target=None):
 while len(buf)%4:buf.append(0)
 off=len(buf);buf.extend(raw);d={'buffer':0,'byteOffset':off,'byteLength':len(raw)}
 if target:d['target']=target
 views.append(d);return len(views)-1
def accessor(a,kind,ct,target,limits=False):
 a=np.ascontiguousarray(a);v=append(a.tobytes(),target);row={'bufferView':v,'componentType':ct,'count':len(a),'type':kind}
 if limits:row.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 acc.append(row);return len(acc)-1
def tex(img,name,repeat=True,q=92):
 f=io.BytesIO();img.convert('RGB').save(f,format='JPEG',quality=q,subsampling=0,optimize=True)
 v=append(f.getvalue());images.append({'name':name,'mimeType':'image/jpeg','bufferView':v})
 textures.append({'sampler':0 if repeat else 1,'source':len(images)-1});return len(textures)-1
def src(asset,role,edge=1024):
 p=(args.linen/f'{asset}_{role}_1k.jpg') if asset=='rough_linen' else (args.metal/f'{asset}_{role}_2k.jpg' if asset=='metal_plate_02' else args.scans/f'{asset}_{role}_2k.jpg')
 i=Image.open(p).convert('RGB');i.thumbnail((edge,edge),Image.Resampling.LANCZOS);return i
def scanned(asset,edge=1024):
 d=src(asset,'diff',edge);n=src(asset,'nor_gl',edge);a=src(asset,'arm',edge)
 if asset=='metal_plate_02':
  # Mildly desaturate oxidised steel photography for old silver/copper trim.
  v=np.asarray(d).astype(np.float64);lum=v@np.array([.2126,.7152,.0722]);lum=np.clip(lum/np.mean(lum),.5,1.3)
  d=Image.fromarray(np.clip((.20+.80*lum[:,:,None])*np.array([152,153,149]),0,255).astype('uint8'),'RGB')
 if asset=='rough_linen':
  # Preserve weave/luminance from original photographed cloth; tint to faded cinnabar canvas.
  v=np.asarray(d).astype(np.float64);lum=v[:,:,0]*.2126+v[:,:,1]*.7152+v[:,:,2]*.0722
  lum=np.clip(lum/np.mean(lum),.45,1.65);rgb=lum[:,:,None]*np.array([154,61,49])[None,None,:]
  d=Image.fromarray(np.clip(rgb,0,255).astype('uint8'),'RGB')
 return tex(d,asset+'_albedo'),tex(n,asset+'_normal'),tex(a,asset+'_arm')
defs={k:scanned(k) for k in ['painted_plaster_wall','white_plaster_02','old_planks_02','japanese_cedar_planks','grey_roof_tiles','metal_plate_02','rough_linen']}
def mat(name,base,rough=.85,metal=0,scan=None,norm=.3,alpha=None,mapidx=None,scale=(2.,2.),emit=None):
 p={'baseColorFactor':base,'metallicFactor':metal,'roughnessFactor':rough}
 m={'name':name,'pbrMetallicRoughness':p,'doubleSided':False}
 if scan:
  a,n,arm=defs[scan];p['baseColorTexture']={'index':a};p['metallicRoughnessTexture']={'index':arm};m['normalTexture']={'index':n,'scale':norm};m['occlusionTexture']={'index':arm,'strength':.23}
 if mapidx is not None:p['baseColorTexture']={'index':mapidx}
 if alpha:m['alphaMode']=alpha;m['doubleSided']=True
 if emit:m['emissiveFactor']=emit
 mid[name]=len(materials);size[name]=scale;materials.append(m);meshes.append({'v':[],'n':[],'uv':[],'idx':[]});return name
mat('Showa aged ivory plaster',[.96,.94,.88,1],.98,0,'painted_plaster_wall',.34,scale=(2.,2.))
mat('Side lime stucco',[.82,.85,.8,1],1,0,'white_plaster_02',.32,scale=(1.,1.))
mat('Dark aged wood posts',[.56,.47,.38,1],.93,0,'old_planks_02',.24,scale=(2.,2.))
mat('Cedar siding',[.65,.62,.58,1],.98,0,'japanese_cedar_planks',.30,scale=(1.1,1.1))
mat('Walnut joinery',[.65,.50,.36,1],.88,0,'old_planks_02',.2,scale=(2.,2.))
mat('Plinth concrete',[.52,.53,.49,1],1,0,'white_plaster_02',.42,scale=(1.,1.))
mat('Grey kawara ceramic roof',[.70,.73,.79,1],.95,0,'grey_roof_tiles',.32,scale=(3.,3.))
mat('Dull aluminium rail',[.86,.89,.91,1],.75,.75,'metal_plate_02',.20,scale=(2.,2.))
mat('Warm copper painted metal',[.34,.125,.065,1],.67,.15,'metal_plate_02',.16,scale=(2.,2.))
mat('Faded vermilion woven canvas',[1,.88,.80,1],.98,0,'rough_linen',.32,scale=(.3,.3))
mat('Cream scallop piping',[.69,.54,.36,1],.92)
mat('Old window glass',[.75,.86,.88,.16],.13,0,alpha='BLEND')
mat('Old brass handle',[.41,.27,.12,1],.38,.72)
mat('Dark curtain panel',[.12,.11,.085,1],.95)
mat('Interior warm plaster',[.68,.60,.46,1],.99,0,'painted_plaster_wall',.24,scale=(2.,2.))
mat('Cafe table cedar',[.68,.52,.40,1],.85,0,'japanese_cedar_planks',.26,scale=(1.1,1.1))
mat('Cream eggshell ceramic',[.86,.83,.72,1],.40,0)
mat('Dark coffee',[.057,.028,.014,1],.31,0)
mat('Chair wine upholstery',[.27,.055,.041,1],.90,0)
mat('Milk-glass pendant',[.90,.73,.52,1],.54,0,emit=[.20,.12,.048])
mat('Lace curtain ivory',[.82,.78,.68,.62],.94,alpha='BLEND')
mat('Dusty rubber strip',[.065,.058,.048,1],.95)
mat('Clay pot',[.30,.105,.057,1],.89)
mat('Dark earth',[.080,.052,.032,1],1)
mat('Plant evergreen foliage',[.10,.20,.065,1],.95)
fontp='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'; boldp='/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
def font(s,b=False):return ImageFont.truetype(boldp if b else fontp,s,index=0)
def paper(w,h,col,variation=2):
 n=np.random.default_rng(816+w+h).normal(0,variation,(h,w,1));return Image.fromarray(np.clip(np.array(col)[None,None,:]+n,0,255).astype('uint8'),'RGB')
def center(d,t,y,f,c,w):
 b=d.textbbox((0,0),t,font=f);d.text(((w-(b[2]-b[0]))/2,y),t,font=f,fill=c)
sign=paper(1024,320,(225,216,185));d=ImageDraw.Draw(sign);d.rounded_rectangle((12,12,1011,307),radius=10,outline=(75,53,37),width=8);d.rectangle((26,25,997,294),outline=(147,110,72),width=3)
center(d,'純喫茶　こもれび',27,font(115,True),(91,35,24),1024)
center(d,'COFFEE  ・  TEA  ・  軽食',205,font(46),(62,59,45),1024)
for j in range(26):
 x=rng.randrange(40,980);y=rng.choice([18,297]);d.line((x,y,x+rng.randrange(4,12),y),fill=(168,158,131),width=2)
mat('Original cafe enamel lettering',[1,1,1,1],.68,0,mapidx=tex(sign,'Original fictional Showa kissaten sign',False,94))
menu=paper(512,768,(227,215,186),1.8);d=ImageDraw.Draw(menu);d.rectangle((12,12,499,755),outline=(109,75,51),width=4)
center(d,'本日の献立',29,font(60,True),(92,45,31),512);d.line((35,135,477,135),fill=(117,92,68),width=2)
for j,(title,val) in enumerate([('ブレンド珈琲','300円'),('アイス珈琲','350円'),('紅茶','300円'),('トースト','250円'),('ナポリタン','580円'),('クリームソーダ','420円')]):
 y=162+j*68;d.text((33,y),title,font=font(29),fill=(56,43,33));d.text((380,y),val,font=font(26),fill=(72,49,38))
center(d,'営業時間  8:00 - 19:00',625,font(26),(72,49,38),512); center(d,'昭和五十三年 創業',686,font(27,True),(92,45,31),512)
mat('Original cafe menu',[1,1,1,1],.92,0,mapidx=tex(menu,'Handlettered fictional 2004 menu',False))
openim=paper(256,512,(226,211,178));d=ImageDraw.Draw(openim);d.rectangle((9,9,246,502),outline=(112,47,35),width=6)
for j,c in enumerate('営業中'):center(d,c,34+j*142,font(115,True),(112,47,35),256)
mat('Open sign',[1,1,1,1],.88,0,mapidx=tex(openim,'Original Open sign',False))
def poly(m,pts,uv=None,normal=None):
 o=meshes[mid[m]];p=np.asarray(pts,dtype=np.float64);n=np.cross(p[1]-p[0],p[2]-p[0]);l=np.linalg.norm(n)
 if l<1e-10:raise ValueError(('degenerate',m,pts))
 n=n/l
 if normal is not None and np.dot(n,normal)<0:p=p[::-1];n=-n;uv=None if uv is None else uv[::-1]
 if uv is None:
  axis=np.argmax(np.abs(n));uax=0 if axis!=0 else 2;vax=1 if axis!=1 else 2
  wh=size[m];uv=np.stack([p[:,uax]/wh[0],-p[:,vax]/wh[1]],axis=1)
 i=len(o['v']);o['v']+=p.tolist();o['n']+=[n.tolist()]*len(p);o['uv']+=np.array(uv).tolist()
 for j in range(1,len(p)-1):o['idx'] += [i,i+j,i+j+1]
def box(m,x0,x1,y0,y1,z0,z1,front=None,top=None,uvfront=None):
 assert x1>x0 and y1>y0 and z1>z0
 a,b,c,e,f,g=(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1)
 h,i=(x1,y1,z1),(x0,y1,z1)
 poly(m,[b,a,e,c],normal=(0,0,-1));poly(front or m,[f,g,h,i],uvfront,normal=(0,0,1))
 poly(m,[a,f,i,e],normal=(-1,0,0));poly(m,[g,b,c,h],normal=(1,0,0));poly(top or m,[e,i,h,c],normal=(0,1,0));poly(m,[a,b,g,f],normal=(0,-1,0))
def plane(m,x0,x1,y0,y1,z):
 poly(m,[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[(0,1),(1,1),(1,0),(0,0)],normal=(0,0,1))
def cylinder(m,x,y,z,r,h,segments=18,r2=None):
 r2=r if r2 is None else r2
 for i in range(segments):
  a=2*math.pi*i/segments;b=2*math.pi*(i+1)/segments
  p0=(x+r*math.cos(a),y,z+r*math.sin(a));p1=(x+r*math.cos(b),y,z+r*math.sin(b));p2=(x+r2*math.cos(b),y+h,z+r2*math.sin(b));p3=(x+r2*math.cos(a),y+h,z+r2*math.sin(a))
  poly(m,[p0,p1,p2,p3],[(i/segments,1),((i+1)/segments,1),((i+1)/segments,0),(i/segments,0)],normal=(math.cos((a+b)/2),0,math.sin((a+b)/2)))
  if r>0:poly(m,[(x,y,z),p0,p1],normal=(0,-1,0))
  if r2>0:poly(m,[(x,y+h,z),p3,p2],normal=(0,1,0))
B=box
# Existing narrow lot, original front facade plane around z=-2.1.
# Separate floor shell, wall volumes and true opening recesses; no fill across glass.
B('Plinth concrete',-2.02,1.72,0,.145,-6.95,-.26)
B('Cafe table cedar',-1.86,1.55,.145,.20,-6.82,-2.04)
for xa,xb in [(-2.03,-1.88),(1.55,1.72)]:
 B('Side lime stucco',xa,xb,.52,6.00,-6.94,-2.02)
 B('Plinth concrete',xa,xb,.145,.52,-6.94,-2.02)
# Main back, first-floor interior and top floor closed volumes
B('Side lime stucco',-1.88,1.55,.20,6.00,-6.94,-6.77)
B('Interior warm plaster',-1.875,1.545,3.02,3.18,-6.76,-2.23)
B('Interior warm plaster',-1.875,1.545,5.81,5.99,-6.76,-2.23)
# Exterior lower cheeks and timber-frame posts. Ground panes have visible interior.
B('Showa aged ivory plaster',-1.88,-1.46,.20,3.17,-2.24,-2.04)
B('Showa aged ivory plaster',1.19,1.55,.20,3.17,-2.24,-2.04)
B('Dark aged wood posts',-1.45,1.19,2.63,3.17,-2.23,-2.025)
for x in (-1.47,-.36,.76,1.19):B('Dark aged wood posts',x-.045,x+.045,.201,2.65,-2.12,-1.995)
# left and centre glass display windows above wood knee panels
for a,b in [(-1.418,-.405),(-.315,.718)]:
 B('Cedar siding',a,b,.205,.76,-2.16,-2.065)
 B('Walnut joinery',a,b,.7602,.79,-2.08,-1.97)
 B('Walnut joinery',a,b,2.53,2.605,-2.08,-1.97)
 for xx in (a+.025,b-.025):
  B('Dull aluminium rail',xx-.018,xx+.018,.785,2.535,-2.065,-2.012)
 B('Dull aluminium rail',a+.025,b-.025,1.57,1.605,-2.061,-2.01)
 plane('Old window glass',a+.043,b-.043,.80,1.568,-2.037)
 plane('Old window glass',a+.043,b-.043,1.609,2.523,-2.037)
# Wooden entrance door centered on right; single sheet glass, not opaque blue cube.
B('Walnut joinery',.805,1.147,.21,.73,-2.16,-2.045)
B('Walnut joinery',.805,.865,.73,2.60,-2.16,-2.045)
B('Walnut joinery',1.087,1.147,.73,2.60,-2.16,-2.045)
B('Walnut joinery',.865,1.087,2.50,2.60,-2.16,-2.045)
B('Walnut joinery',.865,1.087,1.52,1.56,-2.16,-2.045)
plane('Old window glass',.866,1.086,.735,1.516,-2.08)
plane('Old window glass',.866,1.086,1.566,2.495,-2.08)
B('Old brass handle',1.065,1.094,1.04,1.17,-2.04,-1.99)
# Frame surrounds and stone threshold / physical stairs.
B('Plinth concrete',-1.57,1.30,.146,.188,-2.05,-1.77)

B('Dusty rubber strip',.80,1.15,.202,.213,-2.04,-1.94)
# Black enamel and embossed sign: dimensional backing and narrow brass screws.
B('Dark aged wood posts',-1.82,1.47,3.27,3.88,-2.15,-2.01)
B('Dull aluminium rail',-1.785,1.435,3.305,3.845,-2.009,-1.98,front='Original cafe enamel lettering',uvfront=[(0,1),(1,1),(1,0),(0,0)])
# Genuine timber framework on upper story, plaster panels and stone under eaves.
B('Showa aged ivory plaster',-1.88,1.55,3.18,3.27,-2.25,-2.04)
B('Showa aged ivory plaster',-1.88,1.55,3.88,4.12,-2.25,-2.04)
B('Showa aged ivory plaster',-1.88,-1.46,4.12,5.43,-2.26,-2.04)
B('Showa aged ivory plaster',-.15,.11,4.12,5.43,-2.26,-2.04)
B('Showa aged ivory plaster',1.19,1.55,4.12,5.43,-2.26,-2.04)
B('Showa aged ivory plaster',-1.88,1.55,5.43,6.00,-2.25,-2.04)
# Deep windows, actual frames and curtain behind the glass. Dark interior wall behind.
for aa,bb in [(-1.46,-.15),(.11,1.19)]:
 B('Dark aged wood posts',aa,bb,4.115,4.18,-2.225,-1.995)
 B('Dark aged wood posts',aa,bb,5.36,5.43,-2.225,-1.995)
 for x in (aa+.025,(aa+bb)/2,bb-.025):
  B('Walnut joinery',x-.024,x+.024,4.18,5.36,-2.20,-2.00)
 B('Dark curtain panel',aa+.028,bb-.028,4.18,5.36,-2.42,-2.39)
 for i in range(7):
  a=aa+.045+i*(bb-aa-.09)/7; b=a+(bb-aa-.09)/7*.76
  plane('Lace curtain ivory',a,b,4.19,5.32,-2.34-rng.uniform(0,.015))
 for a,b in [(aa+.05,(aa+bb)/2-.027),((aa+bb)/2+.027,bb-.05)]:plane('Old window glass',a,b,4.185,5.355,-2.08)
B('Dark aged wood posts',-2.04,1.74,5.86,6.04,-2.13,-1.93)
# Low authentic gray clay roofing. Roof planes match pitch; raised ridge and end edges.
for xa,xb,ya,yb in [(-2.155,-.15,6.03,6.57),(-.15,1.91,6.57,6.03)]:
 poly('Grey kawara ceramic roof',[(xa,ya,-6.985),(xb,yb,-6.985),(xb,yb,-1.86),(xa,ya,-1.86)],normal=(0,1,0))
 # Eave thickness underside and edge
 xx,yy=(xa,ya) if xa<-.2 else (xb,yb)
 poly('Dark aged wood posts',[(xx,yy-.12,-6.985),(xx,yy,-6.985),(xx,yy,-1.86),(xx,yy-.12,-1.86)],normal=(-1 if xa<-.2 else 1,0,0))
 poly('Dark aged wood posts',[(xa,ya-.12,-1.86),(xa,ya,-1.86),(xb,yb,-1.86),(xb,yb-.12,-1.86)],normal=(0,0,1))
 poly('Dark aged wood posts',[(xa,ya-.12,-6.985),(xb,yb-.12,-6.985),(xb,yb,-6.985),(xa,ya,-6.985)],normal=(0,0,-1))
# Close triangular gables, roof underside. Front real wall under roof; no void.
poly('Showa aged ivory plaster',[(-2.03,6.0,-2.06),(-.15,6.54,-2.06),(1.72,6.0,-2.06)],normal=(0,0,1))
poly('Side lime stucco',[(-2.03,6.0,-6.94),(1.72,6.0,-6.94),(-.15,6.54,-6.94)],normal=(0,0,-1))
B('Grey kawara ceramic roof',-.24,-.06,6.57,6.65,-6.985,-1.86)
B('Warm copper painted metal',-2.12,-2.065,5.90,5.985,-6.97,-1.87)
B('Warm copper painted metal',1.81,1.89,5.90,5.985,-6.97,-1.87)
# Atmospheric rainwater downpipe and a period AC side unit. Real parts not decals.
B('Warm copper painted metal',1.725,1.785,.25,5.95,-2.40,-2.335)
B('Dull aluminium rail',1.728,1.82,4.74,4.81,-2.425,-2.315)
B('Dull aluminium rail',1.726,1.82,2.73,2.80,-2.425,-2.315)
B('Dull aluminium rail',1.726,1.82,.64,.71,-2.425,-2.315)
B('Dull aluminium rail',1.73,1.99,3.82,4.25,-3.43,-2.72)
for z in np.linspace(-3.38,-2.77,9):B('Dusty rubber strip',1.99,2.008,3.86,4.21,z,z+.012)
B('Dull aluminium rail',.82,1.16,6.21,6.89,-4.47,-4.20)
B('Warm copper painted metal',.79,1.19,6.88,6.94,-4.50,-4.16)
# Awning: continuous 2-sided thick woven canvas with softly bowed ribs.
# Tip z=-.04 remains inside the measured source footprint.
ax0,ax1=-2.08,1.69; z0,z1=-2.025,-.055
def awn_y(t):return 3.23-.38*t-.09*math.sin(math.pi*t)
for k in range(20):
 t0,t1=k/20,(k+1)/20;za=z0+(z1-z0)*t0;zb=z0+(z1-z0)*t1;ya,yb=awn_y(t0),awn_y(t1)
 u0,u1=0.,(ax1-ax0)/.30;v0,v1=(za-z0)/.30,(zb-z0)/.30
 uv=[(u0,v0),(u1,v0),(u1,v1),(u0,v1)]
 poly('Faded vermilion woven canvas',[(ax0,ya,za),(ax1,ya,za),(ax1,yb,zb),(ax0,yb,zb)],uv,normal=(0,1,0))
 poly('Faded vermilion woven canvas',[(ax0,ya-.012,za),(ax0,yb-.012,zb),(ax1,yb-.012,zb),(ax1,ya-.012,za)],normal=(0,-1,0))
 for x,n in [(ax0,(-1,0,0)),(ax1,(1,0,0))]:poly('Faded vermilion woven canvas',[(x,ya-.012,za),(x,ya,za),(x,yb,zb),(x,yb-.012,zb)],normal=n)
# Scalloped canvas valance, tailored borders, distinct geometry instead of stretched flat picture.
for j in range(13):
 a=ax0+j*(ax1-ax0)/13;b=ax0+(j+1)*(ax1-ax0)/13;xs=np.linspace(a,b,6)
 for k in range(5):
  xa,xb=xs[k],xs[k+1]; ta=k/5;tb=(k+1)/5;ya=2.75-.055*math.sin(math.pi*ta);yb=2.75-.055*math.sin(math.pi*tb)
  poly('Faded vermilion woven canvas',[(xa,ya,z1),(xb,yb,z1),(xb,awn_y(1),z1),(xa,awn_y(1),z1)],normal=(0,0,1))
  poly('Faded vermilion woven canvas',[(xa,ya,z1-.013),(xa,awn_y(1)-.012,z1-.013),(xb,awn_y(1)-.012,z1-.013),(xb,yb,z1-.013)],normal=(0,0,-1))
  poly('Cream scallop piping',[(xa,ya-.014,z1+.001),(xb,yb-.014,z1+.001),(xb,yb,z1+.001),(xa,ya,z1+.001)],normal=(0,0,1))
# Hardware bars and side arm structure. Underneath avoids coplanar cloth.
B('Dull aluminium rail',ax0+.04,ax1-.04,2.82,2.85,-.078,-.043)
for xx in (ax0+.07,ax1-.07):
 for k in range(20):
  t0,t1=k/20,(k+1)/20;za=z0+(z1-z0)*t0;zb=z0+(z1-z0)*t1;ya,yb=awn_y(t0)-.045,awn_y(t1)-.045
  poly('Dull aluminium rail',[(xx-.012,ya,za),(xx+.012,ya,za),(xx+.012,yb,zb),(xx-.012,yb,zb)],normal=(0,1,0))
 poly('Warm copper painted metal',[(xx-.018,2.47,-2.04),(xx+.018,2.47,-2.04),(xx+.018,2.82,-.09),(xx-.018,2.82,-.09)],normal=(0,1,0))
# Menu in genuine wooden wall frame; depth, trim, original Japanese print.
B('Dark aged wood posts',-1.87,-1.50,.91,1.58,-2.02,-1.965)
B('Walnut joinery',-1.852,-1.518,.93,1.56,-1.964,-1.947,front='Original cafe menu',uvfront=[(0,1),(1,1),(1,0),(0,0)])
B('Walnut joinery',.89,1.08,1.83,2.21,-2.04,-2.013,front='Open sign',uvfront=[(0,1),(1,1),(1,0),(0,0)])
# Interior sightline: lightly illuminated actual coffee counter, tables, chairs and cups.
B('Interior warm plaster',-1.88,-1.84,.20,3.00,-6.76,-2.24)
B('Interior warm plaster',1.505,1.55,.20,3.00,-6.76,-2.24)
B('Interior warm plaster',-1.84,1.50,.2,3.0,-6.769,-6.73)
B('Cedar siding',-1.83,1.49,.201,.93,-6.76,-6.70)
# window tables
for x,z in [(-.92,-3.12),(.16,-3.12),(-.93,-4.80),(.16,-4.80)]:
 B('Cafe table cedar',x-.36,x+.36,.88,.93,z-.32,z+.32)
 for xx in (x-.28,x+.28):
  for zz in (z-.24,z+.24):B('Walnut joinery',xx-.028,xx+.028,.2,.88,zz-.028,zz+.028)
 for zz in (z-.56,z+.56):
  B('Chair wine upholstery',x-.25,x+.25,.63,.70,zz-.22,zz+.22)
  for xx in (x-.20,x+.20):
   for z2 in (zz-.17,zz+.17):B('Walnut joinery',xx-.023,xx+.023,.2,.63,z2-.023,z2+.023)
  sgn=1 if zz>z else -1; zb=zz+sgn*.18
  B('Walnut joinery',x-.245,x+.245,.70,1.05,zb-.035,zb+.035)
  B('Chair wine upholstery',x-.20,x+.20,.79,1.02,zb-.041,zb+.041)
 # Coffee cup/saucer and small napkin container.
 cylinder('Cream eggshell ceramic',x+.12,.930,z-.05,.075,.010,24)
 cylinder('Cream eggshell ceramic',x+.12,.940,z-.05,.038,.070,20,.044)
 cylinder('Dark coffee',x+.12,1.010,z-.05,.039,.002,20)
 B('Cream eggshell ceramic',x-.19,x-.08,.930,.985,z+.02,z+.09)
# Counter and bar appliances in rear, shelves through window.
B('Cedar siding',-.37,1.46,.20,1.18,-6.20,-5.70)
B('Cafe table cedar',-.42,1.49,1.18,1.235,-6.29,-5.59)
B('Dull aluminium rail',.70,1.15,1.235,1.56,-6.13,-5.79)
B('Dusty rubber strip',.725,1.125,1.30,1.52,-5.787,-5.762)
for y in (1.39,1.74,2.08):
 B('Cafe table cedar',-.35,1.43,y,y+.045,-6.65,-6.30)
 for x in np.linspace(-.25,1.3,8):
  cylinder('Cream eggshell ceramic',float(x),y+.045,-6.43,.039,.082,12,.049)
for x,z in [(-.90,-3.1),(.28,-3.1),(-.90,-4.8),(.28,-4.8)]:
 B('Warm copper painted metal',x-.008,x+.008,2.57,3.0,z-.008,z+.008)
 cylinder('Milk-glass pendant',x,2.38,z,.14,.19,20,.055)
# A small plant at threshold, physical leaves. No modern branding/people.
cylinder('Clay pot',-1.53,.145,-1.05,.155,.225,20,.19)
cylinder('Dark earth',-1.53,.362,-1.05,.17,.009,20)
for i in range(18):
 a=2*math.pi*i/18;h=rng.uniform(.08,.36);r=rng.uniform(.09,.20);x=-1.53;z=-1.05
 u=(math.cos(a),0,math.sin(a));v=(-math.sin(a),0,math.cos(a))
 pa=(x,.369,z);tip=(x+r*u[0],.369+h,z+r*u[2]);leafmid=(x+r*.48*u[0],.4+h*.55,z+r*.48*u[2])
 p1=(leafmid[0]+.035*v[0],leafmid[1],leafmid[2]+.035*v[2]);p2=(leafmid[0]-.035*v[0],leafmid[1],leafmid[2]-.035*v[2])
 poly('Plant evergreen foliage',[pa,p1,tip,p2]);poly('Plant evergreen foliage',[p2,tip,p1,pa])
# Serialize deterministic compact GLB. All materials, UVs and normals explicit.
prims=[];allpos=[]
for i,o in enumerate(meshes):
 if not o['idx']:continue
 P=np.asarray(o['v'],dtype='<f4');N=np.asarray(o['n'],dtype='<f4');U=np.asarray(o['uv'],dtype='<f4');IX=np.array(o['idx'],dtype='<u2' if len(P)<65536 else '<u4')
 allpos.append(P)
 a=accessor(P,'VEC3',5126,34962,True);n=accessor(N,'VEC3',5126,34962);u=accessor(U,'VEC2',5126,34962);idx=accessor(IX,'SCALAR',5123 if IX.dtype.itemsize==2 else 5125,34963)
 attributes={'POSITION':a,'NORMAL':n,'TEXCOORD_0':u}
 if 'normalTexture' in materials[i]:
  tri=IX.reshape(-1,3);d1=P[tri[:,1]]-P[tri[:,0]];d2=P[tri[:,2]]-P[tri[:,0]]
  q1=U[tri[:,1]]-U[tri[:,0]];q2=U[tri[:,2]]-U[tri[:,0]];det=q1[:,0]*q2[:,1]-q1[:,1]*q2[:,0]
  assert (np.abs(det)>1e-10).all()
  t=(d1*q2[:,1,None]-d2*q1[:,1,None])/det[:,None];bt=(d2*q1[:,0,None]-d1*q2[:,0,None])/det[:,None]
  tv=np.zeros_like(P,dtype=np.float64);bv=np.zeros_like(P,dtype=np.float64)
  for k in range(3):
   np.add.at(tv,tri[:,k],t);np.add.at(bv,tri[:,k],bt)
  tv-=N*np.sum(tv*N,axis=1,keepdims=True);tv/=np.linalg.norm(tv,axis=1,keepdims=True)
  sign=np.where(np.sum(np.cross(N,tv)*bv,axis=1)<0,-1.,1.)
  T=np.column_stack((tv,sign)).astype('<f4')
  attributes['TANGENT']=accessor(T,'VEC4',5126,34962)
 prims.append({'attributes':attributes,'indices':idx,'material':i,'mode':4})
P=np.concatenate(allpos)
bounds=[P.min(0).tolist(),P.max(0).tolist()]
doc={'asset':{'version':'2.0','generator':'Yomichi original kissaten builder 1.0','extras':{'license':'Original geometry and fictional graphics for Yomichi; texture source Poly Haven CC0, see credits.'}},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0,'name':'Komorebi Showa cafe'}],'meshes':[{'name':'Physical two-storey narrow cafe','primitives':prims}],'buffers':[{'byteLength':len(buf)}],'bufferViews':views,'accessors':acc,'materials':materials,'images':images,'textures':textures,'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497},{'magFilter':9729,'minFilter':9987,'wrapS':33071,'wrapT':33071}]}
j=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode();j+=b' '*((-len(j))%4);buf.extend(b'\0'*((-len(buf))%4));glb=struct.pack('<III',0x46546c67,2,28+len(j)+len(buf))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(buf),0x004e4942)+bytes(buf)
gz=gzip.compress(glb,compresslevel=8,mtime=0);(args.out/'store.glb').write_bytes(glb);(args.out/'store.glb.gz').write_bytes(gz)
receipt={'bounds':bounds,'triangles':sum(len(o['idx'])//3 for o in meshes),'vertices':sum(len(o['v']) for o in meshes),'primitiveCount':len(prims),'materials':len(materials),'images':len(images),'decodedBytes':len(glb),'transferBytes':len(gz),'sourceSha256':hashlib.sha256(glb).hexdigest(),'gzipSha256':hashlib.sha256(gz).hexdigest(),'scans':list(defs)}
(args.out/'receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt,indent=2))
