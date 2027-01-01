"""Compile original R21 and replacement records into a small WebGL stream, in the exact same order as the native BVH lighting input."""
from pathlib import Path
from array import array
from PIL import Image,ImageStat
import numpy as np
import gzip,json,struct,hashlib,math,re,sys,shutil
BASE=Path(__file__).resolve().parents[1];OUT=BASE/'build';OUT.mkdir(exist_ok=True,parents=True)
def load(p):return json.load(gzip.open(p,'rt') if p.suffix=='.gz' else open(p))
def writegz(p,b):
 with open(p,'wb')as f:
  with gzip.GzipFile(fileobj=f,mode='wb',compresslevel=6,mtime=0)as z:z.write(b)
s=load(BASE/'sources/r21-scene.json.gz')
# Distinct physical materials and metric tile dimensions. IDs address a small PBR texture array, not shader coloration of unstructured noise.
physical=['neutral','clean_asphalt','beige_wall_001','japanese_cedar_planks','grey_roof_tiles','japanese_wooden_wall','brown_mud_03','concrete_floor_02','forest_floor','bark','leaf']
scale=[1,2.0,2.6,2.0,1.6,1.9,2.0,2,1,1,1]
solids=s['cut'];acts=s['acts'];mats={};rec=list(s['geo']);del s
allnew=[];remove=set(); boxcuts=[]; plantinst=[]; additives=[]; removeCuts=set(); corridor=[]; extraWalk=[]
for k in ['street','gardens','streetprops','pavement','southturn','rail-court','northlane','occupied-court','cycle-repair','rail-gardens','upper-floor-fix','practicals','daylight-fronts','north-side-gardens','rail-service','rail-verges']:
 p=BASE/f'sources/{k}.json.gz';q=BASE/f'sources/{k}.json'
 if not (p.exists() or q.exists()):continue
 h=load(p if p.exists() else q);overrides=set(h.get('removeObjects',[]));allnew=[g for g in allnew if g[3] not in overrides];solids=[g for g in solids if g[-1] not in overrides and g[-1] not in h.get('removeCuts',[])];corridor+=h.get('walkLoop',[]);extraWalk+=h.get('extraWalk',[]);mats.update({int(k):v for k,v in h.get('materials',{}).items()});remove.update(h.get('removeObjects',[]));removeCuts.update(h.get('removeCuts',[]));boxcuts+=h.get('replacementAABB',[]);allnew+=h.get('geo',[]);plantinst+=h.get('instances',[]);solids+=h.get('cut',[]);acts+=h.get('actions',h.get('acts',[]));additives.append(k)
remove.add('Context real crown mass placeholder')
rec=[q for q in rec if q[3] not in remove]+allnew;solids=[q for q in solids if q[-1] not in remove and q[-1] not in removeCuts]
names={};geom=bytearray();soup=array('f');opt=bytearray();hdr=array('f');ntri=0;glassCount=0; alpha=array('f')
def rank(name,role):
 l=name.lower();m=mats.get(role,{})
 if role>=130:
  t=str(m.get('texture',m.get('scan',m.get('pbr',m.get('name',name))))).lower();l+=' '+t
  for i,k in enumerate(physical):
   if k in t and i:return i
 if role==0 or 'asphalt' in l or 'carriageway' in l:return 1
 if any(w in l for w in ('foliage','leaf','leaves','lamina','petal','flower')):return 10
 if any(w in l for w in ('twig','branch','trunk','roots','scaffold','real fork','bark')):return 9
 if any(w in l for w in ('ceramic','roof cover','ridge tile','kawara',' tile','pantile')):return 4
 if any(w in l for w in ('gutter','metal','wire','pipe','cable','glass','aluminium','aluminum','galvan','barge','sign','noren','lamps','sash','bicycle')):return 0
 if any(w in l for w in ('soil',' earth','treebed','apron','ground','terrain','shoulder')):return 6
 if any(w in l for w in ('gravel','concrete','stone','slab','drain','retaining','pavement','threshold','sill')):return 7
 if any(w in l for w in ('cedar','timber','plank','sugi','lath','wood','oak','soffit','joinery','posts')):return 3
 if any(w in l for w in ('wall','facade','gable','plaster','infill','building','rake','masonry')):return 2
 return 0
