"""Controlled in-game WebGL inspection. Starts the actual game and saves extracted canvas frames."""
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
import argparse, pathlib,threading,base64,json,os,time
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument('site');p.add_argument('dest');p.add_argument('chrome');a=p.parse_args();D=pathlib.Path(a.dest);D.mkdir(parents=True,exist_ok=True)
class H(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
http=ThreadingHTTPServer(('127.0.0.1',0),partial(H,directory=a.site));threading.Thread(target=http.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 b=pw.chromium.launch(headless=True,executable_path=a.chrome,args=['--no-sandbox','--disable-dev-shm-usage','--no-zygote','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-watchdog'])
 page=b.new_page(viewport={'width':640,'height':360},device_scale_factor=1);errors=[];net=[]
 page.on('pageerror',lambda x:errors.append(str(x)));page.on('console',lambda c:errors.append(c.text)if c.type=='error' else None);page.on('response',lambda r:net.append([r.status,r.url.split('/')[-1]]));page.goto(f'http://127.0.0.1:{http.server_port}/?qa=1',wait_until='domcontentloaded')
 try:
  page.wait_for_function("!!window.YomichiQA",timeout=90000);q=page.evaluate('YomichiQA.state()');print('Loaded',q,flush=True)
  page.get_by_role('button',name='Начать прогулку',exact=True).click();page.wait_for_function('YomichiQA.state().playing',timeout=30000)
  page.keyboard.press('Escape');page.wait_for_function('!YomichiQA.state().playing',timeout=15000)
  # Capture exactly within the drawing task; no dependency on preserved default framebuffer.
  for title,pose in [('start',[-.28,14.15,.035,.051]),('shop',[-.7,5.2,1.63,.03])]:
   img=page.evaluate('''v=>{YomichiQA.pose(...v);return YomichiQA.capture().split(',')[1];}''',pose)
   (D/(title+'.png')).write_bytes(base64.b64decode(img));print(title,'bytes',len(img),flush=True)
  state=page.evaluate("YomichiQA.state()");print('Final',state,flush=True)
 except Exception as e:
  errors.append(repr(e));print('status',page.locator('body').inner_text(timeout=10000)[:1600],flush=True)
 finally:
  (D/'report.json').write_text(json.dumps({'errors':errors,'network':net,'platform':'headless Chromium SwiftShader; fixed 640 x 360'},indent=2,ensure_ascii=False));b.close();http.shutdown();print('errors',errors,flush=True)
