"""Pinned absolute official model URLs and SHA-256; preserve shipping data and verify when a reference lock exists."""
from pathlib import Path
import os,sys,argparse,subprocess,json,shutil,hashlib
from urllib.request import urlopen,Request
P=Path(__file__).resolve().parent
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(524288),b''):h.update(b)
 return h.hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('--baseline-work',type=Path,required=True);ap.add_argument('--work',type=Path,required=True);ap.add_argument('--cache',type=Path);ap.add_argument('--candidate-preview',action='store_true',help='Produce a new isolated artist revision without enforcing a previous revision’s shipping hashes. Never use for release verification.');ap.add_argument('--base',type=Path,help='Original compatible expanded native scenes directory with scene.bin.gz');ap.add_argument('--semantic',type=Path,help='Original Aki semantic names.json + ids.u16.gz');ap.add_argument('--mounted',type=Path,help='Current original authored Kitahashi mount (shop crates and market produce) for the geometry visibility checks');ap.add_argument('--tile-cache',type=Path,help='Optional untouched official Kyoto .b3dm cache, names kyoh_data_data77/79.b3dm');args=ap.parse_args();W=args.work.resolve();B=args.baseline_work.resolve();assert W!=P and not W.is_relative_to(P) and W!=B;assert (B/'modelio.py').is_file() and (B/'openhouse.py').is_file()
S=W/'source';S.mkdir(exist_ok=True,parents=True);O=W/'output';O.mkdir(exist_ok=True)
for p in sorted((P/'metadata').glob('*.json')):
 if p.stem in ['native-openings','pbr-source-lock']:continue
 j=json.loads(p.read_text());lic=j['license']
 if isinstance(lic,dict):
  assert lic['slug']=='by' and '/licenses/by/4.0/' in lic['url'] and j['source'].startswith('https://huggingface.co/datasets/allenai/objaverse/resolve/main/glbs/') and j['source_metadata_url']=='https://api.sketchfab.com/v3/models/'+j['id'] and j.get('author') and not any(s.lower()=='noai' for s in j.get('tags',[]))
 else:
  assert j['license']=='CC0 1.0 Universal' and j['source'].startswith('https://3d-api.freegameui.net/files/models/') and j['license_page']=='https://3d.freegameui.net/en/license'
 assert j['source_sha256'];dest=S/(p.stem+'.glb')
 if not dest.exists():
  cached=args.cache/dest.name if args.cache else None
  if cached and cached.exists():assert sha(cached)==j['source_sha256'];dest.symlink_to(cached.resolve())
  else:
   tmp=dest.with_suffix('.part')
   with urlopen(Request(j['source'],headers={'User-Agent':'Yomichi licensed storefront reproducibility/1.0'}),timeout=120)as a,tmp.open('wb')as b:shutil.copyfileobj(a,b)
   assert sha(tmp)==j['source_sha256'];tmp.replace(dest)
 assert dest.stat().st_size==j.get('bytes',j.get('source_bytes')) and sha(dest)==j['source_sha256']
for m in json.loads((P/'metadata/pbr-source-lock.json').read_text()):
 assert m['license']=='CC0-1.0' and m['url'].startswith('https://dl.polyhaven.org/file/ph-assets/Textures/')
 dest=S/m['file'];cached=args.cache/m['file'] if args.cache else None
 if not dest.exists():
  if cached and cached.exists():assert sha(cached)==m['sha256'];dest.symlink_to(cached.resolve())
  else:
   tmp=dest.with_suffix('.part')
   with urlopen(Request(m['url'],headers={'User-Agent':'Yomichi architectural material fetch/1.0'}),timeout=90)as a,tmp.open('wb')as b:shutil.copyfileobj(a,b)
   assert sha(tmp)==m['sha256'];tmp.replace(dest)
 assert sha(dest)==m['sha256']
env=dict(os.environ,YOMI_ARCH_SOURCE=str(B),AKI_RAW=str(S),AKI_OUT=str(O),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',MALLOC_ARENA_MAX='1')
subprocess.run([sys.executable,str(P/'authoring/verify-survey.py'),'--baseline-work',str(B),'--work',str(W/'survey-source')]+(['--tile-cache',str(args.tile_cache)]if args.tile_cache else []),check=True,env=env)
for k in ('komatsu','moriyama','tada','weaver','manifest'):subprocess.run([sys.executable,str(P/'authoring/north.py'),k],env=env,check=True)
if args.base and args.semantic and args.mounted:subprocess.run([sys.executable,str(P/'verification/geometry_probe.py'),'--pack',str(O),'--base',str(args.base),'--semantic',str(args.semantic),'--out',str(W/'geometry.json'),'--mounted',str(args.mounted)],env=env,check=True)
if (P/'reference-hashes.json').is_file() and not args.candidate_preview:
 r=json.loads((P/'reference-hashes.json').read_text());assert all(sha(O/k)==v for k,v in r.items());print('All shipping GLB/semantic/placement/removal hashes reproduce.')
print('Output',O)
