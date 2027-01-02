from pathlib import Path
import json,hashlib,shutil
R=Path('r34-final-candidate');B=Path('r29-refined-diagnostic');D=Path('surface-r34')
sha=lambda a:hashlib.sha256(a).hexdigest()
def rec(p):
 b=p.read_bytes();return {'bytes':len(b),'sha256':sha(b)}
def dump(p,j):
 if p.exists():p.unlink()
 p.write_text(json.dumps(j,indent=2,sort_keys=True,ensure_ascii=False)+'\n')
# Preserve old stable-chart assets as unchanged, unused direct links. Never overwrite R29.
for f in ['horizon-southwest-r29-chart.glb.gz','horizon-west-r29-chart.glb.gz']:
 p=R/'imports/architecture'/f
 if not p.exists():shutil.copyfile(B/'imports/architecture'/f,p)
f=R/'R34-SOURCE-DIAGNOSTIC.txt'
if f.exists():f.unlink()
for m in ['day','evening','night']:
 r=R/(''if m=='day'else m);p=r/'CREDITS.txt';s=p.read_text().replace('R30–R34 source improvements (draft):','R30–R34 source improvements:');s+='\nR34 physical transport: actual exact source geometry and scanned materials rerendered for all three modes. Day/evening adaptive exterior facade charts; nighttime fresh standard probe/contact field, new experimental facade atlas not accepted.\n';p.unlink();p.write_text(s)
build='Yomichi 2004 R34 natural timber, authentic shutter details, planted entrances and new exact physical transport'
for m in ['evening','night']:
 r=R/m;p=r/'manifest.sha256.json';j=json.load(open(p));j['build']=build;j['files']={str(f.relative_to(r)):rec(f)for f in sorted(r.rglob('*'))if f.is_file()and f!=p}
 shared=j['sharedAssets']['canonicalSitePaths'];parents={x for x in shared}
 # Nested modes share exact newly referenced root model files and source map paths. Keep existing assets indexed.
 placements=json.load(open(r/'imports/placements.json'))
 for q in placements['models']:
  u=q['url'].split('?')[0]
  if u.startswith('../../'):parents.add(u[6:])
 # All shared source raster maps are in canonical root, add R34 source additions to the manifest.
 parents.update(str(p.relative_to(R))for p in (R/'imports/facade-model-maps').glob('*')if p.is_file())
 j['sharedAssets']['canonicalSitePaths']={x:rec(R/x)for x in sorted(parents)};dump(p,j)
p=R/'manifest.sha256.json';j=json.load(open(p));j['build']=build;j['files']={str(f.relative_to(R)):rec(f)for f in sorted(R.rglob('*'))if f.is_file()and f!=p}
for m in j['modes']:
 if m['id']!='day':m['localManifestSHA256']=rec(R/m['id']/'manifest.sha256.json')['sha256']
dump(p,j)
for m in ['','evening','night']:
 r=R/m;j=json.load(open(r/'manifest.sha256.json'));assert all(rec(r/x)==q for x,q in j['files'].items())
 if m:assert all(rec(R/x)==q for x,q in j['sharedAssets']['canonicalSitePaths'].items())
 print(m or 'day',len(j['files']),len(j.get('sharedAssets',{}).get('canonicalSitePaths',{})),flush=True)
bp=(B/'manifest.sha256.json').read_bytes();assert sha(bp)=='109a40b1a0cdbfd1142d7c60e847cca7e8a2fadccc662d649109d94a6917c20d';old=json.loads(bp)['files'];old['manifest.sha256.json']={'sha256':sha(bp),'bytes':len(bp)};delta=[]
for f in sorted(R.rglob('*')):
 if not f.is_file():continue
 x=str(f.relative_to(R));a=f.read_bytes();q=old.get(x)
 if q is None or q['bytes']!=len(a)or q['sha256']!=sha(a):delta.append({'path':x,'bytes':len(a),'sha256':sha(a),'gitBlobSHA1':hashlib.sha1(('blob '+str(len(a))+'\0').encode()+a).hexdigest()})
assert all((R/x).is_file()for x in old)
dump(D/'R34-release-delta.json',delta);print('delta',len(delta),'root',sha((R/'manifest.sha256.json').read_bytes()))
