import sys,time,json,threading,http.server,base64,math,mimetypes
from pathlib import Path
from playwright.sync_api import sync_playwright
mimetypes.add_type('text/javascript','.mjs');mimetypes.add_type('text/javascript','.js')
root=Path('r17-light').resolve();out=Path('r16-root/r17-ordinary');out.mkdir(exist_ok=True)
class H(http.server.SimpleHTTPRequestHandler):
 extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.mjs':'text/javascript','.js':'text/javascript'}
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(root),**kw)
 def log_message(self,*args):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start()
results=[]
with sync_playwright() as p:
 for mode in ('','evening/','night/'):
  label=mode.rstrip('/') or 'day';b=p.chromium.launch(executable_path='/tmp/chromium',headless=True,args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage','--disable-gpu-sandbox'])
  page=b.new_page(viewport={'width':640,'height':400},device_scale_factor=1);errs=[];http=[];page.on('pageerror',lambda e:errs.append(str(e)));page.on('console',lambda m:errs.append(m.text) if m.type=='error' else None);page.on('response',lambda r:http.append((r.status,r.url)) if r.status>=400 else None)
  page.add_init_script("window.__loss=[];document.addEventListener('webglcontextlost',e=>window.__loss.push('lost'),true)")
  start=time.monotonic();page.goto(f'http://127.0.0.1:{srv.server_port}/'+mode,wait_until='domcontentloaded',timeout=60000)
  try:
   page.wait_for_function("document.querySelector('#start')?.textContent.includes('Начать прогулку') && !document.querySelector('#start').disabled",timeout=240000)
   boot=time.monotonic()-start
   page.locator('#start').click();page.evaluate("async()=>{const m=await import('./audio/game-audio.js');window.__r16Audio=m.statusAudio}")
   page.wait_for_function("typeof __r16Audio==='function' && __r16Audio().state==='running' && __r16Audio().walkSeconds>0 && document.querySelector('#cover').hidden",timeout=120000)
   a=page.evaluate('__r16Audio().player');page.keyboard.down('w');page.wait_for_timeout(4500);page.keyboard.up('w');c=page.evaluate('__r16Audio().player')
   movement=math.hypot(a['x']-c['x'],a['z']-c['z'])
   page.screenshot(path=str(out/(label+'.png')),timeout=120000)
   gl=page.evaluate("()=>{const g=document.querySelector('#world').getContext('webgl2'),ext=g.getExtension('WEBGL_debug_renderer_info');return {error:g.getError(),lost:g.isContextLost(),renderer:g.getParameter(ext.UNMASKED_RENDERER_WEBGL)}}")
   r={'mode':label,'bootSeconds':boot,'walkMetres':movement,'contextLoss':page.evaluate('window.__loss'),'errors':errs,'httpErrors':http,'gl':gl,'audio':page.evaluate("()=>{const a=__r16Audio();return {ready:a.ready,expected:a.expected,state:a.state}}")}
   results.append(r);print(r,flush=True);assert movement>.05 and not errs and not http and not r['contextLoss'] and not gl['lost'] and not gl['error']
  except Exception as ex:
   print(label,'FAIL',repr(ex),page.locator('#status').inner_text(),errs,http,flush=True);raise
  finally:
   b.close();(out/'report.json').write_text(json.dumps(results,indent=2))
srv.shutdown()
