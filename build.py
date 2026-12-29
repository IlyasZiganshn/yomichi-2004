"""Produce the browser distribution from the included editable scene and C++ transport; no network. Python 3.10+, C++17 compiler, NumPy, Pillow."""
from pathlib import Path
import os,subprocess,shutil,sys,gzip
root=Path(__file__).resolve().parent;os.chdir(root);B=root/'build';D=root/'.bake';D.mkdir(exist_ok=True);N=root/'native';P=sys.executable;threads=max(1,min(int(os.getenv('YOMI_THREADS','4')),32));run=lambda *a:subprocess.run([str(x)for x in a],check=True)
run(P,'tools/compile_scene.py')
run(os.getenv('CXX','c++'),'-std=c++17','-O3','-pthread',N/'transport.cpp','-o',D/'transport')
common=[D/'transport',B/'bake-input.f32',B/'optics.bin',N/'day-sky.bin']
run(common[0],'bake',*common[1:],D/'light.f32',96,4,threads)
run(P,'native/pack_reference.py',B,D/'refmaterials')
os.environ['YOMI_REFERENCE_MAPS']=str(D/'refmaterials')
run(common[0],'probes',*common[1:],D/'probes.f32',D/'light.f32',N/'probe-points.txt',128,64,8,threads)
run(P,'tools/pack_light.py',D,B)
run(P,'native/pack_probes.py',D/'probes.f32',N/'probe-points.txt',B)
shutil.copytree('src',B,dirs_exist_ok=True)
run(P,'native/patch_render.py','src/render.js',D/'render.js')
run(P,'native/patch_photographic.py',D/'render.js',B/'render.js')
for f in ['bake-input.f32','optics.bin','bake-input.f32.alpha.u8','bake-input.f32.alpha-uv.f32']:
 p=B/f
 if p.exists():p.replace(D/f)
print('Open http://127.0.0.1:8000/ after: python -m http.server --directory build 8000')
