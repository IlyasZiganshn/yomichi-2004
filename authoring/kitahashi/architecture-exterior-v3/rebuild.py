"""Reproduce the five pre-GPU-cook GLBs from locked local/online sources.
Requires the baseline authoring directory created by arch-work/rebuild.py.
Never writes to the baseline output, repository assets or preferred source cache."""
from pathlib import Path
import argparse,sys,json,gzip,shutil,os,struct,hashlib,subprocess
from urllib.request import Request,urlopen
from urllib.parse import urlsplit
P=Path(__file__).resolve().parent;A=P/'authoring';D=P/'data'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rd(p):return json.loads(p.read_text())
def wr(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2))
def link(p,q):
 if q.exists():return
 q.parent.mkdir(exist_ok=True,parents=True);q.symlink_to(p.resolve(),target_is_directory=p.is_dir())
def opts():
 a=argparse.ArgumentParser();a.add_argument('--work',type=Path,required=True);a.add_argument('--baseline-work',type=Path,required=True,help='Reproducibility work dir of authoring baseline, not cooked GLBs');a.add_argument('--project',type=Path,required=True,help='Yomichi source checkout containing sources/scans');a.add_argument('--cache',type=Path,help='Optional checked original GLBs / plateau/*.b3dm, allowing offline rebuild');a.add_argument('--redownload-roads',action='store_true',help='Optionally re-derive shipped road polygons from the original MVT using system GDAL and network');a.add_argument('--gdal-python',default='/usr/bin/python3');return a.parse_args()
def run():
 a=opts();W=a.work.resolve();B=a.baseline_work.resolve();S=a.project.resolve();assert P!=W!=B and not W.is_relative_to(P);W.mkdir(parents=True,exist_ok=True);L=rd(D/'source.lock.json');C=W/'arch-dependencies';H=W/'horizon-work';C.mkdir(exist_ok=True);H.mkdir(exist_ok=True);cache=a.cache.resolve()if a.cache else None
 for n in ('modelio.py','adapt.py','openhouse.py','plateau_pack.py','plateau_extract.py','plateau-draco.cjs','survey_district.py','contact.py','package.json','package-lock.json'):
  assert (B/n).exists();shutil.copyfile(B/n,C/n)
 # Link original validated files / build tools but create separate dependency roots so generation writes only under --work.
 for n in ('metadata','node_modules'):link(B/n,C/n)
 for n in ('qa','ready','ready2','source','source/plateau','survey','horizon-work'):(C/n).mkdir(exist_ok=True,parents=True)
 for n in ('survey/picks','survey/ready'):link(B/n,C/n)
 for n in ('timber.glb','timber.json'):link(B/'source'/n,C/'source'/n)
 assert sha(C/'source/timber.glb')==L['woodwork']['source_sha256']
 for row in rd(P/'pack/source-materials.json'):
  f=S/'sources/scans'/(row['id']+'_'+row['channel']+'.jpg');assert f.is_file()and sha(f)==row['sha256'],f
 for n in ('selection.json','terrain.xyz-f32.gz'):shutil.copy2(D/n,H/n)
 (H/'source').mkdir(exist_ok=True)
 for n in ('road-lock.json','road-16-url.json'):shutil.copy2(D/n,H/'source'/n)
 env=dict(os.environ,YOMI_ARCH_SOURCE=str(C),YOMI_HORIZON_WORK=str(H),YOMI_EXTERIOR_OUT=str(H/'ready'),YOMICHI_SOURCE=str(S),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1');go=lambda cmd:subprocess.run([str(v)for v in cmd],check=True,env=env,cwd=C)
 def fetch(f,e,src=None):
  if not f.exists():
   for c in ([src] if src else [])+[B/'source'/f.name,B/'source/plateau'/f.name]:
    if c is not None and c.is_file():
     assert sha(c)==e['sha256'] and c.stat().st_size==e['bytes'],c;link(c,f);break
   else:
    assert urlsplit(e['uri']).scheme=='https';part=f.with_suffix('.download')
    with urlopen(Request(e['uri'],headers={'User-Agent':'Yomichi-reproducible-historical-city-rebuild'}),timeout=90)as inp,part.open('wb')as output:shutil.copyfileobj(inp,output)
    assert sha(part)==e['sha256']and part.stat().st_size==e['bytes'];part.replace(f)
  assert f.stat().st_size==e['bytes'] and sha(f)==e['sha256']
 for k in ['showa','genkan']:
  j=rd(D/(k+'.json'));e={'uri':j['source'],'sha256':j['source_sha256'],'bytes':j['source_bytes']};fetch(C/'source'/(k+'.glb'),e,cache/(k+'.glb')if cache else None);shutil.copy2(D/(k+'.json'),C/'source'/(k+'.json'))
 PP=C/'source/plateau';decode=[]
 for e in L['survey']:
  f=PP/(e['key']+'.b3dm');fetch(f,e,cache/'plateau'/f.name if cache else None);g=f.with_suffix('.glb');bx=f.read_bytes();_,_,ft,fb,bt,bb=struct.unpack_from('<6I',bx,4);g.write_bytes(bx[28+ft+fb+bt+bb:]);wr(PP/(e['key']+'-tile.json'),{'lat':e['lat'],'lon':e['lon'],'url':e['uri']});decode.append(g)
 go(['node',C/'plateau-draco.cjs',*decode]);go([sys.executable,C/'adapt.py','genkan'])
 if a.redownload_roads:
  go([a.gdal_python,A/'roads.py'])
  assert (H/'roads.json').read_bytes()==gzip.decompress((D/'roads.json.gz').read_bytes()),'road tile/change/order mismatch'
 else:
  assert sha(D/'roads.json.gz')==L['roads']['derived_sha256'];(H/'roads.json').write_bytes(gzip.decompress((D/'roads.json.gz').read_bytes()))
 assert sha(H/'terrain.xyz-f32.gz')==L['terrain']['sha256']
 go([sys.executable,A/'horizon.py']);go([sys.executable,A/'gate.py']);truth=rd(P/'reference-hashes.json');O=H/'ready';res={q.name:{'sha256':sha(q),'bytes':q.stat().st_size,'matches':q.name in truth and sha(q)==truth[q.name]['sha256']}for q in sorted((O/'architecture').glob('*.glb'))};wr(O/'reproduction.json',res);assert len(res)==5 and all(v['matches']for v in res.values()),res;print('Exact pre-cook reproduction 5/5. Output:',O)
if __name__=='__main__':run()
