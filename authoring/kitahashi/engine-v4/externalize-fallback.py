#!/usr/bin/env python3
"""V4 experimental lossless GLB transport: local deduplicated fallback images.

ETC2/EAC clients never need the smaller embedded fallback maps. This moves
those exact *already cooked* image bytes to local content-addressed URIs, keeps
all original non-image bufferView bytes and IDs, and verifies semantic GLTF
equivalence before replacing a new private V4 staging tree. Never run on V3.
"""
from pathlib import Path,PurePosixPath
import json,gzip,hashlib,struct,posixpath,sys,tempfile,shutil,argparse,collections
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda j:json.dumps(j,separators=(',',':'),ensure_ascii=False).encode()
def split(b):
 assert b[:4]==b'glTF' and struct.unpack_from('<I',b,4)[0]==2
 n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n]);assert struct.unpack_from('<I',b,24+n)[0]==0x004e4942
 return j,b[28+n:]
def glb(j,bin):
 r=J(j);r+=b' '*((-len(r))%4);bin+=b'\0'*((-len(bin))%4)
 return struct.pack('<III',0x46546c67,2,28+len(r)+len(bin))+struct.pack('<II',len(r),0x4e4f534a)+r+struct.pack('<II',len(bin),0x004e4942)+bin
def get_view(buf,v):
 p=v.get('byteOffset',0);return buf[p:p+v['byteLength']]
def raw(path):
 b=path.read_bytes();return gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b
def protected_views(j):
 a=set()
 for v in j.get('accessors',[]):
  if 'bufferView'in v:a.add(v['bufferView'])
  if 'sparse'in v:a.update(v['sparse'][k]['bufferView']for k in ('indices','values'))
 return a
def plan(j,buf,model_url,images):
 views=j['bufferViews'];actual=set()
 for im in j.get('images',[]):
  assert 'uri' not in im and 'bufferView'in im and 'yomichiRaster'in im.get('extras',{}),'Requires sealed cooked glTF image provenance'
  i=im['bufferView'];assert i not in protected_views(j),'Image buffer used by geometry'
  by=get_view(buf,views[i]);m=im['mimeType'];ext={'image/jpeg':'jpg','image/png':'png','image/webp':'webp'}[m];sha=H(by);name=sha+'.'+ext
  assert by and len(by)==views[i]['byteLength']
  directory=posixpath.dirname(model_url)
  uri=posixpath.relpath('texture-fallback/'+name,directory or '.')
  assert PurePosixPath(uri).name==name
  images.setdefault(name,{'sha256':sha,'bytes':len(by),'mimeType':m})
  assert images[name]['sha256']==sha and images[name]['bytes']==len(by)
  actual.add(i)
 return actual
def externalized(raw_bytes,model_url,image_dir,images):
 import copy
 before,ob=split(raw_bytes);view_ids=plan(before,ob,model_url,images);j=copy.deepcopy(before)
 if not view_ids:return raw_bytes,{'fallbackImageRefs':0,'embeddedBytesRemoved':0,'nonimageViews':len(before['bufferViews']),'beforeCookedSHA256':H(raw_bytes),'afterCookedSHA256':H(raw_bytes)}
 for src,dst in zip(before.get('images',[]),j.get('images',[])):
  i=src['bufferView'];by=get_view(ob,before['bufferViews'][i]);m=src['mimeType'];sha=H(by);name=sha+'.'+{'image/jpeg':'jpg','image/png':'png','image/webp':'webp'}[m];file=image_dir/name
  if file.exists():assert file.read_bytes()==by
  else:file.write_bytes(by)
  uri=posixpath.relpath('texture-fallback/'+name,posixpath.dirname(model_url) or '.')
  dst.pop('bufferView');dst['uri']=uri;dst.setdefault('extras',{})['yomichiFallback']={'sha256':sha,'bytes':len(by),'mimeType':m,'sourceCookedView':i}
 out=bytearray()
 for i,(src,dst)in enumerate(zip(before['bufferViews'],j['bufferViews'])):
  # Image views cease to be referenced by images, but keep their original
  # numerical IDs and valid nonzero length; no accessor can point here.
  by=b'\0\0\0\0' if i in view_ids else get_view(ob,src)
  dst['byteOffset']=len(out);dst['byteLength']=len(by);out+=by;out+=b'\0'*((-len(by))%4)
 j['buffers'][0]['byteLength']=len(out);packed=glb(j,bytes(out))
 # Independently compare actual final GLTF, restoring only image transport.
 after,nb=split(packed);verify=copy.deepcopy(after)
 assert len(before['bufferViews'])==len(after['bufferViews'])
 for i,(v,w)in enumerate(zip(before['bufferViews'],after['bufferViews'])):
  assert {k:x for k,x in v.items()if k not in ('byteOffset','byteLength')}=={k:x for k,x in w.items()if k not in ('byteOffset','byteLength')}
  if i not in view_ids:assert get_view(ob,v)==get_view(nb,w),'non-image geometry changed'
 for a,b in zip(before.get('images',[]),verify.get('images',[])):
  meta=b['extras'].pop('yomichiFallback');ref=b.pop('uri');f=image_dir/posixpath.basename(ref)
  assert meta['sourceCookedView']==a['bufferView'] and meta['sha256']==H(f.read_bytes())
  assert f.read_bytes()==get_view(ob,before['bufferViews'][a['bufferView']])
  assert meta['mimeType']==a['mimeType'] and meta['bytes']==f.stat().st_size
  b['bufferView']=a['bufferView']
 verify['bufferViews']=before['bufferViews'];verify['buffers']=before['buffers'];assert before==verify,'non-image JSON semantics changed'
 return packed,{'fallbackImageRefs':len(before['images']),'embeddedBytesRemoved':sum(before['bufferViews'][n]['byteLength']-4 for n in view_ids),'nonimageViews':len(before['bufferViews'])-len(view_ids),'beforeCookedSHA256':H(raw_bytes),'afterCookedSHA256':H(packed)}
