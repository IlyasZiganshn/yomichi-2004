import urllib.request, hashlib, time, json, pathlib, concurrent.futures
base='https://ilyasziganshn.github.io/yomichi-2004/'
root=pathlib.Path('r9');magic=hashlib.sha256((root/'manifest.sha256.json').read_bytes()).hexdigest()
def verify(p,query):
 try:
  req=urllib.request.Request(base+p+query,headers={'Cache-Control':'no-cache','Accept-Encoding':'identity','User-Agent':'Yomichi-R10-release-check'})
  with urllib.request.urlopen(req,timeout=18) as r:
   h=hashlib.sha256(r.read()).hexdigest()
   return [p,r.status,h,h==hashlib.sha256((root/p).read_bytes()).hexdigest()]
 except Exception as e:return [p,str(e),None,False]
for j in range(15):
 r=verify('manifest.sha256.json','?r11='+magic[:12]);print(j,r,flush=True)
 if r[-1]:break
 time.sleep(8)
else:raise SystemExit(1)
files=['index.html','manifest.sha256.json','main.js','render.js','gpu-surfaces.mjs','gpu-budget.mjs','detail-cache.mjs','imports-render.mjs','imports-gltf.mjs','lighting-selector.mjs']
paths=[m+p for m in ['','evening/','night/'] for p in files]
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:rows=list(ex.map(lambda p:verify(p,'?r11='+magic[:12]),paths))
print('EXACT',sum(r[-1]for r in rows),'/',len(rows),flush=True);print([r for r in rows if not r[-1]],flush=True)
pathlib.Path('r11-live.json').write_text(json.dumps(rows,indent=2))
if not all(r[-1]for r in rows):raise SystemExit(1)
