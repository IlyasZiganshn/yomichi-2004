"""Exact target-only physical texel jobs derived from the already-verified chart layout."""
from pathlib import Path
import argparse, json, hashlib, sys
import numpy as np
p=argparse.ArgumentParser()
p.add_argument('source',type=Path);p.add_argument('authored',type=Path);p.add_argument('capture',type=Path)
p.add_argument('charts',type=Path);p.add_argument('base',type=Path);p.add_argument('solver',type=Path);p.add_argument('out',type=Path)
a=p.parse_args()
for k,v in vars(a).items():setattr(a,k,v.resolve())
sys.path.insert(0,str(a.source/'authoring/kitahashi/contact-atlas'))
sys.path.insert(0,str(a.source/'authoring/kitahashi/native'))
import chart_common as C
from chart_bake import verify_source,sha,ys
from install_contact import require
assert not a.out.exists();a.out.mkdir()
m,lock,r=require(a.authored,a.capture,a.charts,a.base)
L=json.loads((a.charts/'chart-layout.json').read_text());targets=[43,44]
assert r['nativeInputDigest']=='ea9afb33245f772fe9ec57d74860df0fbfdcd6fece4d4454e780b202f4c6e2a0'
tex=np.fromfile(a.charts/'texel-map.bin','<i4').reshape(2,L['height'],L['width'])
jobs=np.fromfile(a.charts/'texel-jobs.bin',C.JOB);mask=np.zeros(tex.shape,bool)
for i in targets:
 q=L['charts'][i];assert q['modelId']=='aki-komatsu' and q['sides']==[0] and q['pitch']==.1
 y,x=ys(q);mask[0,y,x]=tex[0,y,x]>=0
ids=np.unique(tex[mask]);assert len(ids)==903 and np.array_equal(np.isin(tex,ids),mask)
import gzip
A=np.frombuffer(gzip.decompress((a.base/m['bin']).read_bytes()),'<f2').reshape(*tex.shape,4)
assert not A[mask].any()
ids.astype('<i4').tofile(a.out/'target.ids');jobs[ids].tofile(a.out/'primary.jobs')
baseEvidence=json.loads((a.base/'holdout-evidence.json').read_text());assert all(any(g['chart']==i and g['side']==0 and g['passed'] for g in baseEvidence['visibility']) for i in targets)
print('Independent base physical gate',r,'Target physical jobs',len(ids))
d={'inputDigest':r['nativeInputDigest'],'baseMetaSHA256':sha(a.base/'contact-atlas.json'),'baseRawHash':m['rawHash'],'baseGuardSHA256':sha(a.base/'guard-report.json'),'layoutSHA256':sha(a.charts/'chart-layout.json'),'nativeSolverSHA256':sha(a.solver),'targetIDs':[42,45],'targetTexels':len(ids),'primaryJobsSHA256':sha(a.out/'primary.jobs'),'nativeSourceSHA256':sha(a.source/'authoring/kitahashi/contact-atlas/chart_samples.cpp'),'metricPitchMeters':.1}
(a.out/'preflight.json').write_bytes(C.enc(d))
