"""Dry run by default. Explicit target candidate only; never publish."""
import argparse,json,gzip,hashlib,shutil,struct
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('destination',type=Path);p.add_argument('--apply',action='store_true');args=p.parse_args()
D=args.destination.resolve();O=Path(__file__).resolve().parent/'out'
def sha(x):return hashlib.sha256(x).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
def glb(p):
 a=gzip.decompress(p.read_bytes());L=struct.unpack_from('<I',a,12)[0];return a,json.loads(a[20:20+L])
assert D.is_dir() and D.name not in ('r17-light','r18-edge-candidate','r17-archive','r16-b','r16-final'), 'use separate candidate copy'
r=json.load(open(O/'receipt.json'));raw,j=glb(O/'district-road.glb.gz');assert sha(raw)==r['rawSHA256'];assert sha((O/'district-road.glb.gz').read_bytes())==r['gzipSHA256']
dest=D/'imports/infra/district-road.glb.gz';assert sha(dest.read_bytes()) in [r['inputGzipSHA256'],r['gzipSHA256']]
for q in r['maps'].values():
 f=O/'maps'/q['file'];assert sha(f.read_bytes())==f.stem
for im in j['images']:
 uri=im.get('uri')
 if not uri:continue
 p=(dest.parent/uri).resolve();p.relative_to(D);f=im.get('extras',{}).get('yomichiFallback')
 if f:
  z=p.read_bytes();assert sha(z)==f['groupSha256'] and sha(z[f['offset']:f['offset']+f['packedBytes']])==f['sha256']
 else:
  s=O/'maps'/p.name;assert sha(s.read_bytes())==im['extras']['yomichiRaster']['id']==p.stem
docs={}
for mode in ['','evening','night']:
 p=D/mode/'imports/placements.json';doc=json.load(open(p));old=doc['instances'];m=next(x for x in doc['models'] if x['id']=='district-road');assert m['sourceSha256'] in ['a7b1326eb292cf0741d91f6d55aa70547b59c5dab94aabfa4274325604c43ff7',r['rawSHA256']];assert not any(k['modelId']=='district-road' for k in json.load(open(D/mode/'imports/contact-atlas.json'))['entries'])
 print(mode or 'day',m['sourceSha256'],'->',r['rawSHA256'])
 m.update(url=('../../imports/' if mode else '')+'infra/district-road.glb.gz?v=r18-road',sourceSha256=r['rawSHA256'],adaptedSourceSha256=r['rawSHA256'],decodedBytes=len(raw),transferBytes=r['gzipBytes']);m.pop('embeddedFallbackSourceSha256',None)
 assert doc['instances']==old;docs[p]=doc
if args.apply:
 shutil.copyfile(O/'district-road.glb.gz',dest);M=D/'imports/facade-model-maps';M.mkdir(exist_ok=True)
 for q in r['maps'].values():
  f=O/'maps'/q['file'];z=M/f.name
  if z.exists():assert sha(z.read_bytes())==z.stem
  else:shutil.copyfile(f,z)
 for p,d in docs.items():dump(p,d)
 Q=D/'imports/credits';Q.mkdir(exist_ok=True);shutil.copyfile(O/'R18-ROAD-PROVENANCE.json',Q/'R18-ROAD-PROVENANCE.json')
 credit='R18 road material refinement: aged asphalt_04 and asphalt_02 reuse attributed native CC0 scans; brushed_concrete_2 (Dimitrios Savva / Dario Barresi, https://polyhaven.com/a/brushed_concrete_2) and gravel_concrete_04 (Dimitrios Savva, https://polyhaven.com/a/gravel_concrete_04) are Poly Haven CC0 full physical substrate scans. Exact inputs/output hashes and transformations: canonical imports/credits/R18-ROAD-PROVENANCE.json.'
 for mode in ['','evening','night']:
  p=D/mode/'CREDITS.txt';text=p.read_text()
  if credit not in text:p.write_text(text.rstrip()+'\n\n'+credit+'\n')
 print('Local candidate files installed; physical day/evening/night transport + manifests still REQUIRED.')
else:print('DRY RUN: no files changed; --apply requires independently staged target.')
