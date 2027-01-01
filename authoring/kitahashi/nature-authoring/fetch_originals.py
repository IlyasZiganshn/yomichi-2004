"""Download exact licensed authoring inputs. Runtime never fetches upstream."""
import urllib.request as u,json,hashlib,os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
P=Path(__file__).resolve().parent;S=P/'source'
def fetch(row):
 p=S/row['path'];p.parent.mkdir(exist_ok=True,parents=True);h=lambda b:hashlib.sha256(b).hexdigest()
 if p.exists() and h(p.read_bytes())==row['sha256']:return
 b=u.urlopen(u.Request(row['url'],headers={'User-Agent':'Yomichi-2004 art preparation (licensed originals)'}),timeout=100).read()
 if len(b)!=row['bytes'] or h(b)!=row['sha256']:raise ValueError('Upstream file differs: '+row['path'])
 tmp=p.with_suffix('.partial');tmp.write_bytes(b);os.replace(tmp,p)
if __name__=='__main__':
 with ThreadPoolExecutor(max_workers=3)as ex:list(ex.map(fetch,json.loads((P/'source-lock.json').read_text())))