def main():
 p=argparse.ArgumentParser();p.add_argument('dist',type=Path);p.add_argument('--estimate',action='store_true');a=p.parse_args();d=a.dist.resolve()
 if not a.estimate and d.name in {'candidate-v2-play','v2stage','v3-sealed','v3-cooked-partial','v3-authored','fixture'}:raise SystemExit('Frozen V2/V3: estimate only')
 root=d/'imports';mp=root/'placements.json';doc=json.loads(mp.read_text());assert doc.get('textureStorage'),'native GPU textures missing'
 assert 'textureFallback' not in doc,'Already externalized; do not repeat';images={};oldwire=removed=0;modelstats=[]
 # Dry proof and exact payload size, no recompression or mutation.
 for m in doc['models']:
  f=root/m['url'];assert f.resolve().is_relative_to(root.resolve()) and str(f).endswith('.glb.gz')
  b=raw(f);assert H(b)==m['sourceSha256'];j,x=split(b);v=plan(j,x,m['url'],images);removed+=sum(j['bufferViews'][k]['byteLength']-4 for k in v);oldwire+=f.stat().st_size
 print('fallback estimate',{'models':len(doc['models']),'uniqueFallbackImages':len(images),'embeddedPayloadRemoved':removed,'dedupBytes':sum(v['bytes']for v in images.values()),'previousModelWireBytes':oldwire})
 if a.estimate:return
 with tempfile.TemporaryDirectory(prefix='v4-external-fallback-',dir=d.parent)as temp:
  t=Path(temp);image_dir=t/'texture-fallback';image_dir.mkdir();out=t/'models';out.mkdir();nextwire=0
  for m in doc['models']:
   b=raw(root/m['url']);q,e=externalized(b,m['url'],image_dir,images);f=out/m['url'];f.parent.mkdir(exist_ok=True,parents=True);z=gzip.compress(q,compresslevel=6,mtime=0);assert gzip.decompress(z)==q;f.write_bytes(z)
   nextwire+=len(z);e.update({'id':m['id'],'adaptedSourceSha256':m['adaptedSourceSha256'],'beforeWire':m['transferBytes'],'afterWire':len(z),'url':m['url']});modelstats.append(e)
   m['embeddedFallbackSourceSha256']=m['sourceSha256'];m.update(sourceSha256=H(q),decodedBytes=len(q),transferBytes=len(z))
  summary={'version':1,'scheme':'lossless local cooked fallback URI externalization; original non-image ranges and GLTF semantics exact','models':modelstats,'images':images,'previousModelWireBytes':oldwire,'etcModelWireBytes':nextwire,'etcTransferSavedBytes':oldwire-nextwire,'fallbackUniqueBytes':sum(v['bytes']for v in images.values())}
  idx=image_dir/'index.json';idx.write_bytes(J(summary));doc['textureFallback']={'url':'texture-fallback/index.json','sha256':H(idx.read_bytes())}
  # Only after all complete semantic comparisons succeeded, install into private dist.
  assert not(root/'texture-fallback').exists()
  shutil.copytree(image_dir,root/'texture-fallback')
  for m in doc['models']:
   f=root/m['url'];tmp=f.with_suffix(f.suffix+'.external-tmp');shutil.copy2(out/m['url'],tmp);tmp.replace(f)
  tmp=mp.with_suffix('.external-tmp');tmp.write_bytes(J(doc));tmp.replace(mp)
 print('Exact ETC model wire saving',oldwire-nextwire,'bytes; fallback images',sum(v['bytes']for v in images.values()),'bytes independent local files. Remember updated source verifier and actual A/B.')
if __name__=='__main__':main()
