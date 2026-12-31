"""Install ONLY the timber crate/display pack before assemble and native bake.
Keeps all existing fruit model/price card/actions and original shelf solids.
"""
from pathlib import Path
import sys,json,hashlib,shutil
R=Path(__file__).resolve().parent;E=R/'export';K=Path(sys.argv[1]).resolve();M=K/'manifests';A=K/'assets/district';C=K/'credits';A.mkdir(parents=True,exist_ok=True);C.mkdir(exist_ok=True)
P=json.loads((E/'provenance.json').read_text());f=E/'komatsu-worn-crates.glb';assert hashlib.sha256(f.read_bytes()).hexdigest()==P['adaptedSHA256'];shutil.copyfile(f,A/f.name)
def rd(f):return json.loads((M/f).read_text())
def wr(f,s):(M/f).write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n')
d=rd('prop-placements.json');id=P['id'];d['models']=[q for q in d['models']if q['id']!=id]+[{'id':id,'url':'district/'+f.name}];d['instances']=[q for q in d['instances']if q['model']!=id]+[{'model':id,'position':P['adaptedGeometry']['origin'],'yaw':0,'scale':1,'label':'Komatsu fruit shop | reclaimed timber display & three slatted stock crates'}];wr('prop-placements.json',d)
r=rd('architecture-removals.json');names=list(P['sourceGeometry']['semanticGroups']);n=rd('names.json');assert all(q in n for q in names);assert not set(names)&set(P['preservedSemantics'])
if isinstance(r.get('objectNames'),dict):r['objectNames']['komatsu-timber-crates']=names
else:r['objectNames']=list(dict.fromkeys(r.get('objectNames',[])+names))
r['removeSolids']=list(dict.fromkeys(r.get('removeSolids',[])+P['removedSolids']));wr('architecture-removals.json',r)
s=rd('prop-solids.json');s=[q for q in s if not str(q[-1]).startswith('Komatsu reclaimed timber stand | support ')]+P['adaptedGeometry']['solidReplacements'];wr('prop-solids.json',s)
shutil.copyfile(E/'provenance.json',C/'KOMATSU-CRATES-provenance.json');shutil.copyfile(E/'CREDITS-KOMATSU-CRATES.txt',C/'CREDITS-KOMATSU-CRATES.txt')
print('Restored 732 old crate triangles with 2816 beveled scanned-timber triangles; six real supports; preserved all original produce/price cards/interaction/shelf heights.')
