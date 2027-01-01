import json,gzip,struct,hashlib,io,collections
from pathlib import Path
import numpy as np
from PIL import Image
root=Path('r13/imports');out=root/'facade-surfaces';out.mkdir(exist_ok=True)
scan=Path('facade-scans')
def linear(a):return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def saveim(img,p,role):
 # WebP preserves the photographer's details; normal/packed channels lossless.
 img.save(p,'WEBP',quality=90,method=5,lossless=role!='base')
types={
 'plaster':('painted_plaster_wall',None,[2.0,2.0],.68),
 'white':('white_plaster_02',None,[1.,1.],.62),
 'agedWood':('old_planks_02',None,[2.,2.],.82),
 'cedar':('japanese_cedar_planks',None,[1.1,1.1],.72),
 'yakisugi':('japanese_wooden_wall',None,[1.8,1.8],.78),
 'roof':('grey_roof_tiles',None,[3.,3.],.85),
 'paintedMetal':('corrugated_iron_02',None,[2.7,2.7],.65),
 'flatMetal':('metal_plate_02',None,[2.,2.],.36),
}
meta={'schema':1,'license':'CC0-1.0','sources':{},'materials':{},'rules':[]}
for typ,(asset,crop,scale,strength) in types.items():
 imgs={}
 for role,src in [('base','diff'),('normal','nor_gl'),('orm','arm')]:
  p=scan/f'{asset}_{src}_2k.jpg'; im=Image.open(p).convert('RGB')
  if crop:im=im.crop(crop)
  elif max(im.size)>(1024 if role=='base' else 512):
   edge=1024 if role=='base' else 512;im=im.resize((edge,edge),Image.Resampling.LANCZOS)
  if role=='base' and typ=='cedar':
   a=linear(np.asarray(im,dtype=np.float32)/255);lum=np.dot(a,[.2126,.7152,.0722])[...,None];a=.48*a+.52*lum*np.array([1.2,1.,.72]);rgb=np.where(a<=.0031308,12.92*a,1.055*np.maximum(a,0)**(1/2.4)-.055);im=Image.fromarray(np.rint(np.clip(rgb,0,1)*255).astype(np.uint8),'RGB')
  if role=='normal':
   # Preserve unit length after resampling the original GL normal field.
   a=np.array(im,dtype=np.float32)/127.5-1;a/=np.maximum(.001,np.linalg.norm(a,axis=2,keepdims=True));im=Image.fromarray(np.rint(np.clip(a*.5+.5,0,1)*255).astype(np.uint8),'RGB')
  dst=out/f'{typ}-{role}.webp';saveim(im,dst,role);imgs[role]={'file':dst.name,'sha256':sha(dst),'bytes':dst.stat().st_size,'size':list(im.size)}
  if role=='base':mean=linear(np.asarray(im,dtype=np.float32)/255).mean(axis=(0,1)).tolist()
 meta['materials'][typ]={'maps':imgs,'scaleMetres':scale,'normalScale':strength,'meanLinear':mean}
 meta['sources'][typ]={'asset':asset,'url':'https://polyhaven.com/a/'+asset,'sourceMaps':{r:sha(scan/f'{asset}_{r}_2k.jpg') for r in ['diff','nor_gl','arm']},'crop':crop,'sourceResolution':[2048,2048]}
 print(typ,round(sum(x['bytes'] for x in imgs.values())/2**20,2),mean,flush=True)
p=json.load(open(root/'placements.json'))
files={Path(m['url']).name:m['id'] for m in p['models']}
audit=json.load(open('materials-audit.json'));by={(r['file'],r['index']):r for r in audit}
def glb(f):
 b=gzip.decompress(f.read_bytes());n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),b[28+n:]
