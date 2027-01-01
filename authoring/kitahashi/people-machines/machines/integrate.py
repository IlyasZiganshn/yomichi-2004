"""Post-assembly hook for actual rotating three-detent capsule mechanism and licensed red dispenser.
Use after the resident add-on (also works standalone). No external runtime resources."""
from pathlib import Path
import json,sys,gzip,shutil,hashlib,tempfile,struct
from split_crank import split
R=Path(__file__).resolve().parent;D=Path(sys.argv[1]).resolve()
def rep(s,a,b):
 if s.count(a)!=1:raise RuntimeError('Unexpected machine integration: '+a[:100]+' '+str(s.count(a)))
 return s.replace(a,b,1)
def write(p,s):
 if p.is_symlink():p.unlink()
 p.write_text(s)
mp=D/'imports/placements.json';m=json.loads(mp.read_text());row=next(p for p in m['models'] if p['id']=='ky-capsule');f=D/'imports'/row['url'];wire=f.read_bytes();compressed=wire.startswith(b'\x1f\x8b');raw=gzip.decompress(wire)if compressed else wire
facts=json.loads((R/'kinetic.json').read_text());adapted=(R/'capsule-rigged.glb').read_bytes();sha=lambda v:hashlib.sha256(v).hexdigest()
def gl(b):return json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
pre=gl(raw);cooked=any(x.get('extras',{}).get('yomichiRaster') for x in pre.get('images',[]))
if cooked:
 assert row['sourceSha256']==sha(raw) and row['decodedBytes']==len(raw) and row['transferBytes']==len(wire),'stale or corrupt cooked model'
 if 'rotaryRig' not in pre['asset']['extras']:
  assert row['adaptedSourceSha256']==facts['upstreamAdaptedSHA256']
  with tempfile.TemporaryDirectory()as temp:
   a=Path(temp)/'prior.glb';n=Path(temp)/'next.glb';a.write_bytes(raw);split(a,n);b=n.read_bytes()
  post=gl(b)
  for k in ('images','textures','samplers','nodes','extensionsRequired'):assert pre[k]==post[k],k
  assert post['asset']['extras']['rotaryRig']['jointTriangles']==402
 else:
  assert row['adaptedSourceSha256']==facts['riggedSHA256'];b=raw
else:
 assert sha(raw) in (facts['upstreamAdaptedSHA256'],facts['riggedSHA256']);b=adapted
if raw!=b:
 wire=gzip.compress(b,compresslevel=9,mtime=0)if compressed else b
 if f.is_symlink():f.unlink()
 f.write_bytes(wire)
if cooked or 'sourceSha256' in row:
 row.update(sourceSha256=sha(b),decodedBytes=len(b),transferBytes=len(wire),adaptedSourceSha256=sha(adapted))
 write(mp,json.dumps(m,ensure_ascii=False,separators=(',',':')))
shutil.copyfile(R/'street-machines.mjs',D/'street-machines.mjs');k=D/'imports/credits';k.mkdir(exist_ok=True)
facts.update(runtimeDecodedSHA256=sha(b),runtimeTransferSHA256=sha(wire),runtimeTransferBytes=len(wire));write(k/'capsule-kinetic.json',json.dumps(facts,ensure_ascii=False,indent=2))
q=k/'prop-provenance.json'
if q.exists():
 z=json.loads(q.read_text());o=next(v for v in z if v['id']=='ky-capsule');o.update(adaptedSHA256=sha(adapted),runtimeBytes=len(b),runtimeDecodedSHA256=sha(b));s=' The original crank geometry is partitioned at its axis and rotates on player input.'
 if s not in o['changes']:o['changes']+=s
 write(q,json.dumps(z,ensure_ascii=False,indent=2))
p=D/'imports-render.mjs';s=p.read_text()
if 'kitahashiCrankAngle' not in s:
 s=rep(s,'uniform mat4 vM;','uniform float kitahashiCrankAngle;uniform mat4 vM;')
 s=rep(s,'vec4 p=worldM*vec4(pos,1.);wp=p.xyz;wn=normalize(normM*nrm);','vec3 jP=pos,jN=nrm,jT=tan4.xyz;if(abs(kitahashiCrankAngle)>.00001){float c=cos(kitahashiCrankAngle),s=sin(kitahashiCrankAngle);mat2 r=mat2(c,s,-s,c);const vec2 pivot=vec2(-.0015,.3425)*8192.;jP.xy=pivot+r*(pos.xy-pivot);jN.xy=r*nrm.xy;jT.xy=r*tan4.xy;}vec4 p=worldM*vec4(jP,1.);wp=p.xyz;wn=normalize(normM*jN);')
 s=rep(s,'vec4(mat3(worldM)*tan4.xyz,tan4.w*pr.w)','vec4(mat3(worldM)*jT,tan4.w*pr.w)')
 s=rep(s,'function material(m,U,isDepth,hasTan){',"let crankAngle=0;function material(m,U,isDepth,hasTan){g.uniform1f(U('kitahashiCrankAngle'),m.label==='Kitahashi | physical rotary grip'?-crankAngle:0);")
 s=rep(s,'return {draw,bindShadow,stats:', 'return {crank:a=>{crankAngle=a},draw,bindShadow,stats:');write(p,s)
p=D/'render.js';s=p.read_text()
if 'imports.crank(c.crankAngle' not in s:s=rep(s,'moving.renderShadow(c.crossing);', 'imports.crank(c.crankAngle||0);moving.renderShadow(c.crossing);');write(p,s)
p=D/'main.js';s=p.read_text()
if 'import {createStreetMachines}' not in s:
 s="import {createStreetMachines} from './street-machines.mjs';\n"+s
 s=rep(s,'function focusAction(){',"const machines=createStreetMachines({play:(k,p)=>audio?.triggerAudio?.(k,p),notify:toast});\nfunction focusAction(){")
 if '...rend.world.actions,neighbour.action' in s:s=rep(s,'...rend.world.actions,neighbour.action','...rend.world.actions,neighbour.action,...machines.actions')
 else:s=rep(s,'for(let a of rend.world.actions){','for(let a of [...rend.world.actions,...machines.actions]){')
 s=rep(s,'if(!playing||!nearest)return;let a=nearest;', 'if(!playing||!nearest)return;let a=nearest;if(machines.use(a))return;')
 s=rep(s,'focusAction();audio?.updateAudio','machines.step(dt);C.crankAngle=machines.angle;focusAction();audio?.updateAudio')
 s=rep(s,'if(qa)window.YomichiQA={','if(qa)window.YomichiQA={streetMachines:machines.state,');write(p,s)
print('Street machines: grounded E actions, clockwise indexed crank, persistent fixed charm, existing drink inventory.')