def classify(name,role,mt):
 l=(name+' '+str(mt.get('name',''))).lower()
 glass=mt.get('transmission',0) not in [False,0,None] or bool(re.search(r'\b(glazing|glass pane|window glass|real glass)\b',l))
 leaf=any(w in l for w in (' foliage',' leaf',' leaves','lamina','petal','flower'))or role==54
 metal=any(w in l for w in ('steel','galvan','aluminium','aluminum','chrome','wire','zinc','metal','railway rail'))
 return 1 if glass else 2 if leaf else 4 if metal else 0
# Duplicate large quads are triangulated exactly; CCW fixes solely for singular/source reversed normals.
for v,n,c,name,uv,r,*extra in rec:
 if len(v)!=4 or len(n)!=3:continue
 tid=rank(name,r);mt=mats.get(r,{}); special=180<=r<=185 or 166<=r<=171
 if not isinstance(c,int):c=int(str(c).strip('#'),16) if isinstance(c,str) else (int(c[0]*255)<<16|int(c[1]*255)<<8|int(c[2]*255))
 rgb=[c>>16&255,c>>8&255,c&255];fl=classify(name,r,mt);tc=tid if tid<8 else 0
 if 166<=r<=171:
  # Means are used by diffuse BVH, but the actual pixels are read unmultiplied for lettering.
  pass
 if r==0 or r in (210,215,217):
  rgb=[69,70,70] if r!=215 else [62,64,64]
 if r==226:rgb=[60,62,62]
 if r in (211,216):
  rgb=[112,111,105]if r==211 else [116,112,104]
 if 'vulcanized rubber' in mt.get('name','') or 'tyre' in name.lower():rgb=[51,51,48];fl=0;tc=0
 if r==54:fl=2;tc=9
 if r==186:tc=20
 if r in (232,233,234,235):tc={232:21,233:22,234:3,235:6}[r]
 if r==187:tc=23;fl=2
 rough=mt.get('roughness',0.18 if fl==1 else .42 if fl==4 else .78);rough=rough if isinstance(rough,(int,float)) else .78
 if 180<=r<=185:tc=8+r-180;fl=2
 if 166<=r<=171:tc=14+r-166
 if mt.get('metallic',0)>.45:fl=4
 norm=[max(-127,min(127,round(x*127)))for x in n]
 def pu(i):
  p=v[i];
  # A single physically continuous road-scale chart: the road twists and the roller direction changes along the lane.
  # This prevents the aggregate scan from forming a Cartesian grid aligned with the player's viewpoint.
  if r in (210,217):
   x,y,z=p;return [(x+.35*math.sin(z*.219)+.07*math.sin(z*.463+x*.41))/1.87,(-z+.51*math.sin(x*.53+z*.119)+.13*math.sin(z*.31-x*.21))/1.89]
  if r==54:return ([0,0],[1,0],[1,1],[0,1])[i]
  ab=[abs(x)for x in n];h=ab.index(max(ab))
  if 166<=r<=171:return [uv[i][0],1-uv[i][1]]
  if r>=130 and uv:return uv[i]
  return (p[0]/scale[tid],-p[2]/scale[tid]) if h==1 else (p[2]/scale[tid],p[1]/scale[tid]) if h==0 else(p[0]/scale[tid],p[1]/scale[tid])
 for idx in ((0,1,2),(0,2,3)):
  a,b,d=[v[i]for i in idx]
  if a==b or b==d or a==d:continue
  dx,dy,dz=[b[j]-a[j] for j in range(3)];ex,ey,ez=[d[j]-a[j] for j in range(3)]
  area=(dy*ez-dz*ey,dz*ex-dx*ez,dx*ey-dy*ex)
  if sum(q*q for q in area)<1e-14:continue
  if sum(area[j]*n[j] for j in range(3))<0:
   idx=(idx[0],idx[2],idx[1]);a,b,d=[v[i]for i in idx]
  ntri+=1;glassCount+=int(fl==1)
  alpha.extend([*pu(idx[0]),*pu(idx[1]),*pu(idx[2]),float(6 if tc==23 else tc-8)]if 8<=tc<=13 or tc==23 else[0,0,0,0,0,0,-1])
  for i in idx:
   geom.extend(struct.pack('<3f4b2f4B',*v[i],*norm,fl,*pu(i),*rgb,tc))
  soup.extend([*a,*b,*d,*(e/255 for e in rgb)]);opt.append(1 if fl==1 else 2 if fl==2 else 0)
  hdr.extend([.23,.29,.38,1,.8,0])
 names[name]=names.get(name,0)+1
