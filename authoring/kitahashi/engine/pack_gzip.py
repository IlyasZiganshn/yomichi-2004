#!/usr/bin/env python3
"""Lossless GLB transport packing. Mutates only this dist's named model files.
Archives the original a second time by SHA256 outside dist before removing
the uncompressed public copy. Re-running is safe. Never alters author files.
"""
import time,argparse,hashlib,gzip,json
from pathlib import Path
def pack(d,cache=None):
 p=d/'imports'/'placements.json';doc=json.loads(p.read_text());cache=Path(cache or (d.parent/'original-glb-cache')).resolve()
 if cache.is_relative_to(d.resolve()):raise ValueError('Source cache must stay outside dist')
 cache.mkdir(parents=True,exist_ok=True);T=time.monotonic();rows=[];done={}
 for row in doc['models']:
  u=row['url'];src=(p.parent/u).resolve()
  if not src.is_relative_to(p.parent.resolve()):raise ValueError('Unsafe asset path')
  if u in done:row.update(done[u]);continue
  if u.endswith('.glb.gz'):
   z=src.read_bytes();b=gzip.decompress(z);name=u
  elif u.endswith('.glb'):
   b=src.read_bytes();z=gzip.compress(b,compresslevel=6,mtime=0);name=u+'.gz';dst=Path(str(src)+'.gz');dst.write_bytes(z)
   if gzip.decompress(dst.read_bytes())!=b:raise ValueError('Lossless verification failed')
  else:continue
  if b[:4]!=b'glTF':raise ValueError('Unexpected source format')
  h=hashlib.sha256(b).hexdigest(); original=cache/(h+'.glb')
  if not original.exists():original.write_bytes(b)
  if hashlib.sha256(original.read_bytes()).hexdigest()!=h:raise ValueError('Original archive failed before dist packing')
  update={'url':name,'sourceSha256':h,'decodedBytes':len(b),'transferBytes':len(z)};row.update(update);done[u]=update;rows.append([row['id'],len(b),len(z)])
  if u.endswith('.glb'):src.unlink()
 p.write_text(json.dumps(doc,ensure_ascii=False,separators=(',',':'))+'\n')
 print('GLB gzip verified:',len(rows),'models;',sum(x[1]for x in rows),'->',sum(x[2]for x in rows),'bytes;',round(time.monotonic()-T,2),'s encode + compare + archive.')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('dist',type=Path);a.add_argument('--source-cache',type=Path);v=a.parse_args();pack(v.dist,v.source_cache)
