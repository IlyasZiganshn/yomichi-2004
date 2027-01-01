"""Actual renderer fixed eye-pose matched A/B. Separate ordinary no-query gate needed."""
import sys,time,json,threading,http.server,base64,math,mimetypes
from pathlib import Path
from playwright.sync_api import sync_playwright
mimetypes.add_type('text/javascript','.mjs');mimetypes.add_type('text/javascript','.js')
root=Path('.').resolve();out=Path('r22-bake/visual-ab');out.mkdir(parents=True,exist_ok=True)
poses=[('control-market',18.15,24.10,math.pi,.06),('old-boundary-central',.75,25.70,math.pi,.02),('new-market-shoulder',10.65,26.35,math.pi/2,.02),('rear-lane',2.8,37.6,math.pi+.18,.035),('rear-garden',-5.0,44.6,math.pi/2,.02),('south-loop',-29.5,56.0,-math.pi/2,.025),('west-residential',-41.0,35.0,0,.03),('west-private-gate',-38.3,19.93,0,.04),('old-core-west-interface',-15.2,18.2,-math.pi/2,.025),('control-north',.1,-37,0,.035)]
class H(http.server.SimpleHTTPRequestHandler):
 extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.mjs':'text/javascript','.js':'text/javascript'}
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(root),**kw)
 def log_message(self,*args):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start()
results=[]
with sync_playwright() as p:
 for label,folder,query in [('r21','r21-curb','qa=1'),('r22','r22-south','qa=1')]:
  b=p.chromium.launch(executable_path='/tmp/chromium',headless=True,args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage','--disable-gpu-sandbox'])
  page=b.new_page(viewport={'width':800,'height':500},device_scale_factor=1);errs=[];http=[];page.on('pageerror',lambda e:errs.append(str(e)));page.on('console',lambda m:errs.append(m.text) if m.type=='error' else None);page.on('response',lambda r:http.append((r.status,r.url)) if r.status>=400 else None)
  page.add_init_script("window.__loss=[];document.addEventListener('webglcontextlost',e=>window.__loss.push('lost'),true)")
  t=time.monotonic();page.goto(f'http://127.0.0.1:{srv.server_port}/{folder}/?{query}',wait_until='domcontentloaded',timeout=60000)
  try:
   for i in range(90):
    st=page.evaluate("()=>({start:document.querySelector('#start')?.textContent,status:document.querySelector('#status')?.textContent,qa:!!window.YomichiQA})")
    if 'Повторить загрузку'in st['start']:raise RuntimeError(st)
    if st['qa'] and 'Начать прогулку'in st['start']:break
    page.wait_for_timeout(3000)
   else:raise RuntimeError(st)
   boot=time.monotonic()-t;page.locator('#start').click();page.wait_for_timeout(1800);a=page.evaluate('YomichiQA.state()');page.keyboard.down('w');page.wait_for_timeout(2500);page.keyboard.up('w');c=page.evaluate('YomichiQA.state()');move=math.hypot(c['x']-a['x'],c['z']-a['z']);assert c['playing'] and move>.05
   page.screenshot(path=str(out/(label+'-ordinary.png')),timeout=120000);page.keyboard.press('Escape');page.wait_for_timeout(300)
   views=[]
   for nm,x,z,yaw,pitch in poses:
    q=page.evaluate("([x,z,y,p])=>{YomichiQA.pose(x,z,y,p);return {png:YomichiQA.capture(),state:YomichiQA.state()}}",[x,z,yaw,pitch]);(out/(label+'-'+nm+'.png')).write_bytes(base64.b64decode(q['png'].split(',')[1]));views.append({'pose':nm,'state':q['state']});print(label,nm,flush=True)
   gl=page.evaluate("()=>{const g=document.querySelector('#world').getContext('webgl2'),e=g.getExtension('WEBGL_debug_renderer_info');return {error:g.getError(),lost:g.isContextLost(),renderer:g.getParameter(e.UNMASKED_RENDERER_WEBGL)}}")
   rec={'label':label,'bootSeconds':boot,'walkMetres':move,'views':views,'gl':gl,'errors':errs,'httpErrors':http,'contextLoss':page.evaluate('window.__loss')}
   results.append(rec);assert not errs and not http and not rec['contextLoss'] and not gl['error'] and not gl['lost']
  finally:
   b.close();(out/'report.json').write_text(json.dumps(results,indent=2,default=str))
srv.shutdown()
