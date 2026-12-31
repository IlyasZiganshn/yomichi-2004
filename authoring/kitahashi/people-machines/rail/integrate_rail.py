"""After sealing, install only moving source signal apparatus. Refuses missing pre-bake stage.
Existing train vertices, axle positions, gate timing/collision and player controls are untouched.
"""
from pathlib import Path
import sys,shutil,json,hashlib
R=Path(__file__).resolve().parent;D=Path(sys.argv[1]).resolve();E=R/'export';pr=json.loads((E/'rail-infrastructure-provenance.json').read_text());ids={x['id']for x in json.loads((D/'imports/placements.json').read_text())['models']};assert {'rail-mast','rail-gearbox'}<=ids,'must stage static model before optical bake'
for a in pr['kinematic']:
 f=E/(a['id']+'.bin.gz');assert hashlib.sha256(f.read_bytes()).hexdigest()==a['sha256'];shutil.copy2(f,D/'rolling'/f.name)
p=D/'crossing-render.js';s=p.read_text()
def rep(s,a,b):
 if s.count(a)!=1:raise ValueError('Missing railway authored hook: '+a[:110])
 return s.replace(a,b,1)
if 'source-equipment-v1'not in s:
 s=rep(s,'a=apparatus(),objects=Object.fromEntries(Object.entries(a).map(([k,v])=>[k,mesh(v)]))',"""objects=Object.fromEntries(await Promise.all(Object.entries({arm:'moving-arm',lensLeft:'lens-left',lensRight:'lens-right',arrowLeft:'arrow-left',arrowRight:'arrow-right'}).map(async([k,v])=>[k,mesh(await bytes('rolling/rail-source-'+v+'.bin.gz'))]))) /* source-equipment-v1 */""")
 s=rep(s,"if(lightType==3&&signalOn==1)L+=vec3(4.4,.09,.028);","if(lightType==3&&signalOn==1)L+=vec3(4.4,.09,.028);if(lightType==4&&signalOn==1)L+=vec3(3.2,.81,.10);")
 s=rep(s,"let C=[...O];instances.push({obj:objects.cabinet,O:C,heading,mode:0,kind:'cabinet'});","/* Source motor and its footing are static GI/shadow casters; only real cranks rotate. */")
 i=s.index("  for(let i=0;i<2;i++){let P=s.lamps[i],h=i===0?1:-1;");j=s.index("  let T=s.train;",i)
 off={o['id'].removeprefix('rail-source-'):o['originMeters']for o in pr['kinematic']if o['id']!='rail-source-moving-arm'}
 const=json.dumps(off,separators=(',',':'))
 s=s[:i]+"""
  for(let i=0;i<2;i++){const h=i===0?1:-1,c=.9286646356,t=.3709204694,base=i===0?[-4.06,0,-27.31]:[4.16,0,-32.50];
   for(let j=0;j<2;j++){const k=j===0?'left':'right',sk=j===0?'Left':'Right';
    for(let sig of ['lens','arrow']){const p=sourceOptics[sig+'-'+k],obj=objects[sig+sk],z=p[2]+(sig==='arrow'?.003:0),O=[base[0]+h*(p[0]*c+z*t),p[1],base[2]+h*(-p[0]*t+z*c)];
     const sign=sig==='lens'?s.lights[j]:(s.pulse>=0&&((s.train.heading*h>0)===(j===1)));
     instances.push({obj,O,axis:[h*c,-h*t],heading:h,mode:0,kind:sig==='lens'?'lens':'direction-indicator',signalOn:sign?1:0});}}
  }
"""+s[j:]
 s=rep(s,"function createInstances(s){","const sourceOptics=Object.freeze("+const+");function createInstances(s){")
 s=rep(s,"pass==='shadow'&&i.kind==='lens'","pass==='shadow'&&(i.kind==='lens'||i.kind==='direction-indicator')")
 a=s.index("function apparatus(){");b=s.index("export async function createCrossingRenderer(",a);s=s[:a]+s[b:]
 s=rep(s,"diagnostics:()=>({...st})","diagnostics:()=>({...st,sourceEquipment:{fixedMasts:2,fixedDriveBoxes:4,workingArms:4,warningLenses:4,directionArrows:4}})")
 # Gate event audio remains on existing clock; align its lamp origin with actual mast.
 p.write_text(s)
p=D/'crossing.js';s=p.read_text()
if 'source-equipment-lamps' not in s:
 s=rep(s,"lampPositions:[[-3.5,2.21,-27.741],[3.6,2.21,-32.079]]","lampPositions:[[-4.01067,2.48,-27.18649],[4.11067,2.48,-32.62351]] /* source-equipment-lamps */");p.write_text(s)
print('Actual CC0 moving arm/four source optics attached to existing gate clock; old car/rail settings unchanged.')
