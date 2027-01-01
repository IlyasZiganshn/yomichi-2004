#!/usr/bin/env python3
"""Losslessly externalize only already-cooked fallback images as small verified groups.
Run on a new isolated stage, never a published or frozen candidate.
"""
from pathlib import Path
import argparse,collections,copy,gzip,hashlib,importlib.util,json,posixpath,struct,sys,tempfile
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda j:json.dumps(j,separators=(',',':'),ensure_ascii=False).encode()
def raw(path): 
 b=path.read_bytes();return gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b
def split(b):
 assert b[:4]==b'glTF' and struct.unpack_from('<I',b,4)[0]==2
 n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),b[28+n:]
def glb(j,b):
 r=J(j);r+=b' '*((-len(r))%4);b+=b'\0'*((-len(b))%4)
 return struct.pack('<III',0x46546c67,2,28+len(r)+len(b))+struct.pack('<II',len(r),0x4e4f534a)+r+struct.pack('<II',len(b),0x004e4942)+b
def view(b,v):p=v.get('byteOffset',0);return b[p:p+v['byteLength']]
def source(j,b):
 protected={a['bufferView'] for a in j.get('accessors',[]) if 'bufferView'in a}
 for a in j.get('accessors',[]):
  if 'sparse'in a:protected.update(a['sparse'][k]['bufferView']for k in ('indices','values'))
 for im in j.get('images',[]):
  i=im['bufferView'];v=j['bufferViews'][i];p=view(b,v);assert i not in protected and 'uri'not in im and p and len(p)==v['byteLength'] and 'yomichiRaster'in im.get('extras',{})
  assert im['mimeType'] in ['image/jpeg','image/png','image/webp'];yield i,p,im['mimeType']
def pack(d):
 root=d/'imports';mp=root/'placements.json';doc=json.loads(mp.read_text())
 assert doc.get('textureStorage') and not doc.get('textureFallback')
 assert d.name not in ['v3-sealed','v4-no-surface-visual','v4-cooked-partial','v4-core-prepared','v4-authored','v5-authored'] and not(root/'texture-fallback').exists()
 data={};meta={};before_wire=0;total_embedded=0;nonimage=0
 for m in doc['models']:
  path=root/m['url'];assert path.resolve().is_relative_to(root.resolve()) and m['url'].endswith('.glb.gz')
  b=raw(path);assert H(b)==m['sourceSha256'];j,x=split(b);before_wire+=path.stat().st_size
  for i,p,mime in source(j,x):
   h=H(p);assert data.setdefault(h,p)==p and meta.setdefault(h,{'bytes':len(p),'mimeType':mime})=={'bytes':len(p),'mimeType':mime}
   total_embedded+=len(p)-4
 groups=[]
 with tempfile.TemporaryDirectory(prefix='pack-fallback-',dir=d.parent) as f:
  t=Path(f);fo=t/'texture-fallback';fo.mkdir();models=t/'models';models.mkdir()
  # Content order stable across scenes; <=4MiB unless a single exact image is bigger.
  cap=4*1024*1024;acc=bytearray();members=[]
  def flush():
   if not members:return
   h=H(acc);name=h+'.bin';(fo/name).write_bytes(acc)
   groups.append({'sha256':h,'bytes':len(acc),'url':name,'members':len(members)})
   for k,s,n in members:meta[k].update(groupSha256=h,groupBytes=len(acc),offset=s,packedBytes=n,groupURL=name)
   acc.clear();members.clear()
  for k,p in sorted(data.items()):
   if len(acc)+len(p)>cap:flush()
   members.append((k,len(acc),len(p)));acc.extend(p)
  flush()
  after_wire=0;records=[]
  for m in doc['models']:
   old=raw(root/m['url']);j,b=split(old);q=copy.deepcopy(j);ids=set();rows=list(source(j,b))
   for im,(i,p,mime) in zip(q.get('images',[]),rows):
    h=H(p);z=meta[h];ids.add(i);im.pop('bufferView');im['uri']=posixpath.relpath('texture-fallback/'+z['groupURL'],posixpath.dirname(m['url']) or '.')
    im['extras']['yomichiFallback']={**z,'sha256':h,'sourceCookedView':i};assert (fo/z['groupURL']).read_bytes()[z['offset']:z['offset']+z['bytes']]==p
   out=bytearray()
   for i,(v,w)in enumerate(zip(j['bufferViews'],q['bufferViews'])):
    p=b'\0'*4 if i in ids else view(b,v);w['byteOffset']=len(out);w['byteLength']=len(p);out+=p;out+=b'\0'*((-len(p))%4)
   q['buffers'][0]['byteLength']=len(out);new=glb(q,bytes(out));qq,bb=split(new);rest=copy.deepcopy(qq)
   for i,(v,w)in enumerate(zip(j['bufferViews'],qq['bufferViews'])):
    assert {k:v[k] for k in v if k not in ['byteOffset','byteLength']}=={k:w[k] for k in w if k not in ['byteOffset','byteLength']}
    if i not in ids:assert view(b,v)==view(bb,w);nonimage+=1
   for orig,mod in zip(j.get('images',[]),rest.get('images',[])):
    z=mod['extras'].pop('yomichiFallback');mod.pop('uri');mod['bufferView']=z['sourceCookedView'];assert z['sha256']==H(view(b,j['bufferViews'][orig['bufferView']]))
   rest['bufferViews']=j['bufferViews'];rest['buffers']=j['buffers'];assert rest==j
   wire=gzip.compress(new,compresslevel=6,mtime=0);assert gzip.decompress(wire)==new;path=models/m['url'];path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(wire);after_wire+=len(wire)
   records.append({'id':m['id'],'beforeCookedSHA256':H(old),'afterCookedSHA256':H(new),'fallbackImageRefs':len(rows),'nonimageViews':len(j['bufferViews'])-len(ids),'adaptedSourceSha256':m['adaptedSourceSha256']})
   m['embeddedFallbackSourceSha256']=m['sourceSha256'];m.update(sourceSha256=H(new),decodedBytes=len(new),transferBytes=len(wire))
  receipt={'version':2,'scheme':'verified packed fallback images; no geometry, material, or pixel data change','models':records,'groups':groups,'images':meta,'previousModelWireBytes':before_wire,'etcModelWireBytes':after_wire,'etcTransferSavedBytes':before_wire-after_wire,'fallbackUniqueBytes':sum(len(p) for p in data.values()),'nonimageViewsExact':nonimage,'embeddedPayloadRemoved':total_embedded}
  (fo/'index.json').write_bytes(J(receipt));doc['textureFallback']={'url':'texture-fallback/index.json','sha256':H((fo/'index.json').read_bytes()),'version':2}
  # All data validated before touching the isolated stage.
  (root/'texture-fallback').mkdir()
  for p in fo.iterdir():p.replace(root/'texture-fallback'/p.name)
  for m in doc['models']:(models/m['url']).replace(root/m['url'])
  mp.write_bytes(J(doc))
 print(json.dumps({k:v for k,v in receipt.items() if k not in ['models','images','groups']}|{'files':len(groups)+1,'uniqueImages':len(meta),'maxGroupBytes':max(g['bytes'] for g in groups)}))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dist',type=Path);a=p.parse_args();pack(a.dist.resolve())
