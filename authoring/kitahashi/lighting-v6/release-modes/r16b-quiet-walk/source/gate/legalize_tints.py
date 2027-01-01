from pathlib import Path
import json,gzip,struct,hashlib
P=Path('out');f=P/'kyoto-gate.glb.gz';raw=gzip.decompress(f.read_bytes());L=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+L]);b=raw[28+L:];clamps=[]
for m in j['materials']:
 if not m['name'].startswith('R16 arcade residence'):continue
 p=m['pbrMetallicRoughness'];q=p.get('baseColorFactor')
 if q and max(q)>1:
  old=q.copy();p['baseColorFactor']=[min(1,max(0,x))for x in q];clamps.append((m['name'],old,p['baseColorFactor']))
z=json.dumps(j,separators=(',',':'),ensure_ascii=False).encode();z+=b' '*((-len(z))%4)
raw=struct.pack('<4sII',b'glTF',2,12+8+len(z)+8+len(b))+struct.pack('<I4s',len(z),b'JSON')+z+struct.pack('<I4s',len(b),b'BIN\0')+b
f.write_bytes(gzip.compress(raw,compresslevel=9,mtime=0));(P/'kyoto-gate.glb').write_bytes(raw)
r=json.load(open(P/'receipt.json'));r.update(rawSha256=hashlib.sha256(raw).hexdigest(),gzipSha256=hashlib.sha256(f.read_bytes()).hexdigest(),gzipBytes=f.stat().st_size,rawBytes=len(raw),gltfLegalTintClamps=clamps)
(P/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');(P/'receipts.json').write_text(json.dumps({'gate':r},indent=2)+'\n');print(r['rawSha256'],clamps)
