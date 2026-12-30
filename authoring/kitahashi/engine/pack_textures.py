"""Cook imported models for WebGL: shared ETC2 / EAC GPU textures, correct mips,
local WebGL2 fallback, no external runtime or third-party codec in the browser.

Usage: python pack_textures.py DIST --assets-dir ORIGINAL_GLBS [--cache DIR]
Install build-only etcpak==0.9.15, numpy, Pillow. Authors' exact adapted GLBs
remain in source/authoring/kitahashi/assets. Geometry/index/attributes and
materials are unchanged in web packaging. Run AFTER transport bake + assembly,
BEFORE lossless pack_gzip.py and hashes. Only mutate known builds, never source.
"""
from pathlib import Path
import os,io,gzip,math,hashlib,json,struct,sys,argparse,time
import numpy as np
from PIL import Image
import etcpak as codec
def h(b):return hashlib.sha256(b).hexdigest()
def jp(b):return json.dumps(b,separators=(',',':'),ensure_ascii=False).encode()
def align(b):return b+b'\0'*((-len(b))%4)
def glb(d,b):j=jp(d);j+=b' '*((-len(j))%4);b=align(b);n=28+len(j)+len(b);return struct.pack('<III',0x46546c67,2,n)+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(b),0x004e4942)+b
S={'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}
def srgb(x):return np.where(x<=.0031308,x*12.92,np.power(np.maximum(0.,x),1/2.4)*1.055-.055)
def linear(x):return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def mip(im,role,size):
 a=np.asarray(im,dtype=np.float32)/255
 if role=='s':
  a[:,:,:3]=linear(a[:,:,:3])*a[:,:,3:]
 elif role=='n':a[:,:,:3]=a[:,:,:3]*2-1
 vs=np.stack([np.asarray(Image.fromarray(a[:,:,i]).resize(size,Image.Resampling.BOX))for i in range(4)],-1)
 if role=='s':vs[:,:,:3]=srgb(vs[:,:,:3]/np.maximum(1/65535.,vs[:,:,3:]))
 elif role=='n':
  n=vs[:,:,:3];n/=np.maximum(.0001,np.linalg.norm(n,axis=-1,keepdims=True));vs[:,:,:3]=n*.5+.5
 return Image.fromarray(np.rint(np.clip(vs,0,1)*255).astype('uint8'))
def gpu_levels(img,role):
 # 4x4 GPU blocks; edge texels replicated only for padding at tiny levels.
 src=img.convert('RGBA'); alpha=(src.getextrema()[3]!=(255,255));mode=('rgba' if alpha else 'rgb')if role=='s'else 'rg' if role in ['n','m']else 'r'
 fn={'rgb':codec.compress_etc2_rgb,'rgba':codec.compress_etc2_rgba,'rg':codec.compress_eac_rg,'r':codec.compress_eac_rg}[mode]
 # A spatially constant PBR image is represented exactly without thousands of identical blocks.
 channels={'s':(0,1,2,3),'n':(0,1),'m':(1,2),'a':(0,)}[role]
 if all(src.getextrema()[k][0]==src.getextrema()[k][1]for k in channels):src=src.resize((1,1))
 levels=[];blob=bytearray();im=src
 while True:
  w,hh=im.size;a=np.array(im)
  if role=='m':a[:,:,:2]=a[:,:,[1,2]]
  a=np.pad(a,((0,(-hh)%4),(0,(-w)%4),(0,0)),mode='edge')
  block=fn(a.tobytes(),a.shape[1],a.shape[0]);
  if mode=='r':block=np.frombuffer(block,dtype='u1').reshape(-1,16)[:,:8].copy().tobytes()
  assert len(block)==math.ceil(w/4)*math.ceil(hh/4)*(8 if mode in ('r','rgb')else 16),'encoder block size mismatch'
  levels.append([w,hh,len(block)]);blob+=block
  if w==1 and hh==1:break
  im=mip(im,role,(max(1,w//2),max(1,hh//2)))
 return mode,levels,bytes(blob)
def fallback(im,mime,roles):
 src=im.convert('RGBA');dims=list(im.size);limit=512 if 's'in roles else 256
 fac=min(1.,limit/max(dims));wh=tuple(max(1,round(v*fac))for v in dims)
 if wh==im.size:return None
 src=mip(src,'s' if 's' in roles else 'n' if 'n' in roles else 'm',wh);o=io.BytesIO()
 if mime=='image/jpeg':src.convert('RGB').save(o,format='JPEG',quality=89,subsampling=0)
 elif mime=='image/png':src.save(o,format='PNG',compress_level=6)
 else:src.save(o,format='WEBP',lossless=True)
 return o.getvalue()
def run(d,assets,cache,mode):
 started=time.monotonic();p=d/'imports/placements.json';doc=json.loads(p.read_text());out=d/'imports';folder=out/'texture-pages';folder.mkdir(exist_ok=True);cache.mkdir(exist_ok=True,parents=True)
 records={};blocks={};cached={};structural=[];vraw=0;vfinal=0;raw_models=0;fallback_models=0
 for row in doc['models']:
  url=row['url']; assert url.endswith('.glb') and not url.startswith('/')and '..' not in Path(url).parts,'run before GLB gzip packing'
  dst=out/url;source=assets/url;assert dst.resolve()!=source.resolve(),'preserve source GLB'
  b=source.read_bytes();l=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+l]);binary=b[28+l:];assert len(g['buffers'])==1 and 'uri'not in g['buffers'][0];roles={}
  for m in g.get('materials',[]):
   pm=m.get('pbrMetallicRoughness',{})
   for role,t in [('s',pm.get('baseColorTexture')),('s',m.get('emissiveTexture')),('n',m.get('normalTexture')),('m',pm.get('metallicRoughnessTexture')),('a',m.get('occlusionTexture'))]:
    if t:
     tx=g['textures'][t['index']];i=tx.get('extensions',{}).get('EXT_texture_webp',{}).get('source',tx.get('source'));sam=dict(S);sam.update({k:v for k,v in (g.get('samplers',[])[tx['sampler']]if 'sampler'in tx else{}).items() if k in S});roles.setdefault(i,{})[role+str(t['index'])]=(role,sam,t['index'])
  replaced={};mapping=[]
  for i,image in enumerate(g.get('images',[])):
   idx=image['bufferView'];v=g['bufferViews'][idx];by=binary[v.get('byteOffset',0):][:v['byteLength']];sha=h(by);im=Image.open(io.BytesIO(by));kindset={r for r,_,_ in roles.get(i,{}).values()};anchor={}
   for role,sam,txi in roles.get(i,{}).values():
    rev=3 if role=='a' else 2;key=h(jp([sha,role,sam,rev]));bid=h(jp([sha,role,rev]));anchor.setdefault(str(txi),{})[role]=key
    if not mode:continue
    if key not in records:
     f=cache/(bid+'.bin');j=cache/(bid+'.json')
     if bid not in cached:
      if j.is_file() and f.is_file():fmt,levels=json.loads(j.read_text());bb=f.read_bytes()
      else:fmt,levels,bb=gpu_levels(im,role);f.write_bytes(bb);j.write_bytes(jp([fmt,levels]))
      cached[bid]=(fmt,levels,f,len(bb))
     fmt,levels,f,sz=cached[bid]
     records[key]={'mode':fmt,'role':role,'levels':levels,'sampler':sam,'block':bid};blocks[bid]=f
   image.setdefault('extras',{})['yomichiRaster']={'id':sha,'refs':anchor};q=fallback(im,image['mimeType'],kindset);replaced[idx]=q if q else by
  binary2=bytearray()
  for idx,v in enumerate(g['bufferViews']):
   off=v.get('byteOffset',0);by=binary[off:off+v['byteLength']];new=replaced.get(idx,by);v['byteOffset']=len(binary2);v['byteLength']=len(new);binary2.extend(align(new))
   if idx not in replaced:assert binary2[v['byteOffset']:v['byteOffset']+len(by)]==by
  g['buffers'][0]['byteLength']=len(binary2);dst.parent.mkdir(exist_ok=True,parents=True);final=glb(g,binary2);dst.write_bytes(final)
  row['adaptedSourceSha256']=h(b);structural.append([row['id'],len(g['meshes']),sum(len(m['primitives'])for m in g['meshes']),len(replaced)]);raw_models+=len(b);fallback_models+=len(final)
 if mode:
  pages=[];page=bytearray();loc={}
  def flush():
   nonlocal page
   if not page:return
   name=f'page-{len(pages):02d}.bin.gz';q=gzip.compress(page,compresslevel=6,mtime=0);(folder/name).write_bytes(q);pages.append({'url':name,'decodedBytes':len(page),'transferBytes':len(q),'sha256':h(q)});page=bytearray()
  for bid,f in sorted(blocks.items()):
   bb=f.read_bytes()
   if len(page)+len(bb)>4*1024**2:flush()
   loc[bid]=[len(pages),len(page)];page.extend(bb)
  flush()
  for q in folder.glob('page-*.bin.gz'):
   if q.name not in {x['url']for x in pages}:q.unlink()
  for r in records.values():
   b=r.pop('block');r['page'],r['offset']=loc[b]
   vraw+=r['levels'][0][0]*r['levels'][0][1]*4*4/3;vfinal+=sum(l[2]for l in r['levels'])
  meta={'version':1,'specification':'https://registry.khronos.org/webgl/extensions/WEBGL_compressed_texture_etc/','records':records,'pages':pages,'nativeBytes':vfinal,'cookedFallbackModelsBytes':fallback_models};(folder/'index.json').write_bytes(jp(meta));doc['textureStorage']='texture-pages/index.json'
 p.write_bytes(jp(doc))
 print('asset model geometry preserved:',len(structural),'GLBs;',raw_models,'->',fallback_models,'fallback model bytes; GPU',len(records),'shared textures;',round(vraw/2**20,1),'MiB equivalent ->',round(vfinal/2**20,1),'MiB ETC2+EAC;',len(pages)if mode else 0,'pages;',sum(x['transferBytes']for x in pages)if mode else 0,'page bytes; time',round(time.monotonic()-started,2))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('dist',type=Path);a.add_argument('--assets-dir',required=True,type=Path);a.add_argument('--cache',type=Path,default=Path('.texture-cook-cache'));a.add_argument('--fallback-only',action='store_true');v=a.parse_args();run(v.dist.resolve(),v.assets_dir.resolve(),v.cache.resolve(),not v.fallback_only)
