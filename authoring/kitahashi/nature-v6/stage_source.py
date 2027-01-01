"""Copy independent authored nature package into a caller-selected NEW source tree; no automatic hook edits.
Root must explicitly place apply.py call after existing nature and architecture overlays, before native optical lock.
"""
from pathlib import Path
import sys,json,hashlib,shutil,tempfile,os
P=Path(__file__).resolve().parent;S=Path(sys.argv[1]).resolve();K=S/'authoring/kitahashi';assert K.is_dir() and S.name not in ['v5-source','v5-playable','v6-r2-geometry','v5-raw-recovered'];D=K/'nature-v6';assert D!=P
manifest=json.loads((P/'MANIFEST.sha256.json').read_text());files=manifest['files'];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for f,h in files.items():assert sha(P/f)==h,f
for f,h in files.items():
 src=P/f;dst=D/f
 if dst.exists()and sha(dst)==h:continue
 dst.parent.mkdir(parents=True,exist_ok=True);t=tempfile.NamedTemporaryFile(dir=dst.parent,prefix='.nature-source-',delete=False);t.close();shutil.copy2(src,t.name);os.replace(t.name,dst);assert sha(dst)==h
shutil.copy2(P/'MANIFEST.sha256.json',D/'MANIFEST.sha256.json')
print('staged',len(files),'exact nature source files at',D,'; add explicit apply.py hook before native geometry lock.')
