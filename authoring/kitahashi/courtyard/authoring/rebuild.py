"""Run on a production authoring workstation: Python 3 with NumPy/SciPy/Pillow/Matplotlib, Blender 4.3.2 CLI, C++17 and Noto Sans CJK. Exact geometry masks supplied; optional resurvey uses measure.py."""
from pathlib import Path
import json,sys,subprocess,os
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
P=Path(__file__).resolve().parent;O=P/'out';O.mkdir(exist_ok=True);(O/'assets/courtyard').mkdir(parents=True,exist_ok=True);(O/'QA').mkdir(exist_ok=True);(P/'working').mkdir(exist_ok=True);os.chdir(P);import layout
env={**os.environ,'OPENBLAS_NUM_THREADS':'1'}
def run(*args):subprocess.run(list(map(str,args)),check=True,env=env)
run(sys.executable,'fetch.py');im=np.asarray(Image.open(P/'collision-mask.png').convert('L'));np.save('clearance.npy',distance_transform_edt(1-im/255)/80)
used=['bamboo-screen','bamboo-lattice','stone-basin','slatted-bench','pergola','street-board'];run('blender','-b','-t','1','-P','adapt.py','--',*used);run(sys.executable,'pack.py',*used);run(sys.executable,'surfaces.py');run(sys.executable,'fuji_scan.py');run(sys.executable,'fuji_canopy.py');run(sys.executable,'ivy_prepare.py');(O/'courtyard.json').write_text(json.dumps(layout.build(),ensure_ascii=False,indent=2));run(sys.executable,'structure.py')
