"""Optional next candidate, never edit the existing game.
Only exact verified Aki4 soup supports these canonical triangle IDs. For another
geometry build first regenerate the bitwise semantic mapping and pass it in.
"""
from pathlib import Path
import sys,shutil,json,re
R=Path(__file__).resolve().parent
B=Path(sys.argv[1]).resolve();O=Path(sys.argv[2]).resolve();M=Path(sys.argv[3]).resolve() if len(sys.argv)>3 else R.parent/'qa/aki4b-swept-with-pump.json'
assert not O.exists() and B!=O
doc=json.loads(M.read_text());world=json.loads((B/'world.json').read_text());assert world['sourceSha']==doc['source_bytes_sha256'] and doc['exact_semantic_mapping']
parts=doc['pumpVertices'];idx=[]
for key,ranges in parts.items():idx+=ranges
assert len(idx)==2 and sum(a[1]-a[0] for a in idx)==72,parts
idx.sort()
shutil.copytree(B,O);(O/'manifest.sha256.json').unlink(missing_ok=True)
shutil.copy2(R/'pump-repair.mjs',O/'pump-repair.mjs')
for p in (R/'assets').iterdir():shutil.copy2(p,O/'audio/assets'/p.name)
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
p=O/'main.js';s=p.read_text();s="import {createRepair} from './pump-repair.mjs';\n"+s
s=rep(s,'function focusAction()',"""const repair=createRepair({onEvent:e=>{if(/^repair-pump[0-3]$/.test(e.kind))audio?.triggerAudio?.(e.kind,e.pos);if(e.kind==='repair-complete')toast('Три хода насосом. Ручка вернулась на место.');}});C.repair=repair.snapshot();
function focusAction()""")
s=rep(s,"+(best.label);","+(best.label);") if "+(best.label);" in s else rep(s,"+best.label;}","+((best.placeId==='cycle-repair'&&best.action==='pump-tyre')?repair.snapshot().label:best.label);}")
s=rep(s,"let a=nearest,place=", "let a=nearest;if(a.placeId==='cycle-repair'&&a.action==='pump-tyre'){if(!repair.requestStroke(C,a,performance.now())&&repair.snapshot().complete)toast('Три хода уже сделаны. Можно идти дальше.');return;}let place=")
envClock='ocularDt' if 'const ocularDt=' in s else 'foregroundElapsed' if 'const foregroundElapsed=' in s else 'dt'
s=rep(s,"C.inside=inRoom();focusAction();",f"C.inside=inRoom();C.repair=repair.step({envClock},C,nearest,playing,performance.now());focusAction();")
if 'if(qa)window.YomichiQA={' in s:
 s=rep(s,'if(qa)window.YomichiQA={','if(qa)window.YomichiQA={repairState:()=>({x:C.x,z:C.z,yaw:C.yaw,...C.repair}),')
p.write_text(s)
p=O/'audio/game-audio.js';s=p.read_text()
s=rep(s,"let rootURL=new URL", "NAMES.push('repair-pump0','repair-pump1','repair-pump2','repair-pump3');\nlet rootURL=new URL")
s=rep(s,"if(kind==='vend'||kind==='vending-dispense')","if(/^repair-pump[0-3]$/.test(kind))return one(kind,pos,.84,world,1,1.4);\n if(kind==='vend'||kind==='vending-dispense')")
p.write_text(s)
p=O/'render.js';s=p.read_text();s=rep(s,"uniform mat4 mvp;uniform float time;", "uniform mat4 mvp;uniform float time;uniform float repairStroke;")
s=rep(s,"tri=gl_VertexID/3;",f"tri=gl_VertexID/3;if((tri>={idx[0][0]}&&tri<{idx[0][1]})||(tri>={idx[1][0]}&&tri<{idx[1][1]}))p.y+=repairStroke;")
s=rep(s,"g.uniform1f(U(depth,'time'),0);","g.uniform1f(U(depth,'time'),0);g.uniform1f(U(depth,'repairStroke'),c.repair?.offsetY||0);")
s=rep(s,"g.uniform1f(U(main,'time'),time);","g.uniform1f(U(main,'time'),time);g.uniform1f(U(main,'repairStroke'),c.repair?.offsetY||0);")
# Only update native depth when the model is being viewed and a coarse motion
# threshold meaningfully changes its silhouette. No whole-scene light rebake.
s=rep(s,"let sfDirty=true;", "let sfDirty=true,lastRepairShadow=0;")
s=rep(s,"if(sfDirty){g.bindFramebuffer", """if(Math.hypot(c.x+16.034,c.z+60.945)<6&&Math.abs((c.repair?.offsetY||0)-lastRepairShadow)>.095){lastRepairShadow=c.repair?.offsetY||0;sfDirty=true;}
if(sfDirty){g.bindFramebuffer""")
p.write_text(s)
p=O/'index.html';s=p.read_text().replace('</details>','<a href="audio/assets/REPAIR-CREDITS.txt" target="_blank" rel="noopener">Источники мастерской</a></details>',1);p.write_text(s)
# Static visual-only releases deliberately expose inspect-pump rather than
# promising motion before it exists. This patch activates the action only
# now, on the exact physical Moriyama stand with the verified moving mesh.
matches=[a for a in world.get('actions',[]) if a.get('placeId')=='cycle-repair']
assert len(matches)==1,'Expected precisely one physical repair stand'
stand=matches[0]
assert stand['action'] in ('inspect-pump','pump-tyre') and all(abs(a-b)<.003 for a,b in zip(stand['pos'],[-16.034,.76,-60.945])),'Repair stand does not match exact geometry'
stand['action']='pump-tyre';stand['label']='Подкачать велосипед'
stand['text']='Старый напольный насос стоит у рабочего велосипеда. Три хода ручки, затем можно идти дальше.'
w=O/'world.json';world['build']='Aki 5 · Квартал и местная линия';w.write_text(json.dumps(world,ensure_ascii=False,separators=(',',':')))
print('Built unsealed optional repair candidate; source SHA matched:',doc['source_bytes_sha256'])
