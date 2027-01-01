from pathlib import Path
import json,hashlib,sys
root=Path(sys.argv[1] if len(sys.argv)>1 else 'r16-final')
def rec(p):b=p.read_bytes();return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def write(p,d):p.write_text(json.dumps(d,indent=2,ensure_ascii=False,sort_keys=True)+'\n')
sharedadd=['district-edge.mjs','edge-light-coeff.mjs','edge-scene.bin.gz','edge-layout.json','kosen-static.mjs','kosen-static-mask.json','imports/visibility-index-r16.json.gz']
for folder in ['edge-materials','imports/facade-surfaces','imports/facade-model-maps']:
 sharedadd += [str(p.relative_to(root))for p in sorted((root/folder).glob('*')) if p.is_file()]
for folder in ['imports/architecture','imports/district']:
 sharedadd += [str(p.relative_to(root))for p in sorted((root/folder).glob('*-r16.glb.gz')) if p.is_file()]
sharedadd.append('imports/architecture/kosen-legacy-rebuild.glb.gz')
if root.name=='r16-b' or root.name.startswith('r17'):
 sharedadd += [str(f.relative_to(root)) for f in sorted((root/'imports/nature').glob('*-pruned-i*.glb.gz'))]
 sharedadd.append('imports/district/vending.glb.gz')
for mode in ['evening','night']:
 p=root/mode/'manifest.sha256.json';d=json.loads(p.read_text())
 d['build']=('Yomichi 2004 R16b quiet walk' if root.name=='r16-b' else 'Yomichi 2004 R17 physical light' if root.name.startswith('r17') else 'Yomichi 2004 R16 architecture')
 d['files']={str(f.relative_to(root/mode)):rec(f) for f in sorted((root/mode).rglob('*')) if f.is_file() and f!=p}
 for rel in sharedadd:d['sharedAssets']['canonicalSitePaths'][rel]=rec(root/rel)
 # Keep prior exact shared path references; all still present for rollback.
 for rel in d['sharedAssets']['canonicalSitePaths']:d['sharedAssets']['canonicalSitePaths'][rel]=rec(root/rel)
 write(p,d)
p=root/'manifest.sha256.json';d=json.loads(p.read_text());d['build']=('Yomichi 2004 R16b quiet walk' if root.name=='r16-b' else 'Yomichi 2004 R17 physical light' if root.name.startswith('r17') else 'Yomichi 2004 R16 architecture')
d['files']={str(f.relative_to(root)):rec(f) for f in sorted(root.rglob('*')) if f.is_file() and '.git' not in f.parts and f!=p and 'downloads' not in f.relative_to(root).parts}
# Preserve original manifest entries for deliverables that live under downloads (if any).
old=json.load(open('r16-base/manifest.sha256.json'))
for f,v in old['files'].items():
 if f.startswith('downloads/'):assert rec(root/f)==v;d['files'][f]=v
for m in d['modes']:
 if m['id']!='day':m['localManifestSHA256']=rec(root/m['id']/'manifest.sha256.json')['sha256']
write(p,d)
for mode in ['','evening','night']:
 r=root/mode;d=json.loads((r/'manifest.sha256.json').read_text());bad=[n for n,v in d['files'].items() if not (r/n).is_file() or rec(r/n)!=v]
 if mode:bad +=['shared:'+n for n,v in d['sharedAssets']['canonicalSitePaths'].items() if not (root/n).is_file() or rec(root/n)!=v]
 print(mode or 'day',len(d['files']),len(d.get('sharedAssets',{}).get('canonicalSitePaths',{})),len(bad),bad[:5]);assert not bad
print('root',rec(root/'manifest.sha256.json'))
