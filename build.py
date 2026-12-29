"""Reproduce the released gameplay payload, offline. Independent of the old Site or archived runtime."""
from pathlib import Path
import os,subprocess,sys,shutil,json
root=Path(__file__).resolve().parent;os.chdir(root);N=root/'native';B=root/'build';D=root/'.bake';D.mkdir(exist_ok=True)
P=sys.executable;run=lambda *a:subprocess.run([str(x)for x in a],check=True)
run(P,'tools/compile_scene.py')
run(os.getenv('CXX','c++'),'-std=c++17','-O3','-pthread',N/'transport.cpp','-o',N/'transport')
sha=json.loads((B/'world.json').read_text())['sourceSha']
run(P,N/'author_court.py',B,D,sha,'--district','--jobs',min(12,max(1,int(os.getenv('YOMI_THREADS','4')))))
run(P,'tools/pack_light.py',D,B);shutil.copytree(D/'packed',B,dirs_exist_ok=True);shutil.copytree('src',B,dirs_exist_ok=True)
run(P,N/'patch_render.py','src/render.js',D/'r.js');run(P,N/'patch_photographic.py',D/'r.js',B/'render.js')
run(P,N/'patch_ground.py',B/'render.js',B/'render.js');run(P,N/'patch_ibl.py',B/'render.js',B/'render.js')
run(P,N/'eye'/'patch.py',B)
run(P,N/'surface'/'build.py',B,D,D/'surface');shutil.copyfile(D/'surface'/'surface-field.bin.gz',B/'surface-field.bin.gz');run(P,N/'surface'/'patch.py',B)
run(P,N/'rail-optics/author.py',B,D,D/'rail')
T=root/'authoring/train';run(P,T/'qa/curved-clearance.py',root,D/'clearance.json')
for f in ['bake-input.f32','optics.bin','bake-input.f32.alpha.u8','bake-input.f32.alpha-uv.f32']:
 p=B/f
 if p.exists():p.replace(D/f)
# Distinct base/intermediate directories keep editable inputs untouched. Rebuilds may replace only generated staging under .bake.
for q in ['static-stage','train-stage','final-stage','ordered-stage']:
 tmp=D/q
 if tmp.exists():shutil.rmtree(tmp)
B.rename(D/'static-stage')
run(P,T/'curved/patch_curved.py',D/'static-stage',D/'train-stage','--rail-dir',D/'rail','--clearance',D/'clearance.json','--model-dir',T/'curved/rolling')
run(P,T/'repair/patch_repair.py',D/'train-stage',D/'final-stage',D/'clearance.json')
run(P,root/'authoring/visibility/patch_static.py',D/'final-stage',D/'ordered-stage','--exact-order')
(D/'ordered-stage').rename(B)
print('Open http://127.0.0.1:8000/ after python -m http.server --bind 127.0.0.1 --directory build 8000')
