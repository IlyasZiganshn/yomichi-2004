"""Run this on any reassembled actual raw candidate after all authoring packs. Zero old ghost colliders; check GLB bytes visible to native and GPU cooks and all five transformed placements."""
from pathlib import Path
import json,hashlib,sys
D=Path(__file__).resolve().parents[1];root=Path(sys.argv[1]);w=json.loads((root/'world.json').read_text());p=json.loads((root/'imports/placements.json').read_text());d=json.loads((D/'source/delta.json').read_text());facts=json.loads((root/'imports/credits/canopy-visibility.json').read_text());I={a['id']:a['url']for a in p['models']};H={a['asset']:a['modelForNativeCaptureAndGPUCookSHA256']for a in facts['models']};out=[]
for r in d['rows']:
 o=r['new'];loc=I[o['model']];sha=hashlib.sha256((root/'imports'/loc).read_bytes()).hexdigest();assert sha==H[loc];assert p['instances'].count(o)==1 and r['old'] not in p['instances'];assert r['oldSolid'] not in w['solids']and all(w['solids'].count(a)==1 for a in r['newSolids']);out.append({'id':r['id'],'asset':loc,'sha256':sha,'placement':o['position'],'oldColliderAbsent':True,'physicalPrimitives':len(r['newSolids'])})
print(json.dumps(dict(types=len(I),instances=len(p['instances']),opticalModels=len(H),packets=out),indent=2))
