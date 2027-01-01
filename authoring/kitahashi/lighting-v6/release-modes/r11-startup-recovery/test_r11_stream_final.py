from playwright.sync_api import sync_playwright
import threading,http.server,functools,json,time,math
from pathlib import Path
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
port=8774;h=http.server.ThreadingHTTPServer(('127.0.0.1',port),functools.partial(H,directory='r9'));threading.Thread(target=h.serve_forever,daemon=True).start()
out=Path('r11-qa');out.mkdir(exist_ok=True);result={};errs=[];bad=[];logs=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-gpu-sandbox'])
 for path,name in [('?qa=1&streamTest=1','etc'),('?qa=1&streamTest=1&forceFallback=1','fallback')]:
  q=b.new_page(viewport={'width':416,'height':234});q.on('pageerror',lambda e:errs.append(str(e)));q.on('response',lambda r:bad.append([r.status,r.url]) if r.status>=400 else None)
  q.on('console',lambda m:logs.append([m.type,m.text[:180]]) if m.type in ['warning','error'] else None)
  q.add_init_script("""(()=>{const get=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){let v=get.call(this,t,...a);if(t==='webgl2'&&this.id==='world'&&v){window.gl=v;window.ext=v.getExtension('WEBGL_lose_context')||window.ext;}return v;};window.docToken=Math.random()})();""")
  q.goto(f'http://127.0.0.1:{port}/'+path,wait_until='domcontentloaded')
  q.wait_for_function("window.YomichiQA&&document.querySelector('#status').textContent.includes('Можно идти.')",timeout=180000)
  def state():return q.evaluate("({token:window.docToken,href:location.href,state:YomichiQA.state()})")
  base=state();print(name,'BASE',json.dumps(base['state']['renderer']['imports']['textureStorage']),flush=True)
  q.screenshot(path=str(out/f'{name}-initial.png'))
  target=4 if name=='etc' else 1
  for i in range(30):
   a=state()['state']['renderer']['imports']['textureStorage'];print(name,'IDLE',i,a['detail'],flush=True)
   if a['detail']['uploads']>=target:break
   if a['detail']['failed']:raise RuntimeError(a)
   q.wait_for_timeout(1300)
  else:raise RuntimeError('no streaming while menu '+str(a))
  q.screenshot(path=str(out/f'{name}-detail.png'));q.locator('#start').click()
  q.keyboard.down('w');q.wait_for_timeout(1800);q.keyboard.up('w');q.wait_for_timeout(500)
  after=state();s=after['state'];di=math.hypot(s['x']-base['state']['x'],s['z']-base['state']['z']);d=s['renderer']['imports']['textureStorage'];print(name,'WALK',di,json.dumps(d),'gl',s['renderer']['glError'],flush=True)
  assert di>.01 and d['detail']['uploads']>=target and d['detail']['peakEstimate']<=d['detail']['budget'] and not d['detail']['failed'] and s['renderer']['glError']==0 and not s['renderer']['contextLost']
  q.screenshot(path=str(out/f'{name}-walking.png'));result[name]={'initial':base['state']['renderer']['imports']['textureStorage'],'actual':d,'distance':di}
  if name=='etc':
   q.evaluate("window.ext.loseContext()");q.wait_for_function("document.querySelector('#status')?.textContent.includes('потерял графический')",timeout=15000);q.evaluate("window.ext.restoreContext()")
   q.wait_for_function("document.querySelector('#status')?.textContent.includes('Можно идти.')&&!window.gl.isContextLost()",timeout=180000)
   restored=state();s=restored['state'];dist=math.hypot(s['x']-after['state']['x'],s['z']-after['state']['z']);budget=s['renderer']['imports']['textureStorage']['detail']['budget'];print('REAL RESTORE',dist,budget,restored['href'],flush=True)
   assert restored['token']==base['token'] and restored['href']==base['href'] and dist<.2 and budget==d['detail']['budget']//2
   q.locator('#start').click();q.keyboard.down('w');q.wait_for_timeout(1400);q.keyboard.up('w');q.wait_for_timeout(500)
   w=state()['state'];dist2=math.hypot(w['x']-s['x'],w['z']-s['z']);assert dist2>.01 and w['renderer']['glError']==0
   result['restore']={'sameDocument':True,'cameraDelta':dist,'continuedDistance':dist2,'newBudget':budget}
   q.screenshot(path=str(out/'etc-restored-walk.png'))
  q.close()
 b.close()
 result.update({'errors':errs,'httpErrors':bad,'console':logs});print('RESULT',json.dumps(result,ensure_ascii=False),flush=True)
 (out/'stream-final.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))
 assert not errs and not bad
