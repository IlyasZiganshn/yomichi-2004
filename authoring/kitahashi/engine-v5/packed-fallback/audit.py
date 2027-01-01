#!/usr/bin/env python3
"""Independent read-only audit of packed fallback against untouched cooked reference."""
from pathlib import Path
import gzip,hashlib,json,struct,sys,urllib.parse
H=lambda b:hashlib.sha256(b).hexdigest()
def glb(p):
 b=gzip.decompress(p.read_bytes());n=struct.unpack_from('<I',b,12)[0];return b,json.loads(b[20:20+n]),b[28+n:]
def by(b,j,i):
 v=j['bufferViews'][i];o=v.get('byteOffset',0);return b[o:o+v['byteLength']]
a,b=map(lambda x:(Path(x).resolve()/'imports'),sys.argv[1:3]);old=json.loads((a/'placements.json').read_text());new=json.loads((b/'placements.json').read_text());idx=b/new['textureFallback']['url'];assert H(idx.read_bytes())==new['textureFallback']['sha256'];r=json.loads(idx.read_text());assert r['version']==2;groups={}
for g in r['groups']:
 p=idx.parent/g['url'];v=p.read_bytes();assert p.name==H(v)+'.bin' and H(v)==g['sha256'] and len(v)==g['bytes'];groups[p.name]=v
ranges={k:[] for k in groups}
for sha,m in r['images'].items():
 p=groups[m['groupURL']];assert m['groupSha256']==H(p) and m['groupBytes']==len(p) and m['packedBytes']==m['bytes'];i=m['offset'];q=m['bytes'];assert i>=0 and i+q<=len(p) and H(p[i:i+q])==sha;ranges[m['groupURL']].append((i,i+q))
for k,rows in ranges.items():
 end=0
 for l,h in sorted(rows):assert end==l;end=h
 assert end==len(groups[k])
seen=set();n=0;v=0
assert old['instances']==new['instances']
for x,y in zip(old['models'],new['models']):
 assert x['id']==y['id'] and x['url']==y['url'] and x['adaptedSourceSha256']==y['adaptedSourceSha256']
 orig,j,blob=glb(a/x['url']);packed,k,bin=glb(b/y['url']);assert H(orig)==x['sourceSha256']==y['embeddedFallbackSourceSha256'] and H(packed)==y['sourceSha256']
 imgs=set()
 for t,u in zip(j.get('images',[]),k.get('images',[])):
  z=u['extras'].pop('yomichiFallback');key=z['sha256'];seen.add(key);assert {q:p for q,p in z.items() if q not in ['sha256','sourceCookedView']}==r['images'][key]
  p=(b/Path(y['url']).parent/u['uri']).resolve();assert p.parent==idx.parent.resolve() and p.name==z['groupURL']
  i=z['sourceCookedView'];assert i==t['bufferView'];imgs.add(i);n+=1;assert by(blob,j,i)==groups[p.name][z['offset']:z['offset']+z['bytes']]
  u['bufferView']=z['sourceCookedView'];u.pop('uri')
 for i in range(len(j['bufferViews'])):
  if i not in imgs:assert by(blob,j,i)==by(bin,k,i);v+=1
 k['bufferViews']=j['bufferViews'];k['buffers']=j['buffers'];assert k==j
assert seen==set(r['images']);assert n==sum(x['fallbackImageRefs'] for x in r['models']) and v==r['nonimageViewsExact']
print(json.dumps({'passed':True,'models':len(new['models']),'imagesReferences':n,'uniqueExactImages':len(seen),'nonimageViewsExact':v,'groupFiles':len(groups),'noOverlapOrGaps':True,'allGltfSemanticBytesExact':True,'normalETCGeometryWireSaved':r['etcTransferSavedBytes']}))
