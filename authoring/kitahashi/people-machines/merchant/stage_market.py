"""Stage 6 source meshes: 2 species replace the complete original (not extra layers).
Use AFTER staging architecture/nature, BEFORE assemble, GI, texture cook and QA.
Does not modify shared state outside the target source. Can safely run twice.
"""
from pathlib import Path
import sys,json,random,hashlib,math,shutil
R=Path(__file__).resolve().parent;E=R/'export';K=Path(sys.argv[1]).resolve();M=K/'manifests';r=json.loads((E/'market-provenance.json').read_text());ids={o['id']for o in r}
P=M/'prop-placements.json';doc=json.loads(P.read_text());doc['models']=[q for q in doc['models']if q['id']not in ids];doc['instances']=[q for q in doc['instances']if q['model']not in ids];A=K/'assets/district';A.mkdir(parents=True,exist_ok=True);C=K/'credits';C.mkdir(exist_ok=True)
for o in r:
 k=o['id'];src=E/'assets'/(k+'.glb');assert hashlib.sha256(src.read_bytes()).hexdigest()==o['adaptedSHA256'];shutil.copyfile(src,A/src.name);doc['models'].append({'id':k,'url':'district/'+src.name})
lst=[];rng=random.Random(20040808)
def add(k,pos,yaw,scale,owner):
 lst.append(dict(model=k,position=[round(float(a),6)for a in pos],yaw=round(yaw,5),scale=round(scale,5),label=owner))
# Identical wood rack and visible prices retained. Measured top heights .8945 and 1.0645.
# Slight variation and gaps as if a few specimens have already been selected.
for row in range(2):
 for tray in range(5):
  k='market-kosui'if tray%2==0 else'market-momo'
  for side in range(2):
   for i in range(4):
    if (row,tray,side,i) in ((0,0,1,2),(0,2,0,1),(1,1,1,0),(0,3,1,3)):continue
    x=-1.10+(tray-2)*.713+(i-1.5)*.146+(side-.5)*.035+rng.uniform(-.008,.008)
    z=-63.19-row*.37+(side-.5)*.144+rng.uniform(-.006,.006);s=rng.uniform(.90,1.09)
    add(k,[x,.89450+row*.17+.000244*s,z],rng.uniform(-math.pi,math.pi),s,('Komatsu | Kōsui pear' if k.endswith('kosui')else'Komatsu | Japanese peach')+f' {row+1}-{tray+1}-{side+1}-{i+1}')
for j,(x,z,yaw,scale)in enumerate([(-3.23,-67.96,.04,1),(-3.21,-68.06,-.11,.93),(-2.87,-68.011,.18,1.02),(-2.85,-68.12,.34,.88)]):
 add('market-goya',[x,.4401,z],yaw,scale,'Komatsu back counter | bitter melon '+str(j+1))
add('market-bento',[-4.74,.9801,-2.34],-.075,1.,'Kikuya | unagyu boxed lunch on the service board')
add('market-onigiri',[-4.73,.980222,-2.85],-1.49,1.,'Kikuya | two nori rice balls and one toasted rice ball')
# Direct factory top cap mounts beneath the canopy, outside the moving noren.
# At x−2.99 underside interpolates from 2.415 at x−2.76 to 2.4478 at x−4.2688.
under=2.415+(.23/1.5088)*.0328
add('market-lanterns',[-2.99,under-.359985,.54],.62,1.,'Kikuya | summer paper chōchin hung from the eave')
doc['instances']+=lst;P.write_text(json.dumps(doc,ensure_ascii=False,indent=2))
p=M/'architecture-removals.json';q=json.loads(p.read_text());ns=['Komatsu family fruit shop | '+s for s in ['seasonal green pears','seasonal green pears short fruit stem','summer peaches','summer peaches short fruit stem']]
known=json.loads((M/'names.json').read_text());assert all(n in known for n in ns)
if isinstance(q.get('objectNames'),dict):q['objectNames']['market-replaced']=ns
else:q['objectNames']=list(dict.fromkeys(q.get('objectNames',[])+ns))
p.write_text(json.dumps(q,ensure_ascii=False,indent=2))
for n in ['market-provenance.json','AKI-MARKET-CREDITS.txt']:shutil.copyfile(E/n,C/n)
print(len(lst),'actual food & lantern models placed; original pear/peach meshes and stems EXCLUDED from all passes; no duplicated products.')
