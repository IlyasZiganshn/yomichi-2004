"""Copy into independent release candidate; retain original GI source."""
from pathlib import Path
import hashlib,json,shutil,sys,re
src=Path(__file__).resolve().parent;dst=Path(sys.argv[1]).resolve()
r=json.load(open(src/'edge-index-receipt.json'))
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert H(dst/'edge-scene.bin.gz')==r['sourceGzipSHA256'],'GI source mismatch'
assert H(dst/'district-edge.mjs')==r['sourceModuleSHA256'],'renderer changed; review patch'
for n in ('edge-scene-indexed.bin.gz','district-edge.mjs','edge-index-receipt.json'):
 shutil.copy2(src/n,dst/n)
for mode in ('','evening','night'):
 p=dst/mode/'render.js';s=p.read_text();s2,n=re.subn(r'district-edge\.mjs\?v=[^\x27\x22]+', 'district-edge.mjs?v=edge18-indexed',s)
 assert n==1,(p,n);p.write_text(s2)
assert H(dst/'edge-scene.bin.gz')==r['sourceGzipSHA256']
assert H(dst/'edge-scene-indexed.bin.gz')==r['indexedGzipSHA256']
assert H(dst/'district-edge.mjs')==r['runtimeModuleSHA256']
print('Indexed edge candidate installed; original GI source exact. Rebuild manifests and verify live.')
