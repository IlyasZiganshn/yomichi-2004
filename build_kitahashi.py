"""Reproduce V6 physical-profile street from exact Aki5c base; never publish automatically.
Python/C++17/Node18+, etcpak==0.9.15, bash; exact source assets and receipts.
"""
from pathlib import Path
import argparse,os,subprocess,sys,shutil
R=Path(__file__).resolve().parent;K=R/'authoring/kitahashi';T=K/'transport-v6';L=K/'lighting-v6'
p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('dist',type=Path);p.add_argument('work',type=Path);p.add_argument('--threads',type=int,default=4,choices=range(1,5));p.add_argument('--mode',choices=['day','evening','night'],default='day');p.add_argument('--seal',type=Path);a=p.parse_args()
B,D,W=map(lambda x:x.resolve(),[a.base,a.dist,a.work]);assert not D.exists() and not W.exists();W.mkdir(parents=True)
env=os.environ|{'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','THREADS':str(a.threads)}
def run(s,*args):subprocess.run([sys.executable,str(s),*map(str,args)],check=True,env=env,cwd=R)
def sh(s,*args):subprocess.run(['bash',str(s),*map(str,args)],check=True,env=env,cwd=R)
raw=W/'authored';pre=W/'prepared';bake=W/'native';block=W/'texture-block-cache';cache=W/'seal-cache';mirror=W/'source-assets'
run(K/'hydrate_assets.py');run(K/'assemble.py',B,raw);run(K/'prepare_v6.py',raw,'--geometry-only','--work',W/'geometry-repair')
run(T/'raw_source_mirror.py',raw,mirror)
profile=L/a.mode
if a.mode!='day':
 # Separate emitter-aware native source overlay. Not a tint of the day bake.
 profile=W/'lighting-profile';run(L/'make_luminaires.py',raw,L/a.mode,profile)
 modeSource=W/'mode-source';modeSource.mkdir();shutil.copytree(R/'authoring',modeSource/'authoring',ignore=shutil.ignore_patterns('.git','__pycache__','*.pyc'));shutil.copytree(R/'native',modeSource/'native',ignore=shutil.ignore_patterns('__pycache__','*.pyc'));run(T/'apply_nee_overlay.py',R,modeSource)
else:modeSource=R
run(T/'prepare_v6.py',modeSource,raw,mirror,profile,pre)
sh(T/'bake_v6.sh',modeSource,pre/'authored',bake,pre/'charts')
sh(T/'bake_fine_walls.sh',modeSource,pre/'authored',bake)
sh(modeSource/'authoring/kitahashi/lighting-v6/finalize_v6.sh',pre,bake,profile,D,cache,block)
if a.seal:
 run(K/'seal_district.py',D,a.seal.resolve());run(K/'portable-web/stage.py',a.seal.resolve()/'pages')
print('Candidate staged. Test actual ordinary browser access, real full-map overlap and sustained play before publishing:',D)
