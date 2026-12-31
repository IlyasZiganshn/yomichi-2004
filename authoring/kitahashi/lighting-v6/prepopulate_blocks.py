#!/usr/bin/env python3
"""Exact ETC2/EAC block-only cache prepopulation. Never writes source GLB or cooked raw stage.
Uses the authoritative production pack_textures.gpu_levels implementation and key ABI.
Existing relevant cache pairs accepted only with exact byte-hash proof or re-encoding comparison.
"""
from pathlib import Path
import argparse,hashlib,json,struct,math,io,importlib.util,importlib.metadata,time,os
from PIL import Image

def sha(b):return hashlib.sha256(b).hexdigest()
def atomic(p,data):
 tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_bytes(data);tmp.replace(p)
def run(pack,raw,assets,cache):
 assert importlib.metadata.version('etcpak')=='0.9.15','exact encoder dependency'
 spec=importlib.util.spec_from_file_location('yomi_pack_textures',pack);P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)
 assert P.h(b'abc')==sha(b'abc') and P.jp(['a','s',2])==b'["a","s",2]'
 cache.mkdir(exist_ok=True,parents=True);assert cache.resolve()!=assets.resolve() and cache.resolve()!=raw.resolve();proof=cache/'block-byte-proofs.jsonl';known={}
 if proof.is_file():
  for line in proof.read_text().splitlines():
   try:q=json.loads(line);known[q['bid']]=q
   except Exception:continue
 doc=json.loads((raw/'imports/placements.json').read_text());seen=set();models=[];generated=verified=reencoded=repair=0;totalBytes=0;start=time.monotonic();sourcePackSHA=sha(pack.read_bytes())
 with proof.open('a',buffering=1) as log:
  for row in doc['models']:
   u=row['url'];assert u.endswith('.glb') and not u.startswith('/') and '..'not in Path(u).parts;b=(assets/u).read_bytes();assert sha(b)==sha((raw/'imports'/u).read_bytes()),('source mismatch',u)
   n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n]);binary=b[28+n:];roles={}
   for m in g.get('materials',[]):
    pm=m.get('pbrMetallicRoughness',{})
    for role,ref in [('s',pm.get('baseColorTexture')),('s',m.get('emissiveTexture')),('n',m.get('normalTexture')),('m',pm.get('metallicRoughnessTexture')),('a',m.get('occlusionTexture'))]:
     if ref is None:continue
     tx=g['textures'][ref['index']];i=tx.get('extensions',{}).get('EXT_texture_webp',{}).get('source',tx.get('source'));roles.setdefault(i,set()).add(role)
   for i,roleSet in sorted(roles.items()):
    v=g['bufferViews'][g['images'][i]['bufferView']];by=binary[v.get('byteOffset',0):][:v['byteLength']];srcSha=P.h(by)
    for role in sorted(roleSet):
     rev=3 if role=='a' else 2;bid=P.h(P.jp([srcSha,role,rev]));assert bid==sha(json.dumps([srcSha,role,rev],ensure_ascii=False,separators=(',',':')).encode())
     if bid in seen:continue
     seen.add(bid);f=cache/(bid+'.bin');j=cache/(bid+'.json');q=known.get(bid);valid=False
     if f.is_file() and j.is_file():
      try:
       bb=f.read_bytes();meta=j.read_bytes();fmt,levels=json.loads(meta);assert fmt in {'s':{'rgb','rgba'},'n':{'rg'},'m':{'rg'},'a':{'r'}}[role]
       assert levels[-1][:2]==[1,1] and all(a[2]==math.ceil(a[0]/4)*math.ceil(a[1]/4)*(8 if fmt in ['r','rgb']else 16)for a in levels) and len(bb)==sum(a[2]for a in levels)
       assert all(levels[k+1][:2]==[max(1,levels[k][0]//2),max(1,levels[k][1]//2)] for k in range(len(levels)-1))
       valid=bool(q and q['encoder']=='etcpak==0.9.15'and q['sourcePackSHA256']==sourcePackSHA and q['sourceImageSHA256']==srcSha and q['role']==role and q['rev']==rev and q['blockSHA256']==sha(bb)and q['metadataSHA256']==sha(meta))
      except Exception:valid=False
     if valid:verified+=1;totalBytes+=f.stat().st_size
     else:
      had=f.is_file() or j.is_file();old=f.read_bytes() if f.is_file() else None;oldmeta=j.read_bytes() if j.is_file() else None
      fmt,levels,bb=P.gpu_levels(Image.open(io.BytesIO(by)),role);meta=P.jp([fmt,levels]);assert len(bb)==sum(a[2]for a in levels)
      if had:
       reencoded+=1
       if old!=bb or oldmeta!=meta:repair+=1
      else:generated+=1
      atomic(f,bb);atomic(j,meta);assert f.read_bytes()==bb and j.read_bytes()==meta
      rec={'bid':bid,'sourceImageSHA256':srcSha,'role':role,'rev':rev,'encoder':'etcpak==0.9.15','sourcePackSHA256':sourcePackSHA,'blockSHA256':sha(bb),'metadataSHA256':sha(meta),'bytes':len(bb),'mode':fmt,'levels':levels};log.write(json.dumps(rec,separators=(',',':'))+'\n');log.flush();os.fsync(log.fileno());known[bid]=rec;totalBytes+=len(bb)
     if len(seen)%25==0:print('blocks',len(seen),'encoded',generated,'verified reuse',verified,'reencoded',reencoded,'bytes',totalBytes,'wall',round(time.monotonic()-start,1),'model',row['id'],flush=True)
   models.append([row['id'],u,sha(b)])
 # Re-read every actual pair with cryptographic proof after entire write; no metadata-only hits.
 for bid in seen:
  q=known[bid];assert q['blockSHA256']==sha((cache/(bid+'.bin')).read_bytes()) and q['metadataSHA256']==sha((cache/(bid+'.json')).read_bytes())
 receipt={'status':'PASS','encoder':'etcpak==0.9.15','sourcePackSHA256':sourcePackSHA,'models':len(models),'instances':len(doc['instances']),'sourceModelReceiptSHA256':sha(P.jp(models)),'uniqueBlocks':len(seen),'newEncodes':generated,'verifiedExisting':verified,'reencodedExisting':reencoded,'repairedCachePairs':repair,'exactBlockBytes':totalBytes,'blockProofSHA256':sha(proof.read_bytes()),'wallSeconds':round(time.monotonic()-start,2)};atomic(cache/'cache-receipt.json',json.dumps(receipt,indent=2).encode());print(json.dumps(receipt,indent=2),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('pack',type=Path);p.add_argument('raw',type=Path);p.add_argument('assets',type=Path);p.add_argument('cache',type=Path);a=p.parse_args();run(a.pack,a.raw,a.assets,a.cache)
