#!/usr/bin/env python3
"""Independent actual same-pane normal/grazing proof, require direct source target hit."""
from pathlib import Path
import argparse,json,hashlib
import numpy as np
D=np.dtype([('valid','<i4'),('hit','<i4'),('material','<i4'),('angle','<f4'),('R','<f4'),('T','<f4'),('behindRange','<f4'),('reflectionRange','<f4'),('actualTargetError','<f4')]);assert D.itemsize==36
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('poses',type=Path);p.add_argument('jobs',type=Path);p.add_argument('rays',type=Path);p.add_argument('capture',type=Path);p.add_argument('out',type=Path);a=p.parse_args();j=json.loads(a.poses.read_text());r=json.loads((a.capture/'capture-report.json').read_text());assert j['status']=='SOURCE_POSES_READY' and j['jobsSHA256']==sha(a.jobs) and j['expectedMixedFaces']==r['triangles'];x=np.fromfile(a.rays,D);assert len(x)==len(j['pairs'])*2 and np.isfinite(np.stack([x[k] for k in ['angle','R','T','behindRange','reflectionRange']])).all()
 pairs=[]
 for q in j['pairs']:
  if not all(x[v['jobIndex']]['valid'] for v in q['views'].values()):continue
  for case,v in q['views'].items():
   z=x[v['jobIndex']];assert z['hit'] in q['mixedFaceIds'] and z['actualTargetError']<.015 and abs(z['angle']-v['incidenceDegrees'])<.02 and abs(z['R']-v['macroRT'][0])<.0001 and abs(z['T']-v['macroRT'][1])<.0001 and z['R']+z['T']<=1.00001
   v['native']={k:float(z[k]) if z[k].dtype.kind=='f' else int(z[k]) for k in z.dtype.names}
  assert q['views']['normal']['native']['T']>q['views']['grazing']['native']['T'] and q['views']['normal']['native']['R']<q['views']['grazing']['native']['R'];pairs.append(q)
 assert pairs,'No reachable actual pane confirmed by source ray';q={'status':'PASS','nativeInputDigest':r['geometryDigest'],'sourcePosesSHA256':sha(a.poses),'nativeRaySHA256':sha(a.rays),'provenPairs':pairs};a.out.write_text(json.dumps(q,indent=2));print('Actual matched same-pane normal+grazing rays PASS',len(pairs))
