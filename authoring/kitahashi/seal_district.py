#!/usr/bin/env python3
"""Seal an explicitly selected local tested district and an exactly matching portable copy.
Does not deploy, does not silently package source, QA, or absolute paths.
"""
from pathlib import Path,PurePosixPath
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
import argparse,gzip,hashlib,json,re,shutil,struct,sys
P=Path(__file__).resolve().parent

def sha(b):return hashlib.sha256(b).hexdigest()
def canon(d):return (json.dumps(d,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
def zip_exact(path,files):
 with ZipFile(path,'w',compression=ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
  for n,b in sorted(files.items()):
   i=ZipInfo(n,(2026,1,1,0,0,0));i.compress_type=ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,b,compress_type=ZIP_DEFLATED,compresslevel=6)

def collect(root):
 allowed_dirs={'audio','maps','rolling','imports','materials','actors','textures','optics'}
 root_ext={'.html','.css','.js','.mjs','.json','.txt','.gz','.png','.webp','.jpg','.ktx2','.bin','.wasm'}
 files={}
 for f in root.rglob('*'):
  n=f.relative_to(root);parts=n.parts
  if parts[0] in {'.git','downloads'} or n.as_posix()=='manifest.sha256.json':continue
  if f.is_dir():continue
  if f.is_symlink():raise ValueError(f'Unexpected symlink {n}')
  if len(parts)>1 and parts[0] not in allowed_dirs:raise ValueError(f'Unexpected directory {n}')
  if f.suffix.lower() not in root_ext|{'.glb','.gltf','.mp3','.ogg','.opus','.wav','.jpeg','.svg','.md','.dds','.etc2','.basis','.dat'} and n.as_posix()!='.nojekyll':raise ValueError(f'Unexpected runtime file type {n}')
  if any(x.startswith('.') and x!='.nojekyll' for x in parts) or '\\' in str(n):raise ValueError(f'Unsafe path {n}')
  files[n.as_posix()]=f.read_bytes()
 files['.nojekyll']=b''
 if len(files)!=len(set(map(str.casefold,files))):raise ValueError('Case-insensitive duplicate paths')
 if not {'index.html','main.js','world.json','render.js','CREDITS.txt','imports/placements.json','imports/irradiance.json'}.issubset(files):raise ValueError('Incomplete runtime')
 def check_ref(parent,u):
  if not u or u.startswith(('data:','#','mailto:')):return
  url=urlsplit(u)
  if url.netloc or url.scheme:return # link only; no asset providers used by runtime
  loc=(root/parent).parent/unquote(url.path)
  try:rel=loc.resolve().relative_to(root).as_posix()
  except ValueError:raise ValueError(f'Path outside release: {parent} {u}')
  if rel not in files and rel.rstrip('/')+'/index.html' not in files:raise ValueError(f'Release dependency missing: {parent}: {u}')
 class H(HTMLParser):
  def handle_starttag(self,tag,attrs):
   for k,u in attrs:
    if k in ('src','href'):check_ref('index.html',u)
 H().feed(files['index.html'].decode())
 for n,b in files.items():
  if n.endswith(('.js','.mjs','.json','.css','.html','.txt')):
   s=b.decode();
   if re.search(r'/(?:tmp|workspace|home/agent|Users)/[^\s\"]+|gh[pousr]_[A-Za-z0-9]{24,}|AKIA[0-9A-Z]{16}|BEGIN (?:RSA |OPENSSH )?PRIVATE KEY',s):raise ValueError(f'Private or credential-like value in {n}')
   if n.endswith(('.js','.mjs')):
    for u in re.findall(r'''(?:\bfrom|\bimport)\s*(?:\(\s*)?["'](\.[^"']+)["']''',s):check_ref(n,u)
  if n.endswith('.gz'):gzip.decompress(b) # CRC integrity, no magic-only admission
  if n.endswith(('.glb','.glb.gz')):
   raw=gzip.decompress(b) if n.endswith('.gz') else b;magic,v,size,l,t=struct.unpack_from('<4sIIII',raw);assert (magic,v,size,t)==(b'glTF',2,len(raw),0x4e4f534a),n
   doc=json.loads(raw[20:20+l]);
   for v in doc.get('images',[])+doc.get('buffers',[]):
    if v.get('uri'):check_ref(n,v['uri'])
 d=json.loads(files['imports/placements.json']);model_ids=set()
 for i in d['models']:
  if i['id'] in model_ids:raise ValueError('Duplicate model '+i['id'])
  model_ids.add(i['id']);check_ref('imports/placements.json',i['url'])
 for instance in d['instances']:
  if instance['model'] not in model_ids:raise ValueError('Dangling instance '+str(instance))
 for n in files['CREDITS.txt'].decode().splitlines():
  if n.strip().startswith('imports/credits/'):check_ref('CREDITS.txt',n.strip())
 w=json.loads(files['world.json']);
 files['manifest.sha256.json']=canon({'schema':1,'build':w['build'],'entry':'index.html','files':{n:{'bytes':len(b),'sha256':sha(b)} for n,b in sorted(files.items())}})
 return files

def main():
 a=argparse.ArgumentParser();a.add_argument('dist',type=Path);a.add_argument('sealed',type=Path);x=a.parse_args();f=collect(x.dist.resolve());o=x.sealed.resolve();
 if o.exists():raise ValueError('Choose a fresh seal folder; never silently replace a tested release')
 o.mkdir(parents=True);pages=o/'pages';pages.mkdir()
 for n,b in f.items():p=pages/n;p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(b)
 kit={'game/'+n:b for n,b in f.items()};helper=P.parents[1]/'portable'
 for n in ['start_yomichi.py','START.cmd','README-RU.txt']:kit[n]=(helper/n).read_bytes()
 d=pages/'downloads';d.mkdir();z=d/'Yomichi-2004-portable.zip';zip_exact(z,kit);dg=sha(z.read_bytes());(d/'SHA256SUMS.txt').write_text(dg+'  '+z.name+'\n',encoding='utf-8')
 print(json.dumps({'manifest':sha(f['manifest.sha256.json']),'website_files':len(f),'website_bytes':sum(map(len,f.values())),'portable_bytes':z.stat().st_size,'portable_sha256':dg},indent=2))
if __name__=='__main__':main()
