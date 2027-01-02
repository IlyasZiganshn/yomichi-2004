from pathlib import Path
import json,hashlib,gzip
r=Path('r34-final-candidate/night');d=Path('surface-r34');sha=lambda b:hashlib.sha256(b).hexdigest()
def write(p,b):
 if isinstance(b,str):b=b.encode()
 p.unlink();p.write_bytes(b)
f=r/'night-sky-cube.json';old=f.read_bytes();m=json.loads(old);p=json.load(open(r/'lighting-profile.json'));i=json.load(open(r/'imports/irradiance.json'));cap=json.load(open('r34-bake/physical-proof-night/capture-input.json'))
assert m['profileSHA256']==sha((r/'lighting-profile.json').read_bytes())
for k,t in [('sourceNativeSkyAngularSHA256','skyAngularSHA256'),('sourceOriginalDisplaySHA256','skyDisplaySHA256'),('localTime','localTime'),('radianceScale','radianceScale')]:assert m[k]==p[t]
assert m['catalogueSHA256']==p['starInfo']['catalogueSHA256'] and m['visibleStars']==p['starInfo']['visibleStars']
z=(r/m['bin']).read_bytes();assert sha(z)==m['sha256']and sha(gzip.decompress(z))==m['rawSHA256'];assert i['inputDigest']==cap['inputDigest']
m.update(inputDigest=i['inputDigest'],canonicalGeometry=cap['canonicalGeometry']);new=(json.dumps(m,separators=(',',':'),ensure_ascii=False)+'\n').encode();write(f,new)
q=r/'optical-module.js';s=q.read_text();assert s.count(sha(old))==1;s=s.replace(sha(old),sha(new)).replace('night-sky-cube.mjs?v=r28phys','night-sky-cube.mjs?v=r34physical');write(q,s)
q=r/'night-sky-cube.mjs';s=q.read_text().replace('night-sky-cube.json?v=r28phys','night-sky-cube.json?v=r34physical').replace('imports/irradiance.json?v=r28phys','imports/irradiance.json?v=r34physical');write(q,s)
q=r/'render.js';s=q.read_text().replace('optical-module.js?v=r28phys','optical-module.js?v=r34physical');write(q,s)
receipt={'scope':'Display cube optical metadata rebind to exact freshly computed R34 night physical input. Angular/display/profile/stars and entire cube payload byte-exact; no validation bypass or new artificial sky.','oldMetadataSHA256':sha(old),'newMetadataSHA256':sha(new),'newInputDigest':i['inputDigest'],'newCanonicalGeometry':cap['canonicalGeometry'],'unchangedSkyCubeSHA256':sha(z),'unchangedProfileSHA256':m['profileSHA256']}
(d/'R34-NIGHT-SKY-REBIND.json').write_text(json.dumps(receipt,indent=2));print(receipt)
