from pathlib import Path
import json,hashlib
D=Path('r29-equivalence-source');base=Path('r28-architecture');P=Path('surface-r29')
sha=lambda b:hashlib.sha256(b).hexdigest()
def rec(p):b=p.read_bytes();return {'bytes':len(b),'sha256':sha(b)}
def dump(p,m):p.write_text(json.dumps(m,indent=2,ensure_ascii=False,sort_keys=True)+'\n')
proof={}
for mode in ['day','evening','night']:
 p=P/('R29-'+mode.upper()+'-INSTALL-PROOF.json');q=json.load(open(p));assert q['acceptedCharts']==31 and q['sourcePhysicalArraysExact'] and q['legacyBytesRetainedExact'];proof[mode]=q
build='Yomichi 2004 R29 source-exact spatial facade diffuse irradiance'
p=D/'available-lighting-profiles.json';d=json.load(open(p))
for m in d['profiles']:
 mode=m['id'];q=proof[mode];rd=D/('' if mode=='day' else mode)
 m['districtContactSHA256']=rec(rd/'imports/contact-atlas.json')['sha256'];m['districtR29Scope']='31 physically traced exterior charts, 136239 independent receivers per mode, previous contact atlas retained exactly. Geometry and optical sources unchanged; no global exposure adjustment.';m['districtR29ChartReceiptSHA256']=rec(P/('R29-'+mode.upper()+'-INSTALL-PROOF.json'))['sha256']
dump(p,d)
(D/'R29-EQUIVALENCE-ONLY.txt').unlink(missing_ok=True)
sharedadd=['imports/architecture/horizon-west-r29-chart.glb.gz','imports/architecture/horizon-southwest-r29-chart.glb.gz']
for mode in ['evening','night']:
 p=D/mode/'manifest.sha256.json';d=json.load(open(p));d['build']=build;d['files']={str(f.relative_to(D/mode)):rec(f)for f in sorted((D/mode).rglob('*'))if f.is_file()and f!=p}
 x=d['sharedAssets']['canonicalSitePaths']
 for rel in sorted(set(sharedadd)|set(x)):x[rel]=rec(D/rel)
 dump(p,d)
p=D/'manifest.sha256.json';d=json.load(open(p));d['build']=build;d['files']={str(f.relative_to(D)):rec(f)for f in sorted(D.rglob('*'))if f.is_file()and f!=p and '.git' not in f.parts}
for m in d['modes']:
 mode=m['id']
 if mode!='day':m['localManifestSHA256']=rec(D/mode/'manifest.sha256.json')['sha256']
dump(p,d)
for mode in ['','evening','night']:
 q=D/mode;p=q/'manifest.sha256.json';d=json.load(open(p));bad=[n for n,v in d['files'].items() if not(q/n).is_file()or rec(q/n)!=v]
 if mode:bad+=['shared:'+n for n,v in d['sharedAssets']['canonicalSitePaths'].items()if not(D/n).is_file()or rec(D/n)!=v]
 print(mode or 'day',len(d['files']),len(d.get('sharedAssets',{}).get('canonicalSitePaths',{})),len(bad),bad[:10]);assert not bad
bp=(base/'manifest.sha256.json').read_bytes();assert sha(bp)=='c68311722f52071e17f7c0166302d2252428b943228376ab318fa36c790809b8'
old=json.loads(bp)['files'];old['manifest.sha256.json']={'sha256':sha(bp),'bytes':len(bp)}
r=[]
for f in sorted(D.rglob('*')):
 if not f.is_file() or '.git' in f.parts:continue
 rel=str(f.relative_to(D));b=f.read_bytes();q=old.get(rel)
 if q is None or len(b)!=q['bytes'] or sha(b)!=q['sha256']:r.append({'path':rel,'bytes':len(b),'sha256':sha(b),'gitBlobSHA1':hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()})
assert all((D/rel).is_file()for rel in old)
print('exact changed files',len(r),'bytes',sum(q['bytes']for q in r),'root',rec(D/'manifest.sha256.json'));(P/'release-delta.json').write_text(json.dumps(r,indent=2))
