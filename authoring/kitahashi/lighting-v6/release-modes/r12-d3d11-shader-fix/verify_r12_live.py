import urllib.request,hashlib,time,json,pathlib,subprocess,concurrent.futures
root=pathlib.Path('r11');base='https://ilyasziganshn.github.io/yomichi-2004/'
paths=subprocess.check_output(['git','-C',str(root),'diff','--name-only'],text=True).splitlines()+subprocess.check_output(['git','-C',str(root),'ls-files','--others','--exclude-standard'],text=True).splitlines()
paths=sorted(set(paths))
magic=hashlib.sha256((root/'manifest.sha256.json').read_bytes()).hexdigest()
def check(path,query=''):
 try:
  actual=path if path else 'index.html'
  req=urllib.request.Request(base+path+query,headers={'Cache-Control':'no-cache','Accept-Encoding':'identity','User-Agent':'Yomichi-R12-release-check'})
  with urllib.request.urlopen(req,timeout=20) as r:
   h=hashlib.sha256(r.read()).hexdigest();expect=hashlib.sha256((root/actual).read_bytes()).hexdigest()
   return {'path':path or '/','status':r.status,'sha256':h,'ok':h==expect}
 except Exception as e:return {'path':path,'error':str(e),'ok':False}
for i in range(22):
 r=check('manifest.sha256.json','?r12='+magic[:12]);print(i,r,flush=True)
 if r['ok']:break
 time.sleep(7)
else:raise SystemExit(1)
with concurrent.futures.ThreadPoolExecutor(max_workers=8)as ex:rows=list(ex.map(lambda p:check(p,'?r12='+magic[:12]),paths))
canonical=check('')
print('EXACT',sum(r['ok']for r in rows),'/',len(rows),'canonical',canonical,flush=True)
print([r for r in rows if not r['ok']],flush=True)
pathlib.Path('r12-live.json').write_text(json.dumps({'files':rows,'canonical':canonical},indent=2))
if not all(r['ok']for r in rows) or not canonical['ok']:raise SystemExit(1)
