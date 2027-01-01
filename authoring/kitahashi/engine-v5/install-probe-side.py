#!/usr/bin/env python3
from pathlib import Path
import argparse,shutil,hashlib
q=argparse.ArgumentParser();q.add_argument('stage',type=Path);q.add_argument('--check-only',action='store_true');a=q.parse_args();d=a.stage.resolve();v=Path(__file__).resolve().parents[3]/'native'/'rough-ibl.mjs';p=d/'render.js';s=p.read_text();old='yRoughLight(p,N,V,nv,r,F0)';new='yRoughLightSide(p,N,dot(n,V)<0.?-normalize(n):normalize(n),V,nv,r,F0)';assert (s.count(old),s.count(new))in {(1,0),(0,1)},'Native rough shader hook drift';assert 'vec3 roomSide=P+G*.012;'in v.read_text()and 'vec3 roomSide=P+N*.012;'not in v.read_text();assert 'yLatlong(reflect(-V,N))'in v.read_text()
if not a.check_only:
 if old in s:p.write_text(s.replace(old,new))
 shutil.copy2(v,d/'rough-ibl.mjs')
print('Verified geometric normal room-side selector; original ray direction and interpolation unchanged',hashlib.sha256(v.read_bytes()).hexdigest())
