"""Install corrected models only into isolated downstream V6 authoring assets; refuse mismatched source and V5 path."""
from pathlib import Path
import argparse,hashlib,json,os
P=argparse.ArgumentParser();P.add_argument('asset_root',type=Path);P.add_argument('--overlay',type=Path,default=Path(__file__).resolve().parent/'source-normal-patch');P.add_argument('--check-only',action='store_true');a=P.parse_args();root=a.asset_root.resolve();assert not any(i in ('v5-source','v5-playable')for i in root.parts),'Do not edit frozen V5';rows=json.load(open(a.overlay/'source-correction-receipt.json'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
plan=[]
for q in rows:
 dst=root/q['path'];src=a.overlay/q['path'];assert dst.is_file() and src.is_file()
 if sha(src)!=q['outputSha256']:raise ValueError('overlay invalid '+str(src))
 h=sha(dst)
 if h!=q['inputSha256'] and h!=q['outputSha256']:raise ValueError('input mismatch '+str(dst)+' '+h)
 if h!=q['outputSha256']:plan.append((src,dst,q['outputSha256']))
for src,dst,h in plan:
 print('PATCH',dst.relative_to(root),h)
 if not a.check_only:
  tmp=dst.with_suffix('.glb.qa-normal.tmp');tmp.write_bytes(src.read_bytes());assert sha(tmp)==h;os.replace(tmp,dst)
print('valid planned models',len(plan),'already installed',len(rows)-len(plan),'check-only',a.check_only)