writegz(OUT/'scene.bin.gz',geom);(OUT/'bake-input.f32').write_bytes(soup.tobytes());(OUT/'optics.bin').write_bytes(opt)
(OUT/'bake-input.f32.alpha-uv.f32').write_bytes(alpha.tobytes())
avg=[]
(OUT/'maps').mkdir(exist_ok=True)
for i,k in enumerate(physical[:8]):
 ap=BASE/'sources/scans'/f'{k}_diff.jpg';npth=BASE/'sources/scans'/f'{k}_nor_gl.jpg';rp=BASE/'sources/scans'/f'{k}_arm.jpg'
 src=Image.open(ap).convert('RGB')if ap.exists()else Image.new('RGB',(4,4),(180,180,180))
 # Point calibrates sRGB asset average vs authored sRGB face tone for independent PBR lighting.
 av=ImageStat.Stat(src.resize((64,64))).mean;avg.append([round(x/255,4) for x in av])
 src.resize((512,512),Image.Resampling.LANCZOS).save(OUT/'maps'/f'{i}-c.webp',quality=86,method=4)
 nm=Image.open(npth).convert('RGB').resize((512,512),Image.Resampling.LANCZOS)if npth.exists()else Image.new('RGB',(512,512),(127,127,255))
 arm=Image.open(rp).convert('RGB').resize((512,512),Image.Resampling.LANCZOS)if rp.exists()else Image.new('RGB',(512,512),(255,185,0))
 Image.merge('RGB',(nm.getchannel('R'),nm.getchannel('G'),arm.getchannel('G'))).save(OUT/'maps'/f'{i}-n.webp',quality=90,method=4)
alpha_data=bytearray(struct.pack('<3I',256,256,7))
extra=[]
for i in range(8,20):
 leaf=i<14;rid=180+i-8 if leaf else 166+i-14
 f=BASE/'sources/foliage-materials'/f'{rid}-base.png' if leaf else BASE/'sources/signs'/f'{rid}.png'
 im=Image.open(f).convert('RGBA') if f.exists() else Image.new('RGBA',(1,1),(180,180,180,255))
 if leaf:
  af=BASE/'sources/foliage-materials'/f'{rid}-alpha.png'
  if af.exists():im.putalpha(Image.open(af).convert('L').resize(im.size))
  alpha_data.extend(im.getchannel('A').resize((256,256),Image.Resampling.LANCZOS).tobytes())
  av=ImageStat.Stat(im.convert('RGB'),mask=im.getchannel('A')).mean
  avg.append([round(x/255,4) for x in av])
 else:avg.append([1.,1.,1.])
 extra.append(('leaf ' if leaf else 'sign ')+str(rid))
 im=im.resize((512,512),Image.Resampling.LANCZOS);im.save(OUT/'maps'/f'{i}-c.webp',quality=92,method=4)
 nf=BASE/'sources/foliage-materials'/f'{rid}-normal.png';rf=BASE/'sources/foliage-materials'/f'{rid}-roughness.png'
 nm=Image.open(nf).convert('RGB').resize((512,512))if leaf and nf.exists()else Image.new('RGB',(512,512),(128,128,255))
 rough=Image.open(rf).convert('L').resize((512,512))if leaf and rf.exists()else Image.new('L',(512,512),190)
 Image.merge('RGB',(nm.getchannel('R'),nm.getchannel('G'),rough)).save(OUT/'maps'/f'{i}-n.webp',quality=94)
