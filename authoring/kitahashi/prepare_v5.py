"""Prepare V5's exact authored geometry plus physical shared road input, prior to any bake."""
from pathlib import Path
import json,subprocess,sys
K=Path(__file__).resolve().parent;D=Path(sys.argv[1]).resolve()
subprocess.run([sys.executable,str(K/'prepare_v3.py'),str(D)],check=True)
w=D/'world.json';doc=json.loads(w.read_text());sites=json.loads((K/'aki-north-v5/verification/hdr-probe-sites.json').read_text())
for p in sites:
 assert p['clearanceToAnyTriangleMeters']>.30 and p['clearanceToOpaqueMeters']>.30
 assert not any(s['label']==p['label'] for s in doc['captureSites'])
 doc['captureSites'].append({k:p[k] for k in ['position','label']})
doc['build']='Аки и Кита-хаси · Август 2004 · Северные кварталы'
w.write_text(json.dumps(doc,ensure_ascii=False,separators=(',',':')))
subprocess.run([sys.executable,str(K/'native/road_optical.py'),str(D),str(K/'engine/road')],check=True)
print('V5 authored north interior probes:',len(sites),'with >=.30m verified local geometry clearance. Runtime/native common road maps staged.')
