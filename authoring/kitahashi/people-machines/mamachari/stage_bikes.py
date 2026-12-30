"""Apply after architecture/nature staging, before canonical assembled geometry/transport.
Replaces both legacy Aki city bicycles, explicitly leaving the separate operational pump bicycle untouched.
"""
from pathlib import Path
import json,hashlib,math,shutil,sys
R=Path(__file__).resolve().parent;E=R/'export';K=Path(sys.argv[1]).resolve();M=K/'manifests';C=K/'credits';C.mkdir(exist_ok=True);S=K/'assets/district';S.mkdir(parents=True,exist_ok=True)
pr=json.loads((E/'mamachari-provenance.json').read_text());info={a['id']:a for a in pr['assets']};p=M/'prop-placements.json';doc=json.loads(p.read_text());doc['models']=[m for m in doc['models']if m['id']not in info];doc['instances']=[m for m in doc['instances']if m['model']not in info];s=M/'prop-solids.json';sol=json.loads(s.read_text());sol=[v for v in sol if not v[6].startswith('Aki | CC0 mamachari')];nr=M/'architecture-removals.json';ex=json.loads(nr.read_text());nn=json.loads((M/'names.json').read_text());names=[x for x in nn if x.startswith(('Red mamachari ','Green mamachari '))];assert len(names)==36
if isinstance(ex.get('objectNames'),dict):ex['objectNames']['original-city-bicycles']=names
else:ex['objectNames']=list(dict.fromkeys(ex.get('objectNames',[])+names))
ex['removeSolids']=list(dict.fromkeys(ex.get('removeSolids',[])+['Green mamachari','Red mamachari']))
for id,x,y,z,label in [('mamachari-child',3.34,.0470,10.65,'Aki | CC0 mamachari with child seat, beside photo shop vitrine'),('mamachari-carrier',-3.15,.05215,-3.06,'Aki | CC0 mamachari with cargo basket, alongside ramen window')]:
 a=info[id];f=E/(id+'.glb');assert hashlib.sha256(f.read_bytes()).hexdigest()==a['adaptedSHA256'];shutil.copyfile(f,S/f.name);lo,hi=a['minMeters'],a['maxMeters'];assert .55<a['dimensionsMeters'][0]<.70 and 1.5<a['dimensionsMeters'][2]<1.9
 doc['models'].append(dict(id=id,url='district/'+f.name));doc['instances'].append(dict(model=id,position=[x,y,z],scale=1,yaw=math.pi,label=label))
 # Heading pi reverses both x and z. Preserve asymmetric front/rear accessories in actual solid centre.
 sol.append([round(x-(lo[0]+hi[0])/2,5),round(z-(lo[2]+hi[2])/2,5),round(hi[0]-lo[0],5),round(hi[2]-lo[2],5),round(hi[1]+y,5),round(lo[1]+y,5),label])
for path,v in [(p,doc),(nr,ex),(s,sol)]:path.write_text(json.dumps(v,ensure_ascii=False,indent=2))
shutil.copyfile(E/'mamachari-provenance.json',C/'mamachari-provenance.json');(C/'MAMACHARI-CREDITS.txt').write_text('Two Aki household bicycles: Town Parked Bicycle Kit by Free Game 3D Assets, CC0 1.0.\n'+pr['source']['sourcePage']+'\n'+pr['source']['licenseURL']+'\n'+pr['adaptations']+'\n')
print('Replaced 36 named parts and two collision envelopes. Original pump remains. Two non-overlapping measured source bicycle positions.')
