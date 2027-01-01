from playwright.sync_api import sync_playwright
import threading,http.server,functools,json,time
from pathlib import Path
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
port=8775;h=http.server.ThreadingHTTPServer(('127.0.0.1',port),functools.partial(H,directory='r9'));threading.Thread(target=h.serve_forever,daemon=True).start();out=Path('r11-qa');checks=[];errors=[];http=[];console=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-gpu-sandbox']);q=b.new_page(viewport={'width':640,'height':360})
 q.add_init_script("""(()=>{const get=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){const v=get.call(this,t,...a);if(t==='webgl2'&&this.id==='world')window.gl=v;return v;};})();""")
 q.on('pageerror',lambda e:errors.append(str(e)));q.on('response',lambda r:http.append([r.status,r.url]) if r.status>=400 else None);q.on('console',lambda m:console.append([m.type,m.text[:180]]) if m.type in ['warning','error'] else None)
 q.goto(f'http://127.0.0.1:{port}/',wait_until='domcontentloaded')
 for i,mode in enumerate(['day','evening','night','day-return']):
  q.wait_for_function("document.querySelector('#status')?.textContent.includes('Можно идти.')&&!document.querySelector('#start').disabled",timeout=180000)
  a=q.evaluate("({url:location.href,clock:document.querySelector('#walk-time').textContent,lost:window.gl.isContextLost(),error:window.gl.getError()})");assert not a['lost'] and a['error']==0 and '?' not in a['url']
  q.locator('#start').click();q.wait_for_function("document.querySelector('#cover').hidden");q.keyboard.down('w');q.wait_for_timeout(1200);q.keyboard.up('w');q.wait_for_timeout(500);q.screenshot(path=str(out/f'final-{mode}.png'))
  after=q.evaluate("({lost:window.gl.isContextLost(),error:window.gl.getError(),hud:!document.querySelector('#hud').hidden})");assert after=={'lost':False,'error':0,'hud':True}
  checks.append({'mode':mode,'launch':a,'walk':after});print(mode,a,after,flush=True)
  if i==3:break
  q.keyboard.press('Escape');q.wait_for_function("!document.querySelector('#cover').hidden");q.locator('#settings summary').click();dest=['evening','night','day'][i];q.locator('#lighting-mode').select_option(dest);q.locator('#lighting-apply').click()
 b.close()
 r={'checks':checks,'errors':errors,'httpErrors':http,'console':console};(out/'ordinary-final.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print('RESULT',json.dumps(r,ensure_ascii=False),flush=True);assert not errors and not http
