from pathlib import Path
import json,hashlib,sys
D=Path('r22-south');BASE=Path('r21-curb')
sha=lambda b:hashlib.sha256(b).hexdigest()
def rec(p):b=p.read_bytes();return {'bytes':len(b),'sha256':sha(b)}
def dump(p,m):p.write_text(json.dumps(m,indent=2,ensure_ascii=False,sort_keys=True)+'\n')
# Profile-level sky/native identity unchanged, physical district inputs replaced exactly.
p=D/'available-lighting-profiles.json';d=json.loads(p.read_text())
for m in d['profiles']:
 mode=m['id'];r=json.load(open(Path('r22-bake')/(mode+'-installed.json')))
 m['districtGIInputDigest']=r['newPhysicalInputDigest'];m['districtGIReceiptSHA256']=r['originalInstallManifestSha'];m['districtContactSHA256']=r['contactAtlasSha'];m['districtR22Scope']='New physically connected 1245m² southern residential district, 93.82m graded paths, explicit visible parcel boundaries, 236 source-scouted four-bounce probe sites, physical contact transport, three direct-solar receiver regions day/evening. Existing native legacy noncontact fields retained.'
dump(p,d)
# canonical site maps: add all explicit new facade model-map files and credits.
sharedadd=[]
for f in (D/'imports/facade-model-maps').glob('*.jpg'):sharedadd.append(str(f.relative_to(D)))
sharedadd += ['imports/infra/'+x+'.glb.gz'for x in ['district-road','kitahashi-gate','arcade-entry','arcade-span']]
sharedadd += ['walk-support-r22.bin','walk-support-r22.mjs','fence-collision-r22.json','imports/infra/south-r22-street-links.glb.gz','imports/architecture/west-private-frontage.glb.gz','imports/architecture/residential-parcel-edges.glb.gz','imports/infra/kosen-concrete-curb-returns.glb.gz','imports/glass-registry.json','imports/architecture/north-rain-detail.glb.gz','imports/nature/nature-yamazakura-far-pruned-i6-combined.glb.gz','imports/visibility-index-r16.json.gz','imports/credits/R18-ROAD-PROVENANCE.json']
build='Yomichi 2004 R22 physical southern streets'
for mode in ['evening','night']:
 p=D/mode/'manifest.sha256.json';d=json.loads(p.read_text());d['build']=build;d['files']={str(f.relative_to(D/mode)):rec(f)for f in sorted((D/mode).rglob('*'))if f.is_file()and f!=p}
 x=d['sharedAssets']['canonicalSitePaths']
 for rel in sorted(set(sharedadd)|set(x)):x[rel]=rec(D/rel)
 dump(p,d)
p=D/'manifest.sha256.json';d=json.loads(p.read_text());d['build']=build;d['files']={str(f.relative_to(D)):rec(f)for f in sorted(D.rglob('*'))if f.is_file()and f!=p and '.git' not in f.parts}
for m in d['modes']:
 mode=m['id']
 if mode!='day':m['localManifestSHA256']=rec(D/mode/'manifest.sha256.json')['sha256']
dump(p,d)
for mode in ['','evening','night']:
 q=D/mode;p=q/'manifest.sha256.json';d=json.load(open(p));bad=[n for n,v in d['files'].items() if not(q/n).is_file()or rec(q/n)!=v]
 if mode:bad+=['shared:'+n for n,v in d['sharedAssets']['canonicalSitePaths'].items()if not(D/n).is_file()or rec(D/n)!=v]
 print(mode or 'day',len(d['files']),len(d.get('sharedAssets',{}).get('canonicalSitePaths',{})),len(bad),bad[:10]);assert not bad
# Actual delta with git blob SHA computed from exact bytes, not guessed from names.
r=[]
for f in sorted(D.rglob('*')):
 if not f.is_file():continue
 rel=f.relative_to(D);before=BASE/rel
 b=f.read_bytes()
 if not before.is_file()or sha(before.read_bytes())!=sha(b):
  git=hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest();r.append({'path':str(rel),'bytes':len(b),'sha256':sha(b),'gitBlobSHA1':git})
print('exact changed files',len(r),'bytes',sum(q['bytes']for q in r),'root',rec(D/'manifest.sha256.json'))
Path('r22-bake/release-delta.json').write_text(json.dumps(r,indent=2))
