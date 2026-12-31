"""Fast SHA-256 receipt for the optical inputs, canonical across gzip packing,
server transport encodings, labels and JSON or archive formatting. Reports actual
pose/layout changes even when filenames remain unchanged.
Usage: geometry_lock.py DIST OUTPUT; geometry_lock.py NEW_DIST --check SAVED_JSON
"""
import json,sys,pathlib,gzip,hashlib
from pathlib import Path
from road_optical import source_receipt as road_receipt
from lighting_profile import source_receipt as lighting_receipt
sha=lambda b:hashlib.sha256(b).hexdigest()
def data(p):
 b=p.read_bytes();return gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b
enc=lambda x:json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def optical_lock(d):
 d=Path(d);p=json.loads((d/'imports/placements.json').read_text());w=json.loads((d/'world.json').read_text());models={m['id']:sha(data(d/'imports'/m['url']))for m in p['models']};rows=[]
 for q in p['instances']:
  a={k:q[k] for k in ['model','position','scale','yaw','quaternion','matrix']if k in q};rows.append(sha(enc(a)))
 ij={'staticGLBs':models,'placedTransforms':sha(enc(sorted(rows))),'legacyTriangles':sha(data(d/'scene.bin.gz')),'legacyMaps':{q.name:sha(data(q))for q in sorted((d/'maps').glob('*.webp'))},'baseCalibration':sha(enc(w['averages'])),'sky':sha(data(d/'sky-angular.bin.gz'))}
 measuredRoad=road_receipt(d)
 if measuredRoad:ij['measuredRoad']=measuredRoad
 profile=lighting_receipt(d)
 if profile:ij['lightingProfile']=profile
 # Measured optional display sky is versioned with its matching physical radiance.
 if (d/'sky-display.json').exists():
  q=json.loads((d/'sky-display.json').read_text());ij['skyDisplay']=sha(data(d/q['bin']));ij['skyDisplayLayout']=sha(enc(q))
 return {'canonicalGeometry':sha(enc(ij)),'instances':len(rows),'types':len(models),'components':ij}
if __name__=='__main__':
 now=optical_lock(sys.argv[1]);
 if sys.argv[2]=='--check':
  old=json.loads(Path(sys.argv[3]).read_text());ok=now['canonicalGeometry']==old['canonicalGeometry'];print('MATCH: identical decoded models, transforms, legacy geometry/maps and sky.' if ok else 'DIFF: '+', '.join(k for k in now['components'] if now['components'][k]!=old['components'].get(k)));sys.exit(0 if ok else 1)
 Path(sys.argv[2]).write_text(json.dumps(now,indent=1));print(now['canonicalGeometry'])
