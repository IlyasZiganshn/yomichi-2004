from playwright.sync_api import sync_playwright
from pathlib import Path
import threading,http.server,functools,json,math
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
P=8781;h=http.server.ThreadingHTTPServer(('127.0.0.1',P),functools.partial(H,directory='r11'));threading.Thread(target=h.serve_forever,daemon=True).start();out=Path('r12-qa');errors=[];http=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-gpu-sandbox']);q=b.new_page(viewport={'width':416,'height':234})
 q.on('pageerror',lambda e:errors.append(str(e)));q.on('response',lambda r:http.append([r.status,r.url]) if r.status>=400 else None)
 q.add_init_script("""(()=>{window.sources=[];const f=WebGL2RenderingContext.prototype.shaderSource;WebGL2RenderingContext.prototype.shaderSource=function(sh,s){window.sources.push(s);return f.call(this,sh,s)}})();""")
 q.goto(f'http://127.0.0.1:{P}/night/?qa=1',wait_until='domcontentloaded');q.wait_for_function("window.YomichiQA && document.querySelector('#status').textContent.includes('Можно идти.')",timeout=180000)
 s=q.evaluate('YomichiQA.state()');q.locator('#start').click();q.keyboard.down('w');q.wait_for_timeout(1300);q.keyboard.up('w');q.wait_for_timeout(400);e=q.evaluate('YomichiQA.state()');d=math.hypot(e['x']-s['x'],e['z']-s['z']);q.screenshot(path=str(out/'night-actual-quick.png'))
 sd=out/'candidate-night-quick-shaders';sd.mkdir(exist_ok=True)
 for i,t in enumerate(q.evaluate('window.sources')):(sd/f'{i:02d}.glsl').write_text(t)
 result={'walk':d,'glError':e['renderer']['glError'],'lost':e['renderer']['contextLost'],'models':e['renderer']['imports']['models'],'errors':errors,'httpErrors':http};print(json.dumps(result));(out/'night-quick.json').write_text(json.dumps(result,indent=2));assert d>.01 and not result['lost'] and result['glError']==0 and result['models']==139 and not errors and not http;b.close()
