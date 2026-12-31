#!/usr/bin/env python3
"""Stage only the actual v4 measured vertex irradiance field, never V2/V3."""
from pathlib import Path
import sys,json,gzip,hashlib,shutil
import numpy as np
D=Path(sys.argv[1]).resolve();F=Path(sys.argv[2]).resolve();C=Path(sys.argv[3]).resolve()
if D.name in {'candidate-v2-play','v2stage','v3-sealed','v3-cooked-partial','v3-authored','fixture'}:raise SystemExit('Frozen V2/V3 forbidden')
h=lambda b:hashlib.sha256(b).hexdigest()
meta=(F/'surface-gi.json').read_bytes();j=json.loads(meta);docp=D/'imports'/'placements.json';doc=json.loads(docp.read_text());irr=json.loads((D/'imports'/'irradiance.json').read_text());cap=json.loads((C/'capture-report.json').read_text());lock=json.loads((C/'optical-lock.json').read_text())
assert j['version']==1 and j['encoding']=='rgba16f-linear-irradiance-valid' and j['texelsPerVertex']==2 and j['bin']=='surface-gi.bin.gz'
assert j['inputDigest']==irr['inputDigest']==cap['geometryDigest'] and j['canonicalGeometry']==lock['canonicalGeometry'],'wrong v4 physical geometry'
assert j['samples']>=48,'insufficient surface integration budget'
assert j['maxSharedSeamHalfFloatError']<1e-6 and j['duplicateEdgeMaxInterpolationError']<1e-6,'surface seam mismatch'
assert isinstance(j.get('heldoutQA'),dict) and j['heldoutQA']['samples']>0,'missing independent physical held-out sample check'
print('Independent surface held-out:',j['heldoutQA'])
w,jh=j['width'],j['height'];assert 1<=w<=2048 and 1<=jh<=4096 and w*jh*8<=48*1024**2
packed=(F/j['bin']).read_bytes();raw=gzip.decompress(packed);assert h(packed)==j['sha256'] and h(raw)==j['rawHash'] and len(raw)==w*jh*8
x=np.frombuffer(raw,'<f2').reshape(-1,4);assert np.isfinite(x).all() and x[:,:3].min()>=0 and np.isin(x[:,3],[0,1]).all()
models={m['id']:m for m in doc['models']};n=0;keys=set()
for e in j['entries']:
 model=models[e['modelId']];i=e['instanceIndex'];assert 0<=i<len(doc['instances']) and doc['instances'][i]['model']==e['modelId'] and model['adaptedSourceSha256']==e['adaptedSourceSha256']
 assert int(e['baseTexel'])==n and e['vertexCount']>0;n+=2*e['vertexCount'];key=(i,e['modelId'],e['nodeIndex'],e['meshIndex'],e['primitiveIndex']);assert key not in keys;keys.add(key)
assert n==2*j['vertexCountToShader'] and n<=len(x) and np.all(x[n:]==0)
print('Actual measured vertex texels matched:',n,'atlas bytes',len(raw),'valid',int((x[:n,3]>0).sum()),'rows',len(keys),'SHA metadata',h(meta))
print("Secondary field ABI validation only. Use transport install_surface_gi.py to stage exact native/cook receipt.");sys.exit(0)
