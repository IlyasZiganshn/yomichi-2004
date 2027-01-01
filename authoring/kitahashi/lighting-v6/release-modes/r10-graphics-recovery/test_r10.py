from playwright.sync_api import sync_playwright
from pathlib import Path
import time,json,sys
url='http://127.0.0.1:8766/'
out=Path('r10-qa');out.mkdir(exist_ok=True)
import threading, http.server, functools
server=http.server.ThreadingHTTPServer(("127.0.0.1",8766),functools.partial(http.server.SimpleHTTPRequestHandler,directory="r9"));threading.Thread(target=server.serve_forever,daemon=True).start()
results=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-gpu-sandbox'])
 ctx=b.new_context(viewport={'width':640,'height':360})
 page=ctx.new_page();err=[];net=[];console=[]
 page.on('pageerror',lambda e:err.append(str(e)))
 page.on('requestfailed',lambda r:net.append((r.url,r.failure)))
 page.on('console',lambda m:console.append((m.type,m.text[:240])) if m.type in ['error','warning'] else None)
 # capture REAL browser context for test only; actual app loaded normally
 page.add_init_script("""(() => {const get=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(type,...args){const v=get.call(this,type,...args);if(type==='webgl2'&&this.id==='world'&&v)window.testGL=v;return v;}})();""")
 def ready(stage,timeout=180000):
  page.wait_for_function("document.querySelector('#status')?.textContent.includes('Можно идти.') && !document.querySelector('#start').disabled",timeout=timeout)
  info=page.evaluate("({url:location.href,status:document.querySelector('#status').textContent,canvas:[document.querySelector('#world').width,document.querySelector('#world').height],lost:window.testGL.isContextLost(),glerr:window.testGL.getError(),qa:window.YomichiQA?.state()})")
  print(stage,json.dumps({k:v for k,v in info.items() if k!='qa'},ensure_ascii=False),flush=True)
  if info['lost'] or info['glerr']!=0:raise RuntimeError(info)
  page.screenshot(path=str(out/(stage+'-menu.png')))
  page.locator('#start').click()
  page.wait_for_function("document.querySelector('#cover').hidden && !document.querySelector('#hud').hidden",timeout=30000)
  # no forced pose; ordinary keyboard and screenshot
  page.keyboard.down('w');page.wait_for_timeout(1200);page.keyboard.up('w');page.wait_for_timeout(500)
  page.screenshot(path=str(out/(stage+'-walk.png')))
  if info['qa']:
   end=page.evaluate('window.YomichiQA.state()');d=((end['x']-info['qa']['x'])**2+(end['z']-info['qa']['z'])**2)**.5
   diag=end['renderer'];info.update(distance=d,models=diag['imports']['models'],tris=diag['imports']['totalTriangles'],texture=diag['imports']['textureStorage'])
   assert d>.01 and diag['imports']['models']==139 and not diag['contextLost'] and diag['glError']==0,(d,diag)
   print(stage,'walk',d,info['texture'],flush=True)
  results.append(info)
 # ordinary day and exact state; qa query used only for state read
 page.goto(url+'?qa=1',wait_until='domcontentloaded',timeout=30000);ready('normal-day')
 # Force genuine context loss in actual walk and require visible enabled recovery.
 page.evaluate("window.testGL.getExtension('WEBGL_lose_context').loseContext()")
 page.wait_for_function("!document.querySelector('#start').disabled && document.querySelector('#start').textContent.includes('совместимом')",timeout=20000)
 print('context-lost-button',page.locator('#status').inner_text(),flush=True)
 page.locator('#start').click();page.wait_for_url('**gpu=compat*',timeout=30000);ready('compat-retry')
 # modes must preserve compatibility setting and geometry.
 for mode in ['evening','night','day']:
  page.keyboard.press('Escape');page.wait_for_function("!document.querySelector('#cover').hidden",timeout=20000)
  if not page.locator('#settings').get_attribute('open'):page.locator('#settings summary').click()
  page.locator('#lighting-mode').select_option(mode);page.locator('#lighting-apply').click()
  page.wait_for_function("location.search.includes('gpu=compat') && document.querySelector('#status')?.textContent.includes('Можно идти.')",timeout=180000)
  ready('compat-'+mode)
 # During startup force one loss; automatically try the alternate graphics budget, not a reload loop.
 page.close();page=ctx.new_page();page.on('pageerror',lambda e:err.append(str(e)));page.on('requestfailed',lambda r:net.append((r.url,r.failure)))
 page.add_init_script("""(() => {const get=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(type,...args){const v=get.call(this,type,...args);if(type==='webgl2'&&this.id==='world'&&v){window.testGL=v;if(!location.search.includes('gpu=compat')&&!window.lossScheduled){window.lossScheduled=true;setTimeout(()=>v.getExtension('WEBGL_lose_context').loseContext(),100);}}return v;}})();""")
 page.goto(url+'?qa=1',wait_until='domcontentloaded',timeout=30000)
 page.wait_for_url('**gpu=compat*',timeout=40000);ready('auto-boot-recovery')
 b.close()
 print('ERR',err,'NET',net[:15],'CONSOLE',console[:30],flush=True)
 (out/'report.json').write_text(json.dumps({'checks':results,'pageErrors':err,'requestFailures':net,'console':console},ensure_ascii=False,indent=2))
