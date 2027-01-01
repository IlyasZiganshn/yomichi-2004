"""Explicit authored physical solar profile, shared by all native phases.
No hidden env overrides. Missing file permitted for historical authored scenes,
not V6 production preflight. Wire YLP1 version1 8 LE f32.
"""
from pathlib import Path
import hashlib,json,struct,math
def sha(b):return hashlib.sha256(b).hexdigest()
def source_receipt(dist):
 p=Path(dist)/'lighting-profile.json'
 if not p.exists():return None
 raw=p.read_bytes();j=json.loads(raw);assert j['version']==1 and isinstance(j['kind'],str) and j['kind']
 d=j['solarDirection'];e=j['solarEoverPi'];r=j['solarDiskRadiusRad'];scale=j.get('radianceScale',1)
 assert len(d)==len(e)==3 and all(math.isfinite(x)for x in d+e+[r,scale])
 assert abs(sum(x*x for x in d)-1)<1e-4 and all(0<=x<=1e6 for x in e) and .0001<=r<=.05 and 1<=scale<=65536
 assert j['kind']!='night' or max(e)==0,'night preset cannot retain direct solar energy'
 D=Path(dist);assert sha((D/'sky-angular.bin.gz').read_bytes())==j['skyAngularSHA256']
 meta=json.loads((D/'sky-display.json').read_text());assert sha((D/meta['bin']).read_bytes())==j['skyDisplaySHA256']==meta['sha256']
 return {'sourceSHA256':sha(raw),'kind':j['kind'],'solarDirection':d,'solarEoverPi':e,'solarDiskRadiusRad':r,'radianceScale':scale,'skyAngularSHA256':j['skyAngularSHA256'],'skyDisplaySHA256':j['skyDisplaySHA256']}
def wire(q):return struct.pack('<2I8f',0x31504c59,1,*q['solarDirection'],*q['solarEoverPi'],q['solarDiskRadiusRad'],q['radianceScale'])
def pack(dist,out,hashed):
 p=Path(dist)/'lighting-profile.json';q=source_receipt(dist);f=Path(out)/'lighting-profile.bin'
 if not q:assert not f.exists(),'stale physical profile';return None
 hashed(p);b=wire(q);f.write_bytes(b);return dict(q,nativeWireSHA256=sha(b))
