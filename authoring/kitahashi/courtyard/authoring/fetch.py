"""Rebuild only: fetch the exact CC0/CC-BY upstream sources and verify hashes. Runtime never calls upstream."""
from pathlib import Path
import hashlib,json,urllib.request,concurrent.futures,os
P=Path(__file__).resolve().parent;S=P/'source'
def run(a):
 f=S/a['path'];f.parent.mkdir(parents=True,exist_ok=True)
 def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
 if f.exists() and f.stat().st_size==a['bytes'] and sha(f)==a['sha256']:return
 tmp=f.with_suffix('.download')
 with urllib.request.urlopen(urllib.request.Request(a['url'],headers={'User-Agent':'Yomichi open license source verification'}),timeout=120)as r,tmp.open('wb')as o:
  while q:=r.read(1048576):o.write(q)
 assert tmp.stat().st_size==a['bytes'] and sha(tmp)==a['sha256'],a['path'];os.replace(tmp,f)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(max_workers=3)as e:list(e.map(run,json.loads((P/'source-lock.json').read_text())))
