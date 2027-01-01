from pathlib import Path
import sys,shutil,hashlib,json
p=Path(__file__).resolve().parent;d=Path(sys.argv[1]).resolve()/'downloads';d.mkdir(exist_ok=True);k=d/'portable-kit';k.mkdir(exist_ok=True)
for n in ('index.html','zip-download.mjs'):shutil.copyfile(p/n,d/n)
helper=p.parents[2]/'portable';f={}
for n in ('start_yomichi.py','START.cmd','README-RU.txt'):
 b=(helper/n).read_bytes();(k/n).write_bytes(b);f[n]={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
(d/'launcher-manifest.json').write_text(json.dumps({'files':f},indent=2,sort_keys=True))
