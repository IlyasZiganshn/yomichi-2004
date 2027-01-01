#!/usr/bin/env python3
"""Optional V4-only runtime and native cooked-source verifier compatibility."""
from pathlib import Path
import argparse,shutil
p=argparse.ArgumentParser();p.add_argument('runtime',type=Path);p.add_argument('--verifier',type=Path);p.add_argument('--check-only',action='store_true');a=p.parse_args();root=a.runtime.resolve()
if root.name in {'candidate-v2-play','v2stage','v3-sealed','v3-cooked-partial','v3-authored','fixture'}:raise SystemExit('Never patch frozen V2/V3')
def ch(s,x,y):
 if s.count(x)!=1:raise ValueError('Fallback anchor mismatch: '+x[:120])
 return s.replace(x,y)
f=root/'imports-gltf.mjs';s=f.read_text();s="import {verifiedFallbackImage} from './verified-fallback.mjs';\n"+s
s=ch(s,"return im.uri?(await get(local(im.uri,modelURL))).blob():new Blob([viewBytes(im.bufferView)],{type:im.mimeType});",
       "return im.uri?(im.extras?.yomichiFallback?verifiedFallbackImage(local(im.uri,modelURL),im.extras.yomichiFallback):(await get(local(im.uri,modelURL))).blob()):new Blob([viewBytes(im.bufferView)],{type:im.mimeType});")
t=None
if a.verifier:
 v=a.verifier.resolve();assert 'source-v4' in str(v) or 'v4-lab' in str(v),'Optional verifier patch only v4 source'
 t=v.read_text()
 # Insert only where per-model raw/cooked image provenance is already verified.
 anchor="if not v['extras']and 'extras'not in u:v.pop('extras')"
 insert="""fb=v.get('extras',{}).pop('yomichiFallback',None)
   if fb:
    assert 'uri' in v and 'bufferView' not in v and fb['sourceCookedView']==u['bufferView'] and fb['mimeType']==u['mimeType']
    local=(after/'imports'/Path(item['url']).parent/v['uri']).resolve()
    assert local.is_relative_to((after/'imports'/'texture-fallback').resolve()) and local.is_file()
    payload=local.read_bytes();assert len(payload)==fb['bytes'] and sha(payload)==fb['sha256']
    assert local.name.split('.')[0]==fb['sha256'] and 'embeddedFallbackSourceSha256' in item
    v.pop('uri');v['bufferView']=u['bufferView'];res['externalFallbackImageRefs']=res.get('externalFallbackImageRefs',0)+1
   """
 t=ch(t,anchor,insert+anchor)
 # Verify recorded externalization manifest and model wire/source hashes when present.
 anchor="for item in p1['models']:"
 insert="""fallback= p1.get('textureFallback')
 if fallback:
  idx=after/'imports'/fallback['url'];assert idx.resolve().is_relative_to((after/'imports'/'texture-fallback').resolve()) and sha(idx.read_bytes())==fallback['sha256']
  receipt=json.loads(idx.read_text());assert receipt['version']==1;allReceipts={m['id']:m for m in receipt['models']}
  for m in p1['models']:
   r=allReceipts[m['id']];assert r['beforeCookedSHA256']==m['embeddedFallbackSourceSha256'] and r['afterCookedSHA256']==m['sourceSha256'] and r['adaptedSourceSha256']==m['adaptedSourceSha256']
 """
 t=ch(t,anchor,insert+anchor)
gpu=root/'gpu-surfaces.mjs';gt=None
if gpu.is_file():
 gt=gpu.read_text();gt=ch(gt,"const etc=g.getExtension('WEBGL_compressed_texture_etc'),","const diagnostic=new URL(location.href).searchParams,forceFallback=diagnostic.has('qa')&&diagnostic.has('forceFallback');const etc=forceFallback?null:g.getExtension('WEBGL_compressed_texture_etc'),")
if a.check_only:print('V4 external-fallback source anchors compatible');raise SystemExit(0)
f.write_text(s);shutil.copy2(Path(__file__).with_name('verified-fallback.mjs'),root/'verified-fallback.mjs')
if gt is not None:gpu.write_text(gt)
if t is not None:v.write_text(t)
print('V4 local lazy verified fallback image runtime and optional cooked verifier staged.')
