import sys,time,json,threading,http.server,base64
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path('r15').resolve();out=Path('final-r15-qa');out.mkdir(exist_ok=True)
try: import numpy as np
except: pass
class H(http.server.SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(root),**kw)
 def log_message(self,*args):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start()
poses=[('south-edge',0,24,3.14159,.05),('west-edge',-15,18,-1.57,.05),('north',2.15,-51.3,0,.05),('northwest',-12.7,-43.3,-1.57,.05),('east',20.45,8.44,1.57,.05),('exchange',49.42,23.95,3.14159,.05),('kiosk',31.45,23.95,0,0)]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',headless=True,args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage','--disable-gpu-sandbox'])
 page=b.new_page(viewport={'width':640,'height':360},device_scale_factor=1);errs=[];http=[];page.on('pageerror',lambda e:errs.append(str(e)));page.on('console',lambda m:errs.append(m.text) if m.type=='error' else None);page.on('response',lambda r:http.append((r.status,r.url)) if r.status>=400 else None)
 page.add_init_script("window.__loss=[];document.addEventListener('webglcontextlost',e=>window.__loss.push('lost'),true)")
 start=time.monotonic();page.goto(f'http://127.0.0.1:{srv.server_port}/?qa=1',wait_until='domcontentloaded',timeout=60000)
 page.wait_for_function("window.YomichiQA && document.querySelector('#start').textContent.includes('Начать прогулку')",timeout=180000)
 boot=time.monotonic()-start;print('boot',boot,flush=True);page.locator('#start').click();page.wait_for_timeout(1000)
 a=page.evaluate('YomichiQA.state()');page.keyboard.down('w');page.wait_for_timeout(2000);page.keyboard.up('w');c=page.evaluate('YomichiQA.state()')
 move=((a['x']-c['x'])**2+(a['z']-c['z'])**2)**.5;print('move',move,flush=True)
 for name,x,z,yaw,pitch in poses:
  png=page.evaluate('([x,z,y,p])=>{YomichiQA.pose(x,z,y,p);return YomichiQA.capture()}',[x,z,yaw,pitch]);(out/(name+'.png')).write_bytes(base64.b64decode(png.split(',')[1]));print(name,flush=True)
 state=page.evaluate('YomichiQA.state()');loss=page.evaluate('window.__loss')
 report={'bootSeconds':boot,'walkMetres':move,'playing':state['playing'],'state':state,'errors':errs,'httpErrors':http,'contextLoss':loss,'poses':[p[0] for p in poses]}
 (out/'report.json').write_text(json.dumps(report,indent=2,default=str));print('errors',errs,'http',http,'loss',loss,flush=True)
 assert move>0 and not errs and not http and not loss and state['playing'];b.close()
srv.shutdown()
