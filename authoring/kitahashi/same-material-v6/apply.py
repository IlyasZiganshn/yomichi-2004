"""Apply explicitly sealed supplemental source GLB contact corrections.
No instance/world/interaction mutation. Prior source/props pack remains intact."""
from pathlib import Path
import hashlib,json,sys,shutil
P=Path(__file__).resolve().parent;D=Path(sys.argv[1]).resolve()/'imports';M=P/'receipt.json'
if not M.exists():print('No supplemental post-contact model override');sys.exit(0)
r=json.loads(M.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
doc=json.loads((D/'placements.json').read_text());models={m['id']:m for m in doc['models']}
for q in r['assets']:
 u=q['path'];assert models[q['model']]['url']==u;old=D/u;new=P/'export'/u
 assert sha(old)==q['sourceSHA256'] and sha(new)==q['outputSHA256'] and new.stat().st_size==q['bytes'],q
 shutil.copy2(new,old)
 assert sha(old)==q['outputSHA256']
print('Exact supplemental source contact assets',len(r['assets']))
