"""Only approved, documented open-licensed assets are refetched. No project files are modified."""
from pathlib import Path
import sys,hashlib,json,argparse,os,shutil,subprocess
from urllib.request import Request,urlopen
P=Path(__file__).resolve().parent
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as i:
  for b in iter(lambda:i.read(262144),b''):h.update(b)
 return h.hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('--work',type=Path,required=True);ap.add_argument('--baseline-work',type=Path,required=True);ap.add_argument('--cache',type=Path);a=ap.parse_args();W=a.work.resolve();B=a.baseline_work.resolve();assert not W.is_relative_to(P)and W!=B
S=W/'source';S.mkdir(exist_ok=True,parents=True);O=W/'output';O.mkdir(exist_ok=True);assert (B/'ready2/chuo-open.glb').is_file()
for f in sorted((P/'metadata').glob('*.json')):
 j=json.loads(f.read_text())
 if f.stem=='tatami':
  assert j['license']=='CC0';shutil.copy2(f,S/f.name)
  for ch in j['channels']:
   p=S/ch['file'];local=a.cache/ch['file']if a.cache else None
   if not p.exists():
    if local and local.is_file():
     assert sha(local)==ch['sha256'];p.symlink_to(local.resolve())
    else:
     assert ch['url'].startswith('https://');tmp=p.with_suffix('.part')
     with urlopen(Request(ch['url'],headers={'User-Agent':'Yomichi-rebuild Material fetch/1.0'}),timeout=90)as inp,tmp.open('wb')as out:shutil.copyfileobj(inp,out)
     assert sha(tmp)==ch['sha256'];tmp.replace(p)
   assert sha(p)==ch['sha256']
  continue
 art=f.stem=='summer-stream';n=f.stem+('.jpg' if art else '.glb');expected=j['sha256'if art else'source_sha256'];url=j['image'if art else'source'];p=S/n;local=a.cache/n if a.cache else None
 assert (j.get('isPublicDomain') and j.get('license')=='CC0')if art else (j['license']['slug'] in ('by','cc0'))
 if not p.exists():
  if local and local.is_file():
   assert sha(local)==expected;p.symlink_to(local.resolve())
  else:
   assert url.startswith('https://');tmp=p.with_suffix('.part')
   with urlopen(Request(url,headers={'User-Agent':'Yomichi public-license reproducibility/1.0'}),timeout=90)as inp,tmp.open('wb')as out:shutil.copyfileobj(inp,out)
   assert sha(tmp)==expected;tmp.replace(p)
 assert sha(p)==expected;shutil.copy2(f,S/f.name)
env=dict(os.environ,YOMI_ARCH_SOURCE=str(B),MERCHANT_RAW=str(S),MERCHANT_OUT=str(O),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1');subprocess.run([sys.executable,str(P/'authoring/build_room.py')],env=env,check=True);print('Output',O)
if (P/'reference-hashes.json').exists():
 d=json.loads((P/'reference-hashes.json').read_text());assert all(sha(O/f)==v for f,v in d.items());print('All shipping hashes reproduce.')
