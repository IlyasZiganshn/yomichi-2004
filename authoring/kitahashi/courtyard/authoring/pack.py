"""Produce standard glTF2 (embedded JPEG/PNG) without changing source UVs or dropping leaf opacity. Build reproducibly with Pillow."""
import json,struct,io,sys,hashlib
from pathlib import Path
from PIL import Image,ImageFile
ImageFile.MAXBLOCK=1<<24
import numpy as np
P=Path(__file__).resolve().parent; W=P/'working';O=P/'out'/'assets'/'courtyard';O.mkdir(parents=True,exist_ok=True)
def glbin(path):
 f=path.open('rb');magic,ver,l=struct.unpack('<4sII',f.read(12));assert magic==b'glTF' and ver==2;n,t=struct.unpack('<II',f.read(8));j=json.loads(f.read(n));n,t=struct.unpack('<II',f.read(8));b=f.read(n);return j,b
def writeglb(j,b,p):
 s=json.dumps(j,separators=(',',':')).encode();s+=b' '*(-len(s)%4);b+=b'\0'*(-len(b)%4);p.write_bytes(struct.pack('<4sIIII',b'glTF',2,28+len(s)+len(b),len(s),0x4e4f534a)+s+struct.pack('<II',len(b),0x004e4942)+b)
def resize_bytes(im,custom,max_dim,normal=False):
 i=im.convert('RGBA');i.thumbnail((max_dim,max_dim),Image.Resampling.LANCZOS)
 if custom:
  # Original cultivar texture is lacquer-red; transform leaf reflectance only, retaining source veins and tonal variation. No global scene color filter.
  a=np.asarray(i,dtype=np.float32);r,g,b=a[:,:,0],a[:,:,1],a[:,:,2]
  lum=(.58*r+.35*g+.07*b)/255.;lv=np.sqrt(np.maximum(lum,0))
  rr=(19+57*lum+7*lv);gg=(28+98*lum+14*lv);bb=(15+39*lum+4*lv)
  a[:,:,0]=rr;a[:,:,1]=gg;a[:,:,2]=bb;i=Image.fromarray(np.uint8(np.clip(a,0,255)),'RGBA')
 has_alpha=i.getchannel('A').getextrema()[0] <255
 dest=io.BytesIO()
 if has_alpha:
  # Quantize to a palette with per-index alpha, retaining thin twig silhouette under a 0.5 cutoff.
  quant=i.quantize(colors=256,method=Image.Quantize.FASTOCTREE,dither=Image.Dither.FLOYDSTEINBERG);quant.save(dest,'PNG',optimize=True);typ='image/png'
 else:i.convert('RGB').save(dest,'JPEG',optimize=True,quality=(88 if normal else 86),subsampling=0 if normal else 2);typ='image/jpeg'
 return dest.getvalue(),typ
def pack(id):
 j,b=glbin(W/(id+'.glb'));ims={im['bufferView']:(k,im) for k,im in enumerate(j.get('images',[]))}; colorids={};normids=set()
 for m in j['materials']:
  pm=m['pbrMetallicRoughness'];bc=pm.get('baseColorTexture');m['doubleSided']=bool(m.get('doubleSided',False) or any(s in m['name'].lower() for s in ['leaf','foliage','frond','leaves']))
  if bc:colorids[j['textures'][bc['index']]['source']]=m
  if m.get('normalTexture'):normids.add(j['textures'][m['normalTexture']['index']]['source'])
  if any(k in m['name'].lower() for k in ('leaf','leaves','foliage','frond','bark','stalk','trunk')):pm['metallicFactor']=0 # biochemical dielectrics, even when source ORM.B is 0 and omitted scalar default 1
  if id=='momiji':pm['metallicFactor']=0;pm['roughnessFactor']=.83
  if id=='bonsai':pm['metallicFactor']=0;pm['roughnessFactor']=.8
  if m.get('alphaMode')=='MASK':m['alphaCutoff']=0.45 # Low-key foliage at distance; coverage-preserving original textures.
  m.pop('extensions',None) # prior authored dielectric values fall inside core metallic/roughness range
 # Only remove unused source extensions. Leave texture transforms when actually authored (currently no use).
 if j.get('extensionsUsed')==['KHR_materials_specular']:j.pop('extensionsUsed')
 out=bytearray()
 for k,v in enumerate(j['bufferViews']):
  data=b[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
  if k in ims:
   t,im=ims[k];named=colorids.get(t,{}).get('name','').lower()
   if t in colorids:
    px=1024 if not id.endswith('far') and ('leaf' in named or 'foliage' in named or 'frond' in named or 'leaves' in named) else 512
    if id in ['bracken','ladyfern','grass','shrub','potted-grass','hosta','potted-broadleaf']:px=512
   else:px=512 if not id.endswith('far') else 192
   data,im['mimeType']=resize_bytes(Image.open(io.BytesIO(data)),id=='momiji' and named=='leaves',px,t in normids)
  out.extend(b'\0'*(-len(out)%4));v['byteOffset']=len(out);v['byteLength']=len(data);out.extend(data)
 j['buffers']=[{'byteLength':len(out)}];j['asset']['generator']='Blender 4.3.2 + Yomichi licensed asset preparation';writeglb(j,bytes(out),O/(id+'.glb'))
 print(id,(O/(id+'.glb')).stat().st_size)
if __name__=='__main__':
 for p in sorted(W.glob('*.glb')):
  if len(sys.argv)==1 or p.stem in sys.argv[1:]:pack(p.stem)
