"""Independent real browser gate. Ordinary first play/keyboard; separate matched, fixed-pose diagnostic captures."""
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
import time,json,base64,os,argparse,threading,sys,traceback,hashlib
P=argparse.ArgumentParser();P.add_argument('webroot',type=Path);P.add_argument('output',type=Path);P.add_argument('--url');P.add_argument('--browser');P.add_argument('--public-smoke',action='store_true');P.add_argument('--w',type=int,default=800);P.add_argument('--h',type=int,default=450);args=P.parse_args()
Q=Path(__file__).resolve().parent; OUT=args.output;OUT.mkdir(exist_ok=True,parents=True)
start=time.monotonic();A={'requests':[],'failed':[],'runtimeErrors':[],'console':[],'checkpoints':[]};server=None;origin=None
def log(k,x=None):print(round(time.monotonic()-start,2),k,x if x is not None else '',flush=True)
def rec(n,x):A['checkpoints'].append(dict(test=n,value=x));log(n,x)
def save():A['seconds']=round(time.monotonic()-start,2);(OUT/'report.json').write_text(json.dumps(A,ensure_ascii=False,indent=2))
class Handler(SimpleHTTPRequestHandler):
 def translate_path(self,path):
  path=path.split('?')[0]
  if path=='/yomichi-2004':path='/yomichi-2004/'
  if not path.startswith('/yomichi-2004/'): return '/does-not-exist-on-this-test-host'
  return super().translate_path('/'+path[len('/yomichi-2004/'):])
 def log_message(self,*a):pass
