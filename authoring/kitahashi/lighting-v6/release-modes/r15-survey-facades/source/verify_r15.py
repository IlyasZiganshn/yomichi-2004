import urllib.request,hashlib,pathlib,concurrent.futures,json,time,subprocess
root=pathlib.Path('r15')
paths=subprocess.check_output(['git','-C',str(root),'diff','--name-only','HEAD~3','HEAD'],text=True).splitlines()
def verify(p,query=False):
 b=(root/p).read_bytes();exp=hashlib.sha256(b).hexdigest()
 uri='https://ilyasziganshn.github.io/yomichi-2004/'+('' if p=='index.html' else p[:-10] if p in ('evening/index.html','night/index.html') else p)
 if query:uri+='?v=R15'
 try:
  with urllib.request.urlopen(urllib.request.Request(uri,headers={'Cache-Control':'no-cache','User-Agent':'Yomichi release verifier'}),timeout=30)as r:
   data=r.read();sha=hashlib.sha256(data).hexdigest();return {'path':p,'status':r.status,'match':sha==exp,'sha256':sha,'expected':exp,'bytes':len(data)}
 except Exception as e:return {'path':p,'match':False,'error':str(e)}
for k in range(10):
 # cheap canonical check before downloading new binaries during CDN propagation
 idx=verify('index.html')
 print('canonical index',k,idx,flush=True)
 if not idx['match']:time.sleep(15);continue
 with concurrent.futures.ThreadPoolExecutor(max_workers=8)as pool:rows=list(pool.map(verify,paths))
 print('all files',sum(r['match']for r in rows),len(rows),'mismatch',[r['path']for r in rows if not r['match']][:15],flush=True)
 if all(x['match']for x in rows):break
 time.sleep(15)
else:rows=locals().get('rows',[idx])
pathlib.Path('r15-live.json').write_text(json.dumps(rows,indent=2))
if len(rows)!=len(paths) or not all(x['match']for x in rows):raise SystemExit(1)
