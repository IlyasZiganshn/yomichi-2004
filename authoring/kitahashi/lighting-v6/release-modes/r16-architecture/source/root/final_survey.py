import sys,time,json,threading,http.server,base64,math,mimetypes
mimetypes.add_type("text/javascript",".mjs");mimetypes.add_type("text/javascript",".js")
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
poses=[('hoshino',.55,7.25,math.pi/2,.03),('hinata',-.2,-7.15,math.pi/2,.01),('kikuya',-.35,-2.4,-math.pi/2,.05),('new-house-south',0,24,math.pi,.05),('kiosk',31.45,23.85,0,.04),('florist',9.85,25.45,0,.19),('west',-13,-52,math.pi/2,.04),('north',.1,-37,0,.035),('edge',0,24,math.pi/1.4,.05)]
class H(http.server.SimpleHTTPRequestHandler):
 extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.mjs':'text/javascript','.js':'text/javascript'}
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(root),**kw)
 def log_message(self,*args):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',headless=True,args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage','--disable-gpu-sandbox'])
 page=b.new_page(viewport={'width':640,'height':400},device_scale_factor=1);errs=[];http=[];page.on('pageerror',lambda e:errs.append(str(e)));page.on('console',lambda m:errs.append(m.text) if m.type=='error' else None);page.on('response',lambda r:http.append((r.status,r.url)) if r.status>=400 else None)
 page.add_init_script("window.__loss=[];document.addEventListener('webglcontextlost',e=>window.__loss.push('lost'),true)")
 start=time.monotonic();page.goto(f'http://127.0.0.1:{srv.server_port}/?qa=1',wait_until='domcontentloaded',timeout=60000)

 for ii in range(36):
  try:
   st=page.evaluate("()=>({label:document.querySelector('#start')?.textContent,status:document.querySelector('#status')?.textContent,qa:!!window.YomichiQA})")
   if st['qa'] and 'Начать прогулку' in st['label']:break
   if ii%3==0:print('boot-status',st,'errors',errs[-2:],flush=True)
  except Exception as e:print('poll',str(e)[:200],flush=True)
  time.sleep(5)
 else: raise RuntimeError((st,errs,http))
 boot=time.monotonic()-start;print('boot',boot,flush=True);page.locator('#start').click();page.wait_for_timeout(1200)
 a=page.evaluate('YomichiQA.state()');page.keyboard.down('w');page.wait_for_timeout(2500);page.keyboard.up('w');c=page.evaluate('YomichiQA.state()')
 move=((a['x']-c['x'])**2+(a['z']-c['z'])**2)**.5;print('move',move,flush=True);assert c['playing'];page.screenshot(path=str(out/'ordinary-live.png'));page.keyboard.press('Escape');page.wait_for_timeout(250);print('paused for fixed-pose capture',page.evaluate('YomichiQA.state().playing'),flush=True)
 for name,x,z,yaw,pitch in poses:
  png=page.evaluate('([x,z,y,p])=>{YomichiQA.pose(x,z,y,p);return YomichiQA.capture()}',[x,z,yaw,pitch]);(out/(name+'.png')).write_bytes(base64.b64decode(png.split(',')[1]));print(name,flush=True)
 state=page.evaluate('YomichiQA.state()');loss=page.evaluate('window.__loss')
 report={'bootSeconds':boot,'walkMetres':move,'playingBeforeCapture':c['playing'],'pausedForCapture':not state['playing'],'state':state,'errors':errs,'httpErrors':http,'contextLoss':loss,'poses':poses}
 (out/'report.json').write_text(json.dumps(report,indent=2,default=str));print('errors',errs,'http',http,'loss',loss,flush=True)
 assert move>0 and not errs and not http and not loss and c['playing'];b.close()
srv.shutdown()
