from pathlib import Path
import json,hashlib,sys,urllib.request,urllib.parse,concurrent.futures,time
R=Path(sys.argv[1]);out=Path(sys.argv[2]);changed=Path(sys.argv[3]);files=[q.strip() for q in changed.read_text().splitlines() if q.strip()]
base="https://ilyasziganshn.github.io/yomichi-2004/"
def verify(path):
 a=(R/path).read_bytes();h=hashlib.sha256(a).hexdigest();u=base+urllib.parse.quote(path,safe='/')
 for n in range(3):
  try:
   req=urllib.request.Request(u,headers={'User-Agent':'Yomichi-release-byte-verifier/1.0','Cache-Control':'no-cache','Pragma':'no-cache','Accept-Encoding':'identity'})
   with urllib.request.urlopen(req,timeout=45) as r:
    b=r.read();rh=hashlib.sha256(b).hexdigest()
    if r.status==200 and len(b)==len(a) and h==rh:return {'path':path,'status':r.status,'bytes':len(b),'sha256':rh,'verified':True}
    msg=f'http {r.status} {len(b)} {rh} (expected {len(a)} {h})'
  except Exception as e:msg=repr(e)
  time.sleep(1+n)
 return {'path':path,'verified':False,'error':msg,'expectedSha':h}
start=time.monotonic()
with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:rows=list(pool.map(verify,files))
data={'site':base,'checked':len(rows),'verified':sum(x['verified'] for x in rows),'seconds':time.monotonic()-start,'rows':rows}
out.write_text(json.dumps(data,indent=2));print({k:v for k,v in data.items() if k!='rows'});print([x for x in rows if not x['verified']]);assert all(x['verified'] for x in rows)
