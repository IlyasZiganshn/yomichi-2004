"""Derive another lighting mode without re-tagging or re-charting geometry."""
from pathlib import Path
import argparse,json,shutil,sys,subprocess
from prepare_v6 import sha,PROFILE_FILES
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('prepared_day',type=Path);p.add_argument('profile',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
S,P,Q,O=[x.resolve()for x in [a.source,a.prepared_day,a.profile,a.out]];assert not O.exists()
receipt=json.loads((P/'asset-chain.json').read_text());D=P/'authored';shutil.copytree(D,O)
for name in PROFILE_FILES:shutil.copy2(Q/name,O/name)
for model,v in receipt['assets'].items():assert sha(O/'imports'/v['url'])==sha(P/'optical-assets'/v['url'])==v['opticalAssetSHA256']
N=S/'authoring/kitahashi/native';subprocess.run([sys.executable,str(N/'preflight_v6.py'),str(O),'--out',str(O.parent/(O.name+'-preflight.json'))],check=True)
print('Mode authoring created; exact same geometry/chart source, fresh physical profile. Native bake must use NEW output.')
