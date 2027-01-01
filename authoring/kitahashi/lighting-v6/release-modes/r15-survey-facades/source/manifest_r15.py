from pathlib import Path
import json,hashlib,subprocess
root=Path('r15')
def receipt(p):b=p.read_bytes();return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def write(p,d):p.write_text(json.dumps(d,indent=2,ensure_ascii=False,sort_keys=True)+'\n')
sharedadd=['district-edge.mjs','edge-light-coeff.mjs','edge-scene.bin.gz','edge-layout.json','imports/texture-pages/index.json','imports/texture-pages/facade-priority-r14.bin.gz']
sharedadd += [str(p.relative_to(root))for p in sorted((root/'imports/facade-surfaces').glob('*')) if p.is_file()]
sharedadd += [str(p.relative_to(root)) for p in sorted((root/'imports/facade-model-maps').glob('*')) if p.is_file()]
sharedadd += [str(p.relative_to(root)) for p in sorted((root/'imports/architecture').glob('*-r15.glb.gz')) if p.is_file()]
for mode in ['evening','night']:
 p=root/mode/'manifest.sha256.json';d=json.loads(p.read_text())
 for f in sorted((root/mode).rglob('*')):
  if f.is_file() and f!=p:
   rel=str(f.relative_to(root/mode));d['files'][rel]=receipt(f)
 for rel in sharedadd:d['sharedAssets']['canonicalSitePaths'][rel]=receipt(root/rel)
 d['sharedAssets']['textureStorage']='../../imports/texture-pages/index.json?v=r14'
 write(p,d)
p=root/'manifest.sha256.json';d=json.loads(p.read_text())
for f in sorted(root.rglob('*')):
 if f.is_file() and '.git' not in f.parts and f!=p and 'downloads' not in f.relative_to(root).parts:d['files'][str(f.relative_to(root))]=receipt(f)
for m in d['modes']:
 if m['id']!='day':m['localManifestSHA256']=receipt(root/m['id']/'manifest.sha256.json')['sha256']
write(p,d)
for mode in ['','evening','night']:
 r=root/mode;d=json.loads((r/'manifest.sha256.json').read_text());bad=[n for n,v in d['files'].items() if not (r/n).is_file() or receipt(r/n)!=v]
 if mode:bad +=['shared:'+n for n,v in d['sharedAssets']['canonicalSitePaths'].items() if not (root/n).is_file() or receipt(root/n)!=v]
 print(mode or 'day',len(d['files']),len(d.get('sharedAssets',{}).get('canonicalSitePaths',{})),len(bad),bad[:5]);assert not bad
print('root',receipt(root/'manifest.sha256.json'))