try:
 if not args.url:
  server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(args.webroot.resolve())));threading.Thread(target=server.serve_forever,daemon=True).start()
  url='http://127.0.0.1:%d/yomichi-2004/'%server.server_port
 else:url=args.url
 with sync_playwright()as p:
  path=args.browser or str(Q/'browser/chromium')
  b=p.chromium.launch(executable_path=path,headless=True,args=['--no-sandbox','--no-zygote','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-watchdog'])
  c=b.new_context(viewport={'width':args.w,'height':args.h},device_scale_factor=1)
  page=c.new_page();page.set_default_timeout(12000);cs=c.new_cdp_session(page)
  host=urlsplit(url).netloc
  # Explicit local-only policy when testing the self-contained version.
  def allow(route):
   u=urlsplit(route.request.url)
   if u.scheme in ('http','https') and u.netloc!=host:
    A['failed'].append('external origin '+u.netloc);route.abort()
   else:route.continue_()
  page.route('**/*',allow)
  page.on('requestfailed',lambda r:A['failed'].append([r.url,r.failure]));page.on('response',lambda r:A['requests'].append([r.status,r.url,r.headers.get('content-type',''),r.headers.get('content-encoding','')]));page.on('pageerror',lambda e:A['runtimeErrors'].append(str(e)));page.on('console',lambda m:A['console'].append([m.type,m.text]) if m.type in ('error','warning') else None)
  def snap(n):
   img=base64.b64decode(cs.send('Page.captureScreenshot',{'format':'png','fromSurface':True})['data']);(OUT/(n+'.png')).write_bytes(img);rec(n,{'bytes':len(img),'sha256':hashlib.sha256(img).hexdigest()});save()
  def click_start(u):
   page.goto(u,wait_until='domcontentloaded',timeout=45000);page.wait_for_function("document.querySelector('#start:not(:disabled)')?.textContent.includes('Начать')",polling=150,timeout=90000)
   page.locator('#start').click(force=True,timeout=22000);page.wait_for_function("document.querySelector('#cover').hidden",timeout=12000);rec('ordinary start' if '?' not in u else 'diagnostic start',page.locator('#status').text_content());save()
  click_start(url); page.keyboard.down('w'); page.wait_for_timeout(900);page.keyboard.up('w');page.keyboard.press('c');page.wait_for_timeout(200)
  snap('ordinary-play');page.keyboard.press('Escape');page.wait_for_function("!document.querySelector('#cover').hidden",timeout=15000);rec('pause',page.locator('#start').inner_text());page.locator('#start').click(force=True)
  A['renderer']=page.evaluate("""()=>{let g=document.querySelector('#world').getContext('webgl2');let e=g.getExtension('WEBGL_debug_renderer_info');return {vendor:g.getParameter(e.UNMASKED_VENDOR_WEBGL),renderer:g.getParameter(e.UNMASKED_RENDERER_WEBGL),lost:g.isContextLost(),webgl:g.getParameter(g.VERSION)}}""")
  if not args.public_smoke:
   click_start(url+'?qa=1')
   state=lambda:page.evaluate('YomichiQA.state()')
   page.evaluate("()=>{let e=document.querySelector('#fov');e.value=66;e.dispatchEvent(new Event('input'));}")
   pose=lambda x,z,yaw,pit:page.evaluate('(a)=>YomichiQA.pose(...a)',[x,z,yaw,pit])
   for n,x,z,yaw,pit in [('a-start',-.28,14.15,.035,.051),('d-reverse',-.35,-12.24,3.16,.064),('b-gardens',-.54,6.14,-.26,.075),('c-canopy',.37,-2.18,.059,.16)]:
    # Capture immediately after the runtime draws the real WebGL framebuffer, without test UI or copy from a static image.
    data=page.evaluate("(a)=>{YomichiQA.pose(...a);return {png:YomichiQA.capture(),state:YomichiQA.state()}}",[x,z,yaw,pit])
    png=base64.b64decode(data['png'].split(',',1)[1]);from PIL import Image,ImageStat
    import io
    sample=Image.open(io.BytesIO(png)).convert('RGB')
    if max(ImageStat.Stat(sample.resize((64,36))).stddev)<2:raise RuntimeError('Blank native WebGL capture at '+n)
    (OUT/(n+'.png')).write_bytes(png);rec(n,{'sha256':hashlib.sha256(png).hexdigest(),'bytes':len(png),'source':'game framebuffer F1'});rec(n+' camera',data['state']);save()
   # Functional route runs on the same renderer+geometry but a smaller buffer on a software GPU.
   page.set_viewport_size({'width':380,'height':216})
   page.evaluate("()=>{let e=document.querySelector('#quality');e.value='0.7';e.dispatchEvent(new Event('change'));}")
   pose(-.28,14.15,.035,.051);s=state();page.keyboard.down('Shift');page.keyboard.down('w')
   try:page.wait_for_function('YomichiQA.state().z < -17.85',polling=300,timeout=110000)
   finally:page.keyboard.up('w');page.keyboard.up('Shift')
   w=state();rec('actual Shift+W from start',{'distance_straight':((w['x']-s['x'])**2+(w['z']-s['z'])**2)**.5,'before':s,'after':w});snap('walk-end')
   # Move to the outside of the shop; then use actual held mouse/keyboard controls, no through-wall teleports.
   pose(2.0,8.48,1.5708,0);page.keyboard.down('w')
   try:page.wait_for_function('YomichiQA.state().x > 4.35',polling=150,timeout=25000)
   finally:page.keyboard.up('w')
   rec('entered shop under controls',state())
   pose(state()['x'],state()['z'],0,.03);page.keyboard.down('w')
   try:page.wait_for_function("!document.querySelector('#use').hidden && document.querySelector('#use').textContent.includes('отпечатки')",polling=100,timeout=26000)
   finally:page.keyboard.up('w')
   page.keyboard.press('e');page.wait_for_selector('dialog[open]');rec('physical shop action E',page.locator('dialog').inner_text());snap('shop-E');page.locator('dialog button').first.click();rec('inspection',page.locator('dialog').inner_text());page.keyboard.press('Escape')
   # Opaque rear wall contact: approach it along its normal, record stable stopping limit and no tunnelling.
   pose(7.4,9.60,1.570796,0);page.keyboard.down('Shift');page.keyboard.down('w');page.wait_for_function('YomichiQA.state().x>8.45',polling=220,timeout=23000)
   page.wait_for_timeout(1600);s=state();page.wait_for_timeout(1100);w=state();page.keyboard.up('w');page.keyboard.up('Shift');rec('rear shop wall contact',{'first_x':s['x'],'still_holding_x':w['x'],'limited_before_rear_x':w['x']<9.25,'no_penetration':abs(s['x']-w['x'])<.03})
  rec('network totals',{'responses':len(A['requests']),'http_failures':len([r for r in A['requests'] if r[0]>=400]),'request_failures':A['failed'],'js_errors':A['runtimeErrors']});A['completed']=True;save();b.close()
except BaseException as e:
 A['exception']=str(e);save();log('ERROR',e);raise
finally:
 if server:server.shutdown()