def oldmean(d,b,m):
 q=m.get('pbrMetallicRoughness',{}).get('baseColorTexture')
 if not q:return np.ones(3)
 t=d['textures'][q['index']];im=d['images'][t.get('extensions',{}).get('EXT_texture_webp',{}).get('source',t.get('source'))]
 if 'bufferView'in im:v=d['bufferViews'][im['bufferView']];data=b[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
 elif im.get('extras',{}).get('yomichiFallback'):
  a=im['extras']['yomichiFallback'];data=(root/'texture-fallback'/a['groupURL']).read_bytes()[a['offset']:a['offset']+a['packedBytes']]
 else:return np.ones(3)
 im=Image.open(io.BytesIO(data)).convert('RGB');return linear(np.array(im,dtype=np.float32)/255).mean(axis=(0,1))
def rule_for(model,name,i,r):
 # Explicit material classes, never replace logos, paper signs, windows or alpha maps.
 if model=='arch-timber':
  if name in ['Wood_4','Wood_3','Wood_2','Wood_5','Wood_6','Wood_Light','Dark_Wood','Dark_Wood_2']:return ('agedWood' if 'Dark' in name or name in ('Wood_4','Wood_5','Wood_6') else 'cedar','wood')
  if name.startswith('Grey_ground'):return ('plaster','flat')
 if model=='arch-takeout':
  if i in [0,1,4,5,6,8,9,23]:return ('agedWood','wood')
  if i in [3,10,11,19,20]:return ('white' if i==3 else 'plaster','flat')
 if model=='arch-apartments':
  if i in [0,6,13,14,8]:return ('plaster','flat')
  if i in [3,7,15]:return ('plaster','flat')
  if i in [2,4,5,11,12]:return ('flatMetal','detail')
 if model.startswith('arch-kyoto-'):
  if name.startswith('Measured plaster'):return ('plaster','matched')
  if name.startswith('Measured board'):return ('agedWood','matched')
  if name.startswith('Measured cedar') or name.startswith('Measured aged'):return ('agedWood','matched')
  if name.startswith('Measured tile') and model!='arch-kyoto-gate':return ('roof','matched')
 if model.startswith('horizon-'):
  if name.startswith('Measured party'):return ('plaster','matched')
  if name.startswith('Measured roof'):return ('roof','matched')
 if model.startswith('aki-'):
  if name.startswith('Scanned plaster'):return ('plaster','matched')
  if name.startswith('Scanned stucco'):return ('white','matched')
  if name.startswith('Scanned timber'):return ('cedar','matched')
  
  if name.endswith('cladding-tin_tin') or name.endswith('roof-tin_roof_tin') or name.endswith('pent-eave-tin_tinroof') or name.endswith('shutter-open_shutter'):return ('paintedMetal','matched')
  if name.endswith('_exterior_upper') and 'normalTexture' not in r['maps']:return ('white','matched')
  if name.endswith('_exterior_cedar'):return ('cedar','matched')
  if name.endswith('_exterior_concrete'):return ('plaster','matched')
  if name.endswith('_facade-clapboard-ground_clap'):return ('agedWood','matched')
  if name.endswith('_exterior_clad'):return ('yakisugi','matched')
  if name.endswith('structure-upper_tin') or name.endswith('roof-gable_tin'):return ('paintedMetal','matched')
  if name.endswith('_building_white'):return ('white','matched')
  if name.endswith('_building_roof'):return ('roof','matched')
 
 if model=='arch-inn':
  if name in ['WoodPlanks_01_tex','WoodenWall_01_tex']:return ('agedWood','detail')
  if name=='Walls_01_tex':return ('plaster','detail')
  if name=='Rooftop_01_tex':return ('roof','detail')
 return None
for f in sorted((root/'architecture').glob('*.gz')):
 d,b=glb(f);model=files[f.name]
 for i,m in enumerate(d.get('materials',[])):
  r=by.get((f.name,i));name=m.get('name','')
  if not r or r['area']<.1 or r['mode']!='OPAQUE':continue
  q=rule_for(model,name,i,r)
  if not q:continue
  typ,style=q;s=meta['materials'][typ];factor=np.array(r['base'][:3],dtype=float)
  origin=factor*oldmean(d,b,m)
  newmean=np.array(s['meanLinear'])
  if style=='matched':
   # Retain the old mean reflectance within a limited exposure factor; use
   # a modest floor for formerly almost-black painted wood.
   target=origin
   if typ in ('cedar','agedWood','yakisugi'):target=np.maximum(origin,newmean*.48)
   tint=np.clip(target/np.maximum(.01,newmean),.35,1.8)
  elif style=='wood':
   # New scanned wood replaces near-black painted solid surfaces; calibrated
   # source colour and grain rather than artificial dark brown uniform colour.
   tint=np.array([.64,.65,.67]) if 'Dark' in name or i in (5,6,8) else np.array([.76,.75,.72])
   if name=='Wood_Light':tint=np.array([1.05,1.03,.96])
  elif style=='flat':
   target=np.maximum(origin,[.04,.04,.04]);tint=np.clip(target/np.maximum(.01,newmean),.25,1.65)
  else:tint=np.ones(3)
  # existing textured UV_0 is retained for detail-only maps and remaining AO.
  # Same physical material names in paired overlap groups receive same treatment.
  pp=m.get('pbrMetallicRoughness',{})
  other=[m.get('occlusionTexture'),m.get('emissiveTexture')]
  if any(t and (t.get('extensions',{}).get('KHR_texture_transform',{}).get('texCoord',t.get('texCoord',0))==1) for t in other):continue
  meta['rules'].append({'model':model,'material':name,'scan':typ,'style':style,'tint':np.round(tint,5).tolist(),'oldMean':np.round(origin,5).tolist(),'expectedMean':np.round(tint*newmean,5).tolist() if style!='detail' else np.round(origin,5).tolist(),'sourceArea':r['area']})
meta['rules'].sort(key=lambda r:(r['model'],r['material']))
(out/'materials.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n')
print('rules',len(meta['rules']),'models',len(set(r['model'] for r in meta['rules'])),'area',sum(r['sourceArea'] for r in meta['rules']))
