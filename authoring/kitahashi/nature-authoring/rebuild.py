"""python rebuild.py /path/to/original-5c-source /path/to/original-5c-playable"""
import subprocess as sp,sys
from pathlib import Path
P=Path(__file__).resolve().parent;S,R=map(Path,sys.argv[1:3]);(P/'out').mkdir(exist_ok=True)
def run(*args):sp.run(list(map(str,args)),check=True,cwd=P)
run(sys.executable,P/'fetch_originals.py');run('blender','-b','-t','4','-P',P/'adapt_meshes.py');run(sys.executable,P/'pack_runtime.py');run(sys.executable,P/'placements.py',S.resolve(),R.resolve());run(sys.executable,P/'district_gardens.py');run(sys.executable,P/'package_provenance.py')
