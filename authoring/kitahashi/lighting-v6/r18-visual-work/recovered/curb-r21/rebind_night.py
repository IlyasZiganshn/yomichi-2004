from pathlib import Path
import hashlib,gzip,json
D=Path('r21-curb/night');OLD=Path('r20-visual/night');sha=lambda b:hashlib.sha256(b).hexdigest()
files=['lighting-profile.json','sky-angular.bin.gz','sky-display.bin.gz','night-sky-cube.bin.gz','sky-radiance.json']
for f in files:assert sha((D/f).read_bytes())==sha((OLD/f).read_bytes()),f
p=D/'night-sky-cube.json';prior=sha(p.read_bytes());m=json.load(open(p));i=json.load(open(D/'imports/irradiance.json'));r=json.load(open('r21-bake/night-install.json'));q=json.load(open(D/'lighting-profile.json'))
assert i['inputDigest']==r['newPhysicalInputDigest'] and q['kind']=='night' and sha((D/'lighting-profile.json').read_bytes())==m['profileSHA256']
assert q['skyAngularSHA256']==m['sourceNativeSkyAngularSHA256'] and q['skyDisplaySHA256']==m['sourceOriginalDisplaySHA256'] and q['starInfo']['catalogueSHA256']==m['catalogueSHA256'] and q['starInfo']['visibleStars']==m['visibleStars']
b=(D/'night-sky-cube.bin.gz').read_bytes();assert sha(b)==m['sha256'] and sha(gzip.decompress(b))==m['rawSHA256']
old=m['inputDigest'];m.update(inputDigest=i['inputDigest'],canonicalGeometry=r['canonicalGeometry']);p.write_text(json.dumps(m,indent=2)+'\n');new=sha(p.read_bytes())
f=D/'night-sky-cube.mjs';s=f.read_text();assert 'night-sky-cube.json?v=r20physical' in s;s=s.replace('night-sky-cube.json?v=r20physical','night-sky-cube.json?v=r21curb').replace("get('imports/irradiance.json?v=r20physical')","get('imports/irradiance.json?v=r21curb')");f.write_text(s)
f=D/'optical-module.js';s=f.read_text();assert prior in s;s=s.replace(prior,new).replace('night-sky-cube.mjs?v=r20physical','night-sky-cube.mjs?v=r21curb');f.write_text(s)
for a,b,c in [('render.js','optical-module.js?v=r20physical','optical-module.js?v=r21curb'),('main.js','render.js?v=r20physical','render.js?v=r21curb'),('index.html','main.js?v=r20physical','main.js?v=r21curb')]:
 p=D/a;s=p.read_text();assert b in s;p.write_text(s.replace(b,c))
receipt={'retainedByteExact':files,'oldInputDigest':old,'newInputDigest':m['inputDigest'],'newDisplayMetadataSHA256':new,'canonicalGeometry':m['canonicalGeometry'],'physicalExplanation':'Verified unchanged display-only astronomical sky cube, not world-surface transport. Bind unchanged visible sky to actual newly measured night irradiance input after exact profile, catalogue and cube hash checks; no changes to sky radiance or cube.'}
Path('r21-bake/night-sky-rebind.json').write_text(json.dumps(receipt,indent=2));print(receipt)
