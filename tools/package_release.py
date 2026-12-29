#!/usr/bin/env python3
"""Seal an explicitly selected, tested Yomichi browser build. No publishing or credentials."""
from __future__ import annotations
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit,unquote
from html.parser import HTMLParser
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import argparse, hashlib, json, sys, re, gzip, os, struct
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
 # Sealed optional features: take only runtime files the ordinary modules actually request.
 runtime=(out['main.js']+out['render.js']).decode()
 def require(paths):
  for n in paths:
   f=build/n
   if any(x.is_symlink() for x in [f,*f.parents] if x!=build.parent) or not f.is_file():raise ValueError('Missing/linked '+n)
   out[n]=f.read_bytes()
 if "surface-field.bin.gz" in runtime:
  require(['surface-field.bin.gz']);buf=gzip.decompress(out['surface-field.bin.gz']);magic,n,k,r,c=struct.unpack_from('<4s4I',buf)
  if magic!=b'YFS2' or n!=world['tris'] or not 0<k<=n or (r,c)!=(14,64) or len(buf)!=20+4*k+8*r*r*c*((k+c-1)//c):raise ValueError('Invalid spatial illumination field')
  ids=struct.unpack_from('<'+str(k)+'I',buf,20)
  if len(set(ids))!=k or max(ids)>=n:raise ValueError('Out-of-range or duplicate physical receivers')
 if './trade-actions.mjs' in runtime:require(['trade-actions.mjs'])
 if './arcade-glass.mjs' in runtime:
  require(['arcade-glass.mjs'])
  if world['materials'][28:32]!=['phosphor-0','phosphor-1','phosphor-2','phosphor-3']:raise ValueError('Physical CRT screen shader/material indices differ')
 if './local-optics.mjs' in runtime:
  require(['local-optics.mjs'])
  if not isinstance(world.get('localOptics'),list) or not world['localOptics']:raise ValueError('Empty local optics index')
  for d in world['localOptics']:
   folder=d['path'].rstrip('/')
   if not re.fullmatch('optics/[a-z][a-z0-9-]{0,24}',folder):raise ValueError('Invalid regional bank folder')
   names=[folder+'/'+n for n in ['bank.json','probe.bin.gz','rough-ibl.bin.gz']];require(names)
   info=json.loads(out[names[0]]);nb=len(info['points']);sharp=gzip.decompress(out[names[1]]);rough=gzip.decompress(out[names[2]]);magic,rw,rh,layers=struct.unpack_from('<4s3I',rough)
   if any(info.get('hashes',{}).get(Path(key).name)!=sha(out[key]) for key in names[1:]):raise ValueError('Local bank sample digests do not match')
   if info['geometrySha256']!=world.get('sourceSha') or not 2<=nb<=32 or len(sharp)!=info['width']*info['height']*nb*8 or magic!=b'YIG1' or layers!=5*nb or len(rough)!=16+rw*rh*layers*8:raise ValueError('Different district or invalid reflection cubature layers')
 if 'opaque-rects.json' in runtime:
  require(['occluders.mjs','opaque-rects.json']);rects=json.loads(out['opaque-rects.json']);rs=rects['rectangles']
  if rects.get('source')!=world.get('sourceSha') or len(rs)!=rects['count'] or not rs:raise ValueError('Physical occluder table does not belong to this scene')
  for row in rs:
   if len(row)!=7 or row[0] not in (0,1,2) or not all(isinstance(v,(int,float)) and abs(v)<1.e5 for v in row):raise ValueError('Invalid opaque rectangle')
   if abs(row[1+row[0]]-row[4+row[0]])>.00002 or any(row[1+j]>=row[4+j] for j in range(3) if j!=row[0]):raise ValueError('Occluder must match a bounded planar surface')
 if './pump-repair.mjs' in runtime:
  require(['pump-repair.mjs'])
 if './resident-render.mjs' in runtime or './district-life.mjs' in runtime:
  require(['district-life.mjs','gltf-skin.mjs','resident-render.mjs','actors/Sato.glb','actors/Mizuno.glb','actors/actors-contract.json','actors/ACTOR-LICENSE.json','actors/district-light.json','actors/footing.json','actors/footing.bin.gz'])
  for fn in ['Sato','Mizuno']:
   model=out['actors/'+fn+'.glb'];hdr,version,total,ln,typ=struct.unpack_from('<4sIII4s',model);meta=json.loads(model[20:20+ln])
   if hdr!=b'glTF' or version!=2 or total!=len(model) or typ!=b'JSON' or meta.get('asset',{}).get('version')!='2.0' or not meta.get('skins') or not meta.get('animations'):raise ValueError('Broken skinned character: '+fn)
   if any('uri' in sub for sub in meta.get('images',[])+meta.get('buffers',[])):raise ValueError('Character data must be embedded, not linked')
   if re.search(r'(?:/(?:tmp|workspace|home|Users)/|[A-Za-z]:[\\/])',json.dumps(meta)):raise ValueError('Nonportable or local model metadata')
  if not json.loads(out['actors/ACTOR-LICENSE.json']).get('primaryLicense'):raise ValueError('Missing character licence')
  ft=json.loads(out['actors/footing.json']);pixels=gzip.decompress(out['actors/footing.bin.gz'])
  if ft['scene']!=world.get('sourceSha') or len(pixels)!=2*ft['w']*ft['h']:raise ValueError('Character footing built for wrong playfield')
  if 'actors/contact-materials.bin.gz' in runtime+out['district-life.mjs'].decode():
   require(['actors/contact-materials.bin.gz']);contact=gzip.decompress(out['actors/contact-materials.bin.gz'])
   if len(contact)!=ft['w']*ft['h']:raise ValueError('Character R8 heel surface/material map has wrong size')
 if './crossing.js' in runtime or './crossing-render.js' in runtime:
  require(['crossing.js','crossing-render.js','rail-pose.mjs','rail-light.mjs','rolling/yomichi-local-car.json','rolling/yomichi-local-car.bin.gz','rolling/rail-field.bin.gz','rolling/rail-sun-volume.bin.gz'])
  car=json.loads(out['rolling/yomichi-local-car.json']);mesh=gzip.decompress(out['rolling/yomichi-local-car.bin.gz'])
  if car['stride']!=24 or car['vertexCount']!=car['triangles']*3 or len(mesh)!=car['vertexCount']*car['stride'] or not car.get('licence'):raise ValueError('Invalid/broken car geometry or provenance')
  f=gzip.decompress(out['rolling/rail-field.bin.gz']);v=gzip.decompress(out['rolling/rail-sun-volume.bin.gz'])
  tag,w,h,k=struct.unpack_from('<4s3I',f);tag2,x,y,z=struct.unpack_from('<4s3I',v)
  if (tag,w,h,k)!=(b'YRL1',64,32,40) or len(f)!=16+4*k+w*h*k*6*8 or (tag2,x,y,z)!=(b'YRV1',701,11,13) or len(v)!=16+x*y*z:raise ValueError('Invalid rail irradiance field')
 # Frozen weather module declares a closed per-state map as literal JSON. Do not
 # copy whole state directories: they can also contain unpublished bake inputs.
 if './light-state.mjs' in runtime:
  require(['light-state.mjs'])
  for name in ['wet-contact.mjs','rain-effect.mjs']:
   if './'+name in runtime:require([name])
  code=out['light-state.mjs'].decode();decoder=json.JSONDecoder()
  configs=decoder.raw_decode(code.split('const configs=',1)[1])[0]
  sets=decoder.raw_decode(code.split(',sets=',1)[1])[0]
  if 'day' not in configs or not set(sets)<=set(configs):raise ValueError('Invalid weather-state index')
  rawcache={}
  for state,files in sets.items():
   if not re.fullmatch('[a-z][a-z0-9-]{0,24}',state):raise ValueError('Unexpected state name')
   sub=configs[state].get('sharedState') or state
   if not re.fullmatch('[a-z][a-z0-9-]{0,24}',sub):raise ValueError('Untrusted weather directory')
   allowed={'light.bin.gz','leaf-back.bin.gz','emission.bin.gz','probe.bin.gz','sky-angular.bin.gz','rough-ibl.bin.gz','surface-field.bin.gz','ground-sun.bin.gz','rolling/rail-field.bin.gz','rolling/rail-sun-volume.bin.gz'}
   if not isinstance(files,list) or not files or len(files)!=len(set(files)) or not set(files)<=allowed:raise ValueError('Invalid weather optical resource: '+state)
   if 'light.bin.gz' not in files:raise ValueError('Missing physical state irradiance: '+state)
   for name in files:
    rel='states/'+sub+'/'+name
    require([rel]);buf=gzip.decompress(out[rel])
    if name=='emission.bin.gz':
     if len(buf)!=world['tris']*8:raise ValueError('Physical emitter arrays do not match geometry')
    else:
     if name not in out:raise ValueError('Missing day/base for '+name)
     if name not in rawcache:rawcache[name]=gzip.decompress(out[name])
     day=rawcache[name]
     if len(day)!=len(buf):raise ValueError('Lighting size inconsistent with district: '+rel)
     prefix={'surface-field.bin.gz':20,'ground-sun.bin.gz':12,'rough-ibl.bin.gz':16,'rolling/rail-field.bin.gz':176,'rolling/rail-sun-volume.bin.gz':16}.get(name,0)
     if name=='surface-field.bin.gz':prefix+=4*struct.unpack_from('<I',day,8)[0]
     if buf[:prefix]!=day[:prefix]:raise ValueError('Lighting atlas/deck/surface indices do not match: '+rel)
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
 if re.search(r'href=["\']spring/["\']',out['index.html'].decode()):
  require(['spring/spring-manifest.json']);sm=json.loads(out['spring/spring-manifest.json']);spring=sm['files']
  if sm.get('sharedAugustGeometrySha256')!=world['sourceSha']:raise ValueError('Seasonal side route belongs to different August district')
  winterAllowed=TOP|{'pump-repair.mjs','crossing.js','crossing-render.js','rail-light.mjs','rail-pose.mjs','CREDITS.txt','surface-field.bin.gz','state.json','rolling/rail-field.bin.gz','rolling/rail-sun-volume.bin.gz','rolling/clearance-report.json','rolling/rail-light-report.json','audio/game-audio.js','audio/street-interactions.js'}
  for rel,info in spring.items():
   if rel not in winterAllowed and not re.fullmatch(r'maps/[0-9]{1,3}-[cn]\.webp',rel):raise ValueError('Unexpected seasonal file '+rel)
   key='spring/'+rel;require([key]);data=out[key]
   if info['bytes']!=len(data) or info['sha256']!=sha(data):raise ValueError('Seasonal file outside signed inventory '+rel)
  sw=json.loads(out['spring/world.json'])
  if sm['geometrySha256']!=sw['sourceSha'] or sm.get('railModelSha256')!=sha(out['rolling/yomichi-local-car.bin.gz']):raise ValueError('Seasonal geometry/rail mismatch')
  raw=gzip.decompress(out['spring/scene.bin.gz'])
  if len(raw)!=sw['vertexBytes'] or len(raw)!=sw['tris']*3*sw['stride'] or len(gzip.decompress(out['spring/light.bin.gz']))!=sw['tris']*16 or len(gzip.decompress(out['spring/leaf-back.bin.gz']))!=sw['tris']*8:raise ValueError('Seasonal light does not match geometry')
  actions=lambda w:{a['placeId']:a.get('action') for a in w['actions'] if 'placeId' in a}
  if actions(sw)!=actions(world):raise ValueError('Seasonal route dropped or changed accepted interactive mechanisms')
  if len(sw['materials'])!=len(world['materials']):raise ValueError('Seasonal inherited material index mismatch')
 def url(k,u):
  p=urlsplit(u);t=unquote(p.path)
  if not u or u.startswith(('data:','blob:','#')):return
  if p.scheme or p.netloc or t.startswith(('/','\\')) or '\\' in t:errors.append((k,'non-local',u));return
  r=(build/k).parent/t
  try:resolved=r.resolve().relative_to(build.resolve()).as_posix()
  except ValueError:errors.append((k,'outside',u));return
  if resolved=='.' and 'index.html' in out:resolved='index.html'
  if resolved not in out and resolved.rstrip('/')+'/index.html' in out:resolved=resolved.rstrip('/')+'/index.html'
  if resolved not in out and resolved!='CREDITS.txt':errors.append((k,'missing',u))
 class HTML(HTMLParser):
  def handle_starttag(self,tag,attrs):
   a=dict(attrs)
   if 'src' in a:url(self.file,a['src'])
   if tag in ('link','a') and 'href' in a:url(self.file,a['href'])
 for name in ['index.html','spring/index.html']:
  if name in out:parser=HTML();parser.file=name;parser.feed(out[name].decode('utf8'))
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
