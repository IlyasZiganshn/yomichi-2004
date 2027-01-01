#!/usr/bin/env python3
from pathlib import Path
import argparse,json,hashlib,gzip
p=argparse.ArgumentParser();p.add_argument('stage',type=Path);p.add_argument('bake',type=Path);p.add_argument('--authored',type=Path);p.add_argument('--runtime',action='store_true');a=p.parse_args();D,B=a.stage.resolve(),a.bake.resolve();A=(a.authored or D).resolve()
lock=json.loads((B/'main/optical-lock.json').read_text());r=json.loads((B/'main/capture-report.json').read_text());j=json.loads((B/'surface-mode.json').read_text());assert j['mode']=='district-sh-only' and not j['experimentalVertexField'] and j['canonicalGeometry']==lock['canonicalGeometry'] and j['inputDigest']==r['geometryDigest']
assert 'measuredRoad'in lock['components'];files=['day-road.mjs','materials/road/NATIVE-CONTRACT.json',*['materials/road/'+v for v in ['civil-field.webp','surface0-color.webp','surface1-color.webp','surface0-nrough.webp','surface1-nrough.webp']]]
for f in files:assert (D/f).is_file()and(A/f).is_file()and hashlib.sha256((D/f).read_bytes()).digest()==hashlib.sha256((A/f).read_bytes()).digest(),('Road source drift',f)
p0=json.loads((D/'imports/placements.json').read_text());assert 'surfaceGI'not in p0 and not (D/'imports/surface-gi.json').exists()and not(D/'imports/surface-gi.bin.gz').exists(),'Unvalidated field or marker in SH-only candidate'
if a.runtime:
 irr=json.loads((D/'imports/irradiance.json').read_text());assert irr['inputDigest']==j['inputDigest'] and irr['radiance'];assert 'surfaceIrradiance:vertexGI.stats()'in(D/'imports-render.mjs').read_text()
print(json.dumps({'mode':j['mode'],'inputDigest':j['inputDigest'],'canonicalGeometry':j['canonicalGeometry'],'verifiedRoadFiles':len(files),'noVertexField':True,'runtime':a.runtime}))
