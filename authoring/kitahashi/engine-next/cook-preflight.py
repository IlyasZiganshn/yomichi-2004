#!/usr/bin/env python3
"""Read-only exact source and ETC2 block-cache reuse audit for v3 sealing."""
from pathlib import Path
import hashlib,json,struct,math,sys
r=Path(sys.argv[1]).resolve();assets=Path(sys.argv[2]).resolve();cache=Path(sys.argv[3]).resolve()
H=lambda v:hashlib.sha256(v).hexdigest()
J=lambda v:json.dumps(v,ensure_ascii=False,separators=(',',':')).encode()
doc=json.loads((r/'imports/placements.json').read_text());keys={};manifest=[]
for row in doc['models']:
 u=row['url'];assert u.endswith('.glb'),'Expected raw authored model'
 b=(assets/u).read_bytes();assert H(b)==H((r/'imports'/u).read_bytes()),'Source/stage geometry mismatch '+u
 jlen=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+jlen]);buf=b[28+jlen:];roles={}
 for m in j.get('materials',[]):
  pm=m.get('pbrMetallicRoughness',{})
  for role,ref in [('s',pm.get('baseColorTexture')),('s',m.get('emissiveTexture')),('n',m.get('normalTexture')),('m',pm.get('metallicRoughnessTexture')),('a',m.get('occlusionTexture'))]:
   if ref is None:continue
   tx=j['textures'][ref['index']];i=tx.get('extensions',{}).get('EXT_texture_webp',{}).get('source',tx.get('source'));roles.setdefault(i,set()).add(role)
 for i,rr in roles.items():
  v=j['bufferViews'][j['images'][i]['bufferView']];image=buf[v.get('byteOffset',0):][:v['byteLength']];sha=H(image)
  for role in rr:
   bid=H(J([sha,role,3 if role=='a' else 2]));keys.setdefault(bid,role)
 manifest.append([row['id'],u,H(b)])
hits=miss=0;bad=[];total=0
for key,role in keys.items():
 p=cache/(key+'.json');f=cache/(key+'.bin')
 if not p.is_file() or not f.is_file():miss+=1;continue
 try:
  fmt,l=json.loads(p.read_text());assert fmt in {'s':{'rgb','rgba'},'n':{'rg'},'m':{'rg'},'a':{'r'}}[role] and l[-1][:2]==[1,1]
  assert all(len(a)==3 and a[0]>0 and a[1]>0 and a[2]==math.ceil(a[0]/4)*math.ceil(a[1]/4)*(8 if fmt in {'r','rgb'}else 16) for a in l)
  assert all(l[i+1][:2]==[max(1,l[i][0]//2),max(1,l[i][1]//2)] for i in range(len(l)-1))
  assert f.stat().st_size==sum(a[2]for a in l)
 except (AssertionError,ValueError,KeyError,IndexError,TypeError):bad.append(key);continue
 hits+=1;total+=f.stat().st_size
print(json.dumps({'rawModelsByteMatched':len(manifest),'placements':len(doc['instances']),'modelReceiptSHA':H(J(manifest)),'uniquePbrRasters':len(keys),'validCacheHits':hits,'newBlockEncodes':miss,'badRelevantCacheBlocks':bad,'reusedBlockBytes':total},indent=1))
if bad:raise SystemExit('Relevant cache invalid; use a new clean cache for those keys.')
