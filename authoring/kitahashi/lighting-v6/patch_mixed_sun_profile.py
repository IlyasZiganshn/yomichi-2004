#!/usr/bin/env python3
"""Patch the authoritative V5 engine-next installer before building V6.
Only zero-sun (<-18°) exact profile may omit daylight visibility-range gate.
No change to dimensional/source/physical receipt checks.
"""
from pathlib import Path
import sys
src,dst=map(Path,sys.argv[1:3]);s=src.read_text();assert not dst.exists()
a="levels=np.unique(p[:,:,0][valid])\n if len(levels)<8 or levels[0]>120 or levels[-1]<248:raise ValueError('mixed solar field lacks a physical lit/shade/penumbra range '+str(k))"
b="""levels=np.unique(p[:,:,0][valid])
 profile_path=d/'lighting-profile.json';night_no_sun=False
 if profile_path.is_file():
  profile=json.loads(profile_path.read_text());rec=receipt.get('lightingProfile',{})
  night_no_sun=(profile.get('kind')=='night' and profile.get('version')==1 and max(profile['solarEoverPi'])==0 and profile['solarDirection'][1]<-0.3090169943749474 and rec.get('sourceSHA256')==sha256(profile_path.read_bytes()).hexdigest())
 if not night_no_sun and (len(levels)<8 or levels[0]>120 or levels[-1]<248):raise ValueError('mixed solar field lacks a physical lit/shade/penumbra range '+str(k))
 if night_no_sun:print('exact zero-sun astronomical night: geometric visibility retained, no lit/shade range claim')"""
assert s.count(a)==1;s=s.replace(a,b);dst.write_text(s)
