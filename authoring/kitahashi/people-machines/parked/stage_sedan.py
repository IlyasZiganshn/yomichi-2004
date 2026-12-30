"""Add the licensed family sedan to the source of a district build, pre-assembly/GI.
The old south turn is occupied by one curtained red parked car, not by traffic or a new road.
"""
from pathlib import Path
import json,sys,math,shutil
D=Path(sys.argv[1]).resolve();P=Path(__file__).resolve().parent;M=D/'manifests'
pk=M/'prop-placements.json';d=json.loads(pk.read_text());id='aki-86-sedan';obs={'model':id,'position':[-11.35,-.0116,22.73],'yaw':math.pi/2,'scale':1,'label':'1986 Kiri | parked on the near kerb of the old Aki junction'};m={'id':id,'url':'district/aki-sedan.glb'}
if not any(o['id']==id for o in d['models']):d['models'].append(m);d['instances'].append(obs);pk.write_text(json.dumps(d,ensure_ascii=False,indent=2))
sol=M/'prop-solids.json';q=json.loads(sol.read_text());rec=[-11.35,22.73,4.215,1.698,1.289,-.0116,obs['label']]
if not any(r[-1]==rec[-1]for r in q):q.append(rec);sol.write_text(json.dumps(q,ensure_ascii=False,indent=2))
for source,folder in [('aki-sedan.glb','assets/district'),('AKI-SEDAN-CREDITS.txt','credits'),('aki-sedan-provenance.json','credits')]:
 f=D/folder;f.mkdir(parents=True,exist_ok=True);shutil.copyfile(P/source,f/source)
print('1 parked RHD Kiri 1986 and measured collider staged. Rebuild source/district and GI before final QA.')
