import json,threading,time,http.server,mimetypes,math
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path('r16-b').resolve();out=Path('r16-root/quiet-ui-qa');out.mkdir(exist_ok=True)
mimetypes.add_type('text/javascript','.mjs');mimetypes.add_type('text/javascript','.js')
class H(http.server.SimpleHTTPRequestHandler):
 extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.mjs':'text/javascript','.js':'text/javascript'}
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(root),**kw)
 def log_message(self,*args):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start();res=[]
with sync_playwright() as p:
 for mode in ('desktop','touch'):
  b=p.chromium.launch(executable_path='/tmp/chromium',headless=True,args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
  page=b.new_page(viewport={'width':640,'height':400} if mode=='desktop' else {'width':390,'height':844},device_scale_factor=1,has_touch=mode=='touch',is_mobile=mode=='touch')
  errs=[];http=[];page.on('pageerror',lambda e:errs.append(str(e)));page.on('console',lambda m:errs.append(m.text) if m.type=='error' else None);page.on('response',lambda r:http.append((r.status,r.url)) if r.status>=400 else None)
  page.goto(f'http://127.0.0.1:{srv.server_port}/',wait_until='domcontentloaded',timeout=60000)
  page.wait_for_function("document.querySelector('#start')?.textContent.includes('Начать прогулку')&&!document.querySelector('#start').disabled",timeout=180000);page.locator('#start').click()
  page.evaluate("async()=>{const m=await import('./audio/game-audio.js');window.__r16read=m.statusAudio}")
  page.wait_for_function("__r16read().walkSeconds>0&&document.querySelector('#cover').hidden",timeout=120000)
  page.wait_for_timeout(10000)
  if mode=='desktop':page.wait_for_function("document.querySelector('#hud').dataset.quietView==='1' && Number(getComputedStyle(document.querySelector('.walk-tools')).opacity)<.05 && Number(getComputedStyle(document.querySelector('#plate')).opacity)<.05",timeout=30000)
  x=page.evaluate("()=>({coarse:matchMedia('(pointer:coarse)').matches,fine:matchMedia('(pointer:fine) and (hover:hover)').matches,quiet:document.querySelector('#hud').dataset.quietView,opacity:getComputedStyle(document.querySelector('.walk-tools')).opacity,date:getComputedStyle(document.querySelector('#plate')).opacity})")
  page.screenshot(path=str(out/(mode+'-idle.png')))
  r={'mode':mode,'idle':x,'errors':errs,'http':http}
  if mode=='desktop':
   assert x['quiet']=='1' and float(x['opacity'])<.05 and float(x['date'])<.05,x
   page.keyboard.press('h');page.wait_for_function("document.querySelector('#hud').dataset.quietView==='0' && Number(getComputedStyle(document.querySelector('.walk-tools')).opacity)>.95",timeout=30000);y=page.evaluate("()=>({quiet:document.querySelector('#hud').dataset.quietView,opacity:getComputedStyle(document.querySelector('.walk-tools')).opacity,saved:JSON.parse(localStorage.getItem('yomichi.aki.prefs')).quietView})")
   assert y['quiet']=='0' and float(y['opacity'])>.95 and y['saved'] is False,y
   page.keyboard.press('h');page.wait_for_timeout(400);page.keyboard.press('l');page.wait_for_timeout(400);assert page.locator('#player-title').is_visible();page.locator('#player-close').click();page.keyboard.press('Escape');page.wait_for_timeout(500)
   r['HReveal']=y;r['playerViaL']=True;r['pause']=not page.locator('#cover').is_hidden()
  else:
   assert x['coarse'] and x['quiet']=='0' and float(x['opacity'])>.95,x
   box=page.locator('#player-hud').bounding_box();assert box['width']>=44 and box['height']>=44 and box['x']>=0 and box['x']+box['width']<=390,box
   page.locator('#player-hud').tap();assert page.locator('#player-title').is_visible();page.locator('#player-close').tap();r['touchPlayer']=True;r['playerButton']=box
  assert not errs and not http,(errs,http);res.append(r);print(r,flush=True);b.close();(out/'report.json').write_text(json.dumps(res,indent=2))
srv.shutdown()