(OUT/'bake-input.f32.alpha.u8').write_bytes(alpha_data)
bf=BASE/'sources/foliage-materials';bn=bf/'sakura_bark_Diffuse.jpg'
if bn.exists():
 im=Image.open(bn).convert('RGB').resize((512,512));avg.append([float(x)/255 for x in ImageStat.Stat(im).mean]);im.save(OUT/'maps/20-c.webp',quality=90,method=4)
 normal=Image.open(bf/'sakura_bark_nor_gl.jpg').convert('RGB').resize((512,512));rough=Image.open(bf/'sakura_bark_arm.jpg').convert('RGB').resize((512,512)).getchannel('G');Image.merge('RGB',(normal.getchannel('R'),normal.getchannel('G'),rough)).save(OUT/'maps/20-n.webp',quality=90,method=4);extra.append('Sakura bark (CC0)')
# Two measured PBR finishes and independent Acer palmatum foliage, without hijacking old tile slots.
for i,k in [(21,'rough_wood'),(22,'plastered_wall')]:
 ap=BASE/'sources/scans'/f'{k}_diff.jpg';npth=BASE/'sources/scans'/f'{k}_nor_gl.jpg';rp=BASE/'sources/scans'/f'{k}_arm.jpg'
 im=Image.open(ap).convert('RGB').resize((512,512),Image.Resampling.LANCZOS);avg.append([v/255 for v in ImageStat.Stat(im).mean]);extra.append(k)
 im.save(OUT/'maps'/f'{i}-c.webp',quality=90,method=4)
 normal=Image.open(npth).convert('RGB').resize((512,512),Image.Resampling.LANCZOS);rough=Image.open(rp).convert('RGB').resize((512,512),Image.Resampling.LANCZOS).getchannel('G')
 Image.merge('RGB',(normal.getchannel('R'),normal.getchannel('G'),rough)).save(OUT/'maps'/f'{i}-n.webp',quality=90,method=4)
im=Image.open(bf/'187-base.png').convert('RGBA');mask=Image.open(bf/'187-alpha.png').convert('L');im.putalpha(mask)
avg.append([v/255 for v in ImageStat.Stat(im.convert('RGB'),mask=mask).mean]);extra.append('Acer palmatum August branches')
im.resize((512,512),Image.Resampling.LANCZOS).save(OUT/'maps/23-c.webp',quality=92,method=4)
normal=Image.open(bf/'187-normal.png').convert('RGB').resize((512,512));rough=Image.open(bf/'187-roughness.png').convert('L').resize((512,512))
Image.merge('RGB',(normal.getchannel('R'),normal.getchannel('G'),rough)).save(OUT/'maps/23-n.webp',quality=90,method=4)
alpha_data.extend(mask.resize((256,256),Image.Resampling.LANCZOS).tobytes());(OUT/'bake-input.f32.alpha.u8').write_bytes(alpha_data)
# Tabletop bodies added after complete district furnishing; preserve public world ABI order.
solids.sort(key=lambda row: row[-1].endswith('outdoor stepped display top'))
meta={'walkLoop':corridor,'extraWalk':extraWalk,'build':'Aki 5 · Местная линия','tris':ntri,'stride':28,'vertexBytes':len(geom),'matrix':'right-handed metres Y up','solids':solids,'actions':acts,'glassCount':glassCount,'materials':physical[:8]+extra,'averages':avg,'sourceSha':hashlib.sha256(soup.tobytes()).hexdigest(),'replacements':additives,'objectCount':len(names),'removed':len(remove)}
(OUT/'world.json').write_text(json.dumps(meta,ensure_ascii=False,separators=(',',':')))
print('Export:',ntri,'triangles,',len(names),'objects,',len(geom),'bytes,',additives,flush=True)
