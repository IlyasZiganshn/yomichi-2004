"""Validate and seal exact website runtime, without redundant huge static ZIP.
Downloads page constructs a local verified ZIP from the public manifest.
Use fresh output root, and run real browser on exact resulting bytes before publish.
"""
from pathlib import Path
import sys,json,hashlib,subprocess
P=Path(__file__).resolve().parent;sys.path.insert(0,str(P.parent))
from seal_district import collect,sha
D,O=map(Path,sys.argv[1:]);D=D.resolve();O=O.resolve();assert D.is_dir() and not O.exists() and D!=O
files=collect(D);O.mkdir(parents=True)
for rel,data in files.items():
 f=O/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data)
subprocess.run([sys.executable,str(P/'stage.py'),str(O)],check=True)
allfiles=[f for f in O.rglob('*') if f.is_file()]
print(json.dumps({'manifestSHA256':sha(files['manifest.sha256.json']),'runtimeFiles':len(files),'runtimeBytes':sum(map(len,files.values())),'websiteFiles':len(allfiles),'websiteBytes':sum(f.stat().st_size for f in allfiles)},indent=2))
