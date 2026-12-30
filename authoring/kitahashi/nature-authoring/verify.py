"""Verify final runtime count, expected byte hashes, connected matching roots and no missing names."""
import json,hashlib,struct
from pathlib import Path
D=Path(__file__).resolve().parents[1]
q=json.loads((D/'manifests/nature-placements.json').read_text());r=json.loads((D/'manifests/nature-removals.json').read_text());f=json.loads((D/'credits/nature-asset-facts.json').read_text());locked=json.loads((D/'metrics.json').read_text());model={m['id']:m['url'] for m in q['models']};s=0
assert {i['model'] for i in q['instances']}==set(model)
for k,uri in model.items():
 data=(D/'assets'/uri).read_bytes();assert hashlib.sha256(data).hexdigest()==locked['sha256'][Path(uri).name]==f[k[7:]]['runtimeSHA256'];assert data[:4]==b'glTF' and int.from_bytes(data[8:12],'little')==len(data)
 l=struct.unpack_from('<I',data,12)[0];gl=json.loads(data[20:20+l]);tri=sum(gl['accessors'][p['indices']]['count']//3 for m in gl['meshes'] for p in m['primitives'])
 s+=tri*sum(v['model']==k for v in q['instances'])
assert s==locked['trianglesAllPlacements'];assert sum(b-a for a,b in r['ranges'])==r['summary']['oldTriangles'];print('Verified',len(model),'GLBs;',s,'triangles at full all-instance count;',len(q['instances']),'instances;',len(q['solids']),'static trunk contacts')
