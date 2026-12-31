"""Pre-bake stage for source railside signal/arm/cabinet. Does not add a new train.
Must run AFTER any architecture-manifest collection, BEFORE mixed geometry/transport bake.
"""
from pathlib import Path
import json,math,sys,hashlib,shutil
R=Path(__file__).resolve().parent;E=R/'export';K=Path(sys.argv[1]).resolve();M=K/'manifests';A=K/'assets/district';A.mkdir(parents=True,exist_ok=True);C=K/'credits';C.mkdir(exist_ok=True);pr=json.loads((E/'rail-infrastructure-provenance.json').read_text())
P=M/'prop-placements.json';doc=json.loads(P.read_text());ids={'rail-mast','rail-gearbox'};doc['models']=[m for m in doc['models']if m['id']not in ids];doc['instances']=[m for m in doc['instances']if m['model']not in ids];pSol=M/'prop-solids.json';sols=[q for q in json.loads(pSol.read_text())if not q[6].startswith(('Rail | source-pole','Rail | source-gearbox'))]
exFile=M/'architecture-removals.json';ex=json.loads(exFile.read_text());names=json.loads((M/'names.json').read_text());rm=[n for n in names if n.startswith('Crossing indication ')];assert len(rm)==4,rm
if isinstance(ex.get('objectNames'),dict):ex['objectNames']['physical-crossing']=rm
else:ex['objectNames']=list(dict.fromkeys(ex.get('objectNames',[])+rm))
ex['removeSolids']=list(dict.fromkeys(ex.get('removeSolids',[])+['Crossing indication']))
for k in pr['static']:
 id=k['id'];f=E/(id+'.glb');assert hashlib.sha256(f.read_bytes()).hexdigest()==k['sha256'];doc['models'].append(dict(id=id,url='district/'+f.name));shutil.copyfile(f,A/f.name)
 cfg=[(-4.06,-27.31,.38),(4.16,-32.50,math.pi+.38)]if id=='rail-mast'else[(-3.5,-27.82,0),(3.5,-27.82,math.pi),(-3.6,-32,0),(3.6,-32,math.pi)]
 for x,z,yaw in cfg:
  nm=('Rail | source-pole' if id=='rail-mast'else'Rail | source-gearbox')+f' {x},{z}';doc['instances'].append(dict(model=id,position=[x,0,z],yaw=yaw,scale=1,label=nm));lo,hi=k['bounds'];sp=1 if yaw==0 else -1
  if id=='rail-mast':sols.append([x,z,.676,.676,3.92826,0,nm]) # upper X plate remains above the player; base blocks foot traffic.
  else:sols.append([round(x+sp*(lo[0]+hi[0])/2,5),round(z+sp*(lo[2]+hi[2])/2,5),round(hi[0]-lo[0],5),round(hi[2]-lo[2],5),round(hi[1],5),0,nm])
for p,q in [(P,doc),(pSol,sols),(exFile,ex)]:p.write_text(json.dumps(q,ensure_ascii=False,indent=2))
shutil.copyfile(E/'rail-infrastructure-provenance.json',C/'rail-infrastructure-provenance.json');(C/'CROSSING-EQUIPMENT-CREDITS.txt').write_text('Japan suburban railway level crossing kit by Free Game 3D Assets. CC0 1.0.\n'+pr['source']['url']+'\n'+pr['source']['licenseURL']+'\n'+pr['notes']+'\n')
print('Two differentiated warning masts and four physical gate motor boxes staged; old mast assemblies/colliders excluded. Run matching integrate_rail.py AFTER assembly.')
