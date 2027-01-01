"""Create a reversible candidate from a specific already-matched game build.
Never edit or publish the base. Renderer patch uses the exact HDR program and
camera pass ABI of sealed Aki3b and later compatible source.
"""
from pathlib import Path
import argparse,shutil,json,hashlib
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('out',type=Path);p.add_argument('--rail-dir',type=Path,default=HERE/'rolling');p.add_argument('--clearance',type=Path,default=HERE/'rolling/clearance-report.json');p.add_argument('--model-dir',type=Path,default=HERE/'rolling');a=p.parse_args()
B,O=a.base.resolve(),a.out.resolve()
geometry=json.loads((B/'world.json').read_text())['sourceSha']
report=json.loads((a.rail_dir/'rail-light-report.json').read_text());clearance=json.loads(a.clearance.read_text())
assert geometry==report['geometry']==clearance['sourceSha'],'Rail field/sweep must be rebuilt for different geometry'
assert clearance.get('mapping')=='all positions bitwise exact' and all(v['exact']==0 for v in clearance['objects'].values()),'Unverified or obstructed swept clearance'
assert clearance['modelSha256']==hashlib.sha256((a.model_dir/'yomichi-local-car.bin.gz').read_bytes()).hexdigest(),'The rolling mesh and swept clearance do not match'
for n in ['rail-field.bin.gz','rail-sun-volume.bin.gz']:assert report['hashes'][n]==hashlib.sha256((a.rail_dir/n).read_bytes()).hexdigest(),'Rail optical field manifest mismatch'
assert B!=O and not O.exists() and not str(O).startswith(str(B)+'/'),'Choose a NEW candidate directory'
shutil.copytree(B,O)
# Old manifest remains with the original package. This candidate is explicitly
# unsealed (engine/QA will seal after the visual and geometry gates).
if (O/'manifest.sha256.json').exists():(O/'manifest.sha256.json').unlink()
def replace(s,a,b):
 n=s.count(a);assert n==1,(a,n);return s.replace(a,b)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
for n in ['crossing.js','crossing-render.js','rail-pose.mjs','rail-light.mjs']:shutil.copy2(HERE/n,O/n)
(O/'rolling').mkdir(exist_ok=True)
for n in ['yomichi-local-car.bin.gz','yomichi-local-car.json']:shutil.copy2(a.model_dir/n,O/'rolling'/n)
for n in ['rail-field.bin.gz','rail-sun-volume.bin.gz','rail-light-report.json']:shutil.copy2(a.rail_dir/n,O/'rolling'/n)
shutil.copy2(a.clearance,O/'rolling/clearance-report.json')
shutil.copy2(HERE/'game-audio-next.js',O/'audio/game-audio.js')
for f in (HERE.parent/'assets').iterdir():shutil.copy2(f,O/'audio/assets'/f.name)
m=O/'main.js';s=m.read_text()
s="import {createCrossing} from './crossing.js';\n"+s
s=replace(s,'function collision(x,z){','const crossing=createCrossing({cfg:qa&&new URLSearchParams(location.search).has("crossingFixture")?{firstWait:[2,2]}:{}});C.crossing=crossing.snapshot();\nfunction collision(x,z){if(crossing.blocksMove(C,{x,z},.21))return true;')
if 'const ocularDt=last?Math.max(0,(t-last)/1000):0,dt=Math.min(.12,ocularDt);' in s:
 envClock='ocularDt'
else:
 s=replace(s,'const dt=Math.min(.12,last?(t-last)/1000:0);','const foregroundElapsed=last?Math.max(0,(t-last)/1000):0;const dt=Math.min(.12,foregroundElapsed);')
 envClock='foregroundElapsed'
s=replace(s,'last=t;C.pixelScale=autoScale;',f'last=t;C.crossing=crossing.step({envClock},C,playing);C.pixelScale=autoScale;')
s=replace(s,'if(qa)window.YomichiQA={state:', 'if(qa)window.YomichiQA={crossingState:()=>({x:C.x,z:C.z,playing,crossing:C.crossing}),state:')
s=replace(s,"clock:'14:30',rain:0,dt}","clock:'14:30',rain:0,dt,crossing:C.crossing}")
s=replace(s,"audio=await import('./audio/game-audio.js');","audio=await import('./audio/game-audio.js');audio.enableCrossingAudio?.(true);")
m.write_text(s)
r=O/'render.js';s=r.read_text()
s="import {createCrossingRenderer,dynamicShadowGLSL} from './crossing-render.js';\n"+s
s=replace(s,'+skyGLSL+planarGLSL+\u0060uniform highp sampler2DShadow sm;','+skyGLSL+planarGLSL+dynamicShadowGLSL+\u0060uniform highp sampler2DShadow sm;')
s=replace(s,'return field.r;','return field.r*crossingVisibility(P,N);')
s=replace(s,'return sum/9.;}','return sum/9.*crossingVisibility(P,N);}')
s=replace(s,'let sfDirty=true;',"""const moving=await createCrossingRenderer(g,{bytes,program,U,probeGLSL,skyGLSL,roughGLSL,optics,dielectric,SUN,WHITE,lm,sm:sh,sRes:Nres});let sfDirty=true;""")
s=replace(s,'sfDirty=false;}\nfunction drawView','sfDirty=false;}\nmoving.renderShadow(c.crossing);\nfunction drawView')
s=replace(s,'dielectric.bind(main);','dielectric.bind(main);moving.bindShadow(main);')
# drawView is called both in its true reflected camera and main camera. All
# depth and clipping remain native; no canvas/HUD/image compositing.
s=replace(s,'if(!passMirror)drawn=ct;','if(!passMirror)drawn=ct;moving.draw(c.crossing,vM,vP,clip);g.useProgram(main);g.bindVertexArray(va);')
s=replace(s,'contextLost:g.isContextLost(),glError:g.getError()','crossing:moving.diagnostics(),contextLost:g.isContextLost(),glError:g.getError()')
r.write_text(s)
idx=O/'index.html';s=idx.read_text();link='<a href="audio/assets/TRAIN-CREDITS.txt" target="_blank" rel="noopener">Источники переезда</a>'
# Avoid tying this patch to an exact unrelated menu label.
assert '</details>' in s
s=s.replace('</details>',link+'</details>',1);idx.write_text(s)
w=O/'world.json';j=json.loads(w.read_bytes());j['build']+=' · Curved railway candidate (unsealed)';w.write_text(json.dumps(j,ensure_ascii=False,separators=(',',':')))
# Add only derivative/explicit modelling credit. The track itself is existing.
with (O/'CREDITS.txt').open('a') as f:f.write('\nRolling stock and crossing mechanism: original project models. Real warning and train recordings: audio/assets/TRAIN-CREDITS.txt and JSON.\n')
print('Unsealed diagnostic candidate',O,{'base_world_sha':sha(B/'world.json'),'render_sha':sha(r),'audio_sha':sha(O/'audio/game-audio.js')})
