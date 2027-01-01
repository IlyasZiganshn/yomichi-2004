"""Refetch checked open source geometry, then reproduce the exact *pre-GPU-cook* GLBs in a private build directory."""
from pathlib import Path
import argparse,concurrent.futures,hashlib,json,shutil,os,subprocess,sys,struct
from urllib.request import Request,urlopen
from urllib.parse import urlsplit
P=Path(__file__).resolve().parent
def rd(p):return json.loads(p.read_text())
def wr(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2))
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as i:
  for chunk in iter(lambda:i.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()
def run():
 ap=argparse.ArgumentParser();ap.add_argument('--work',type=Path,required=True);ap.add_argument('--project',type=Path,required=True,help='Root of yomichi-2004 source / branch main');ap.add_argument('--cache',type=Path,help='Optional original GLBs + plateau/*.b3dm folder for offline builds');ap.add_argument('--npm-cache',type=Path);ap.add_argument('--dependencies',type=Path,help='Optional previously installed node_modules matching package-lock');a=ap.parse_args()
 W=a.work.resolve();src=a.project.resolve();assert W!=P and src!=W;W.mkdir(parents=True,exist_ok=True)
 for f in P.iterdir():
  if f.is_file() and f.suffix in ('.py','.c','.cjs','.json'):shutil.copy2(f,W/f.name)
 shutil.copytree(P/'metadata',W/'metadata',dirs_exist_ok=True)
 for n in ('source','source/plateau','ready','qa','ready2','survey','survey/picks','uncompressed-release','uncompressed-release/architecture'):(W/n).mkdir(parents=True,exist_ok=True)
 assert (src/'sources/r21-scene.json.gz').exists() and (src/'sources/scans/grey_roof_tiles_diff.jpg').exists(),'wrong source checkout'
 env=dict(os.environ,YOMICHI_SOURCE=str(src),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1');cmd=lambda *v:subprocess.run(list(map(str,v)),cwd=W,env=env,check=True)
 if a.dependencies:
  if not (W/'node_modules').exists():(W/'node_modules').symlink_to(a.dependencies.resolve(),target_is_directory=True)
 else:
  args=['npm','ci','--ignore-scripts','--no-audit','--no-fund'];cmd(*args,*(['--cache',a.npm_cache.resolve()]if a.npm_cache else []))
 L=rd(P/'upstream.lock.json');tasks=[]
 for e in L['objaverse']:tasks.append((e,W/'source'/(e['key']+'.glb'),(a.cache/(e['key']+'.glb')if a.cache else None)));shutil.copyfile(P/'metadata'/(e['key']+'.json'),W/'source'/(e['key']+'.json'))
 for e in L['survey_tiles']:tasks.append((e,W/'source/plateau'/(e['key']+'.b3dm'),(a.cache/'plateau'/(e['key']+'.b3dm')if a.cache else None)));shutil.copyfile(P/'metadata'/(e['key']+'-tile.json'),W/'source/plateau'/(e['key']+'-tile.json'))
 shutil.copyfile(P/'metadata/kyoh-meta.json',W/'source/plateau/kyoh-meta.json')
 def fetch(t):
  e,d,c=t
  if not d.exists():
   if c and c.is_file():
    if sha(c)!=e['sha256']:raise RuntimeError('cached file checksum mismatch: '+e['key'])
    d.symlink_to(c.resolve())
   else:
    if urlsplit(e['uri']).scheme!='https':raise ValueError('expected HTTPS')
    # Fetch only the declared redistribution-licensed immutable artifact; checksum rules out mutable upstream replacement.
    temp=d.with_suffix('.part')
    with urlopen(Request(e['uri'],headers={'User-Agent':'Yomichi-architecture-offline-rebuild/1.0'}),timeout=90)as f,temp.open('wb')as o:shutil.copyfileobj(f,o)
    if sha(temp)!=e['sha256']:raise RuntimeError('upstream file changed: '+e['uri'])
    temp.replace(d)
  if d.stat().st_size!=e['bytes'] or sha(d)!=e['sha256']:raise RuntimeError('invalid source data: '+d.name)
  if d.suffix=='.b3dm':
   b=d.read_bytes();assert b[:4]==b'b3dm';v,n,ft,fb,bt,bb=struct.unpack_from('<6I',b,4);d.with_suffix('.glb').write_bytes(b[28+ft+fb+bt+bb:])
 with concurrent.futures.ThreadPoolExecutor(3)as pool:list(pool.map(fetch,tasks))
 cmd(sys.executable,'adapt.py',*[e['key']for e in L['objaverse']]);cmd(sys.executable,'layout.py');cmd(sys.executable,'openhouse.py');cmd(sys.executable,'patch2.py')
 cmd('node','plateau-draco.cjs',*[str((W/'source/plateau'/(e['key']+'.glb')).relative_to(W)) for e in L['survey_tiles']]);cmd(sys.executable,'plateau_pack.py');cmd(sys.executable,'survey_district.py')
 # Gather stage2 architecture and survey geometry; no dependency on a generated game or signed-in service.
 O=W/'uncompressed-release';A=O/'architecture';S=W/'survey/ready';Q=W/'ready2';base=W/'ready'
 p=rd(Q/'placements.json');g=rd(Q/'geometry-changes.json');ss=rd(S/'placements.json');p['solids']=g['cut']+ss['solids'];p['extraWalk']=g['extraWalk'];p['models']+=ss['models'];p['instances']+=ss['instances'];sc=rd(S/'changes.json');wr(O/'architecture-placements.json',p);wr(O/'architecture-removals.json',{'objectNames':sorted(set(g['removeObjects']+sc['removeObjects'])),'removeSolids':sorted(set(g['removeCuts']+sc['removeSolids']))});wr(O/'architecture-actions.json',g['actions'])
 for e in p['models']:
  f=Path(e['url']).name;shutil.copy2(next(i for d in (S,Q,base)if(i:=d/f).exists()),A/f)
 orig=rd(base/'provenance.json');orig['models']=[x for x in orig['models']if x.get('adapted_file')!='chuo.glb']+[{'adapted_file':'chuo-open.glb',**rd(Q/'chuo-open.provenance.json')}]+rd(S/'provenance.json');wr(O/'ARCHITECTURE-provenance.json',orig);shutil.copy2(base/'materials.json',O/'ARCHITECTURE-materials.json');(O/'ARCHITECTURE-CREDITS.txt').write_text((base/'CREDITS.txt').read_text()+'\n'+(Q/'CREDITS-extra.txt').read_text()+'\n'+(S/'CREDITS.txt').read_text());truth=rd(P/'reference-hashes.json');result={f.name:{'sha256':sha(f),'matches_reference':sha(f)==truth.get(f.name,{}).get('sha256')}for f in A.glob('*.glb')};wr(O/'rebuild-verify.json',result);print('rebuild',sum(x['matches_reference'] for x in result.values()),'/',len(truth),flush=True)
 if len(result)!=len(truth)or not all(r['matches_reference']for r in result.values()):raise RuntimeError('Asset byte reproduction incomplete; inspect rebuild-verify.json, including dependency versions')
if __name__=='__main__':run()
