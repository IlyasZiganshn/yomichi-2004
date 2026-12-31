"""Build exact authored GLB mirror using original assets or verified contact overrides."""
from pathlib import Path
import json,hashlib,sys,shutil
K=Path(__file__).resolve().parent.parent
R,O=map(Path,sys.argv[1:]);R=R/'imports';assert not O.exists();O.mkdir(parents=True)
A=K/'assets';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
P=json.loads((K/'props-contact-v6/contact-proof.json').read_text())
changed={a['outputRel']:a['outputSHA256'] for a in P['assets']}
receipt={}
for m in json.loads((R/'placements.json').read_text())['models']:
 u=m['url'];f=R/u;g=A/u;h=sha(f);kind='source'
 if not g.is_file() or sha(g)!=h:
  assert changed.get(u)==h,('unexplained source divergence',u,h)
  g=K/'props-contact-v6/export'/u;kind='contact-pack'
  assert sha(g)==h
 dst=O/u;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(g,dst);assert sha(dst)==h
 receipt[m['id']]={'url':u,'sha256':h,'lineage':kind}
(O/'source-mirror.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('Exact source mirror',len(receipt),'models;',sum(x['lineage']=='contact-pack' for x in receipt.values()),'validated props override files.')
