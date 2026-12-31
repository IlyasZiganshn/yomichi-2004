"""Reproduce V5 authored geometry and measured mixed-scene SH/legacy/direct fields.
No publication. Requires Python/C++17/Node18+, etcpak==0.9.15 and bash.
The optional transport-only fallback grouping requires its own real browser gate.
"""
from pathlib import Path
import argparse,os,subprocess,sys
R=Path(__file__).resolve().parent;K=R/'authoring/kitahashi';V=K/'engine-v5'
p=argparse.ArgumentParser();p.add_argument('base',type=Path,help='Exact verified Aki5c generated with build.py or old release');p.add_argument('dist',type=Path);p.add_argument('work',type=Path);p.add_argument('--threads',type=int,default=4);p.add_argument('--seal',type=Path);p.add_argument('--packed-fallback',action='store_true',help='Optional lossless transport optimization; actual two-path browser validation required');a=p.parse_args();B,D,W=map(lambda x:x.resolve(),[a.base,a.dist,a.work])
if D.exists() or W.exists():raise SystemExit('Choose fresh dist and work folders; existing copies are untouched')
W.mkdir(parents=True);env=os.environ|{'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','THREADS':str(max(1,a.threads))}
def run(s,*args):subprocess.run([sys.executable,str(s),*map(str,args)],check=True,env=env,cwd=R)
def sh(s,*args):subprocess.run(['bash',str(s),*map(str,args)],check=True,env=env,cwd=R)
raw=W/'authored';bake=W/'native-captures';block=W/'texture-block-cache';block.mkdir();cache=W/'seal-cache'
run(K/'hydrate_assets.py');run(K/'assemble.py',B,raw);run(K/'prepare_v5.py',raw)
sh(V/'bake-sh-recipe.sh',raw,bake)
sh(V/'finalize-sh-recipe.sh',raw,bake,K/'sky-measured',D,cache,block,'packed-fallback' if a.packed_fallback else 'keep-embedded')
if a.seal:
 run(K/'seal_district.py',D,a.seal.resolve());run(K/'portable-web/stage.py',a.seal.resolve()/'pages')
print('Build staged. Test actual ordinary access via python -m http.server --directory',D,'before publication.')
