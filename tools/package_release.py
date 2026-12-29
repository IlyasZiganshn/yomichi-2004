#!/usr/bin/env python3
"""Seal an explicitly selected, tested Yomichi browser build. No publishing or credentials."""
from __future__ import annotations
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit,unquote
from html.parser import HTMLParser
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import argparse, hashlib, json, sys, re, gzip, os
TOP={'index.html','main.js','math.js','render.js','style.css','world.json','light.bin.gz','scene.bin.gz','chunks.js','optical-module.js','probe.bin.gz','probe.json','sky-angular.bin.gz','leaf-back.bin.gz','photographic.mjs','planars.mjs','ground-sun.bin.gz','rough-ibl.bin.gz','dc-ggx.bin.gz','rough-ibl.mjs'}
DIRS={'maps','audio'}
EXT={'.webp','.png','.jpg','.jpeg','.ogg','.opus','.wav','.mp3','.js','.mjs','.css','.json','.txt','.md','.woff','.woff2','.svg'}
FG='manifest.sha256.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def jsonb(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode()
def collect(build,credit):
 world=json.loads((build/'world.json').read_bytes());out={};errors=[]
 if not isinstance(world.get('materials'),list) or not 1<=len(world['materials'])<=256:raise ValueError('Unexpected material manifest')
 for name in TOP:
  path=build/name
  if not path.is_file():raise FileNotFoundError(name)
  if path.is_symlink():raise ValueError('Symlink '+name)
  out[name]=path.read_bytes()
 for d in DIRS:
  dr=build/d
  if not dr.exists():raise ValueError('Missing required directory '+d)
  if dr.is_symlink():raise ValueError('Symlink '+d)
  for f in sorted(dr.rglob('*')):
   if f.is_symlink():raise ValueError('Symlink '+str(f))
   if not f.is_file():continue
   key=f.relative_to(build).as_posix()
   if f.suffix.lower() not in EXT or any(x.startswith('.') for x in f.relative_to(build).parts):raise ValueError('Unexpected file '+key)
   out[key]=f.read_bytes()
 if len(set(i.casefold() for i in out))!=len(out):raise ValueError('Case collision on Windows')
 for i in range(len(world['materials'])):
  for ch in ['c','n']:
   file=f'maps/{i}-{ch}.webp'
   if file not in out or out[file][:4]!=b'RIFF' or out[file][8:12]!=b'WEBP':raise ValueError('Missing/invalid '+file)
 geom=gzip.decompress(out['scene.bin.gz']);light=gzip.decompress(out['light.bin.gz'])
 if len(geom)!=world['vertexBytes'] or len(geom)!=world['tris']*3*world['stride']:raise ValueError('Triangle buffer and manifest disagree')
 if len(light)!=world['tris']*16:raise ValueError('Per-triangle lighting and geometry do not agree')
 def url(k,u):
  p=urlsplit(u);t=unquote(p.path)
  if not u or u.startswith(('data:','blob:','#')):return
  if p.scheme or p.netloc or t.startswith(('/','\\')) or '\\' in t:errors.append((k,'non-local',u));return
  r=(build/k).parent/t
  try:resolved=r.resolve().relative_to(build.resolve()).as_posix()
  except ValueError:errors.append((k,'outside',u));return
  if resolved not in out:errors.append((k,'missing',u))
 class HTML(HTMLParser):
  def handle_starttag(self,tag,attrs):
   a=dict(attrs)
   if 'src' in a:url('index.html',a['src'])
   if tag=='link' and 'href' in a:url('index.html',a['href'])
 HTML().feed(out['index.html'].decode('utf8'))
 for k,b in out.items():
  if not k.endswith(('.js','.mjs','.css','.html','.json')):continue
  s=b.decode()
  if re.search(r'(?:/(?:tmp|workspace|home|Users)/[^\s\"]{2,}|gh[pousr]_[A-Za-z0-9]{24,}|AKIA[0-9A-Z]{16}|BEGIN (?:RSA |OPENSSH )?PRIVATE KEY)',s):errors.append((k,'private path or credential',''))
  if k.endswith(('.js','.mjs')):
   # ES module specifiers, no evaluating application code.
   for a in re.finditer(r'''(?:\bfrom\s*|\bimport\s*(?:\(\s*)?)["']([^"']+)["']''',s):url(k,a.group(1))
  if k.endswith('.css'):
   for a in re.finditer(r'''url\(\s*['"]?([^'")]+)''',s):url(k,a.group(1))
 if errors:raise ValueError(errors)
 if not credit.is_file() or credit.stat().st_size<50:raise ValueError('Missing tested asset provenance')
 out.update({'.nojekyll':b'','CREDITS.txt':credit.read_bytes()})
 manifest={'schema':1,'build':world['build'],'entry':'index.html','files':{k:{'bytes':len(b),'sha256':sha(b)}for k,b in sorted(out.items())}};out[FG]=jsonb(manifest)
 return out
def zipexact(path,files):
 with ZipFile(path,'w',compression=ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
  for n,v in sorted(files.items()):
   info=ZipInfo(n,date_time=(2026,1,1,0,0,0));info.create_system=3;info.external_attr=0o100644<<16;info.compress_type=ZIP_DEFLATED
   z.writestr(info,v,compress_type=ZIP_DEFLATED,compresslevel=6)
def main():
 p=argparse.ArgumentParser();p.add_argument('build',type=Path);p.add_argument('outdir',type=Path);p.add_argument('--credits',required=True,type=Path);a=p.parse_args();root=a.outdir.resolve()
 for n in ('pages','Yomichi-2004-portable.zip','Yomichi-2004-pages.zip','SHA256SUMS.txt'):
  if (root/n).exists():raise SystemExit(f'Release output {n} exists; choose a new output directory.')
 files=collect(a.build.resolve(),a.credits);root.mkdir(parents=True,exist_ok=True);(root/'pages').mkdir()
 for k,b in files.items():
  path=root/'pages'/k;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
 zipexact(root/'Yomichi-2004-pages.zip',files)
 kit={'game/'+k:b for k,b in files.items()}
 pack=Path(__file__).resolve().parent
 helpers=next((d for d in [pack/'portable',pack.parent/'portable'] if (d/'start_yomichi.py').is_file()),None)
 if helpers is None:raise FileNotFoundError('Missing the portable launcher templates.')
 for n in ['start_yomichi.py','START.cmd','README-RU.txt']:kit[n]=(helpers/n).read_bytes()
 zipexact(root/'Yomichi-2004-portable.zip',kit)
 (root/'SHA256SUMS.txt').write_text(''.join(sha((root/k).read_bytes())+'  '+k+'\n' for k in ['Yomichi-2004-pages.zip','Yomichi-2004-portable.zip']),encoding='utf8');print(f'{len(files)} web files; {sum(map(len,files.values()))} bytes. Not published.')
if __name__=='__main__':main()
