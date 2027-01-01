import sys,time,json,threading,http.server,base64,math,mimetypes
from pathlib import Path
from playwright.sync_api import sync_playwright
mimetypes.add_type('text/javascript','.mjs');mimetypes.add_type('text/javascript','.js')
root=Path('.').resolve();out=Path('r19-bake/adaptive-compare');out.mkdir(exist_ok=True)
class H(http.server.SimpleHTTPRequestHandler):
 extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.mjs':'text/javascript','.js':'text/javascript'}
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(root),**kw)
 def log_message(self,*args):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start()
poses=[('gate',18.15,24.10,math.pi,.13),('hoshino',.55,7.25,math.pi/2,.03),('imai',.2,14.15,-math.pi/2,.055),('vending',43.12,25.4,0,.10),('komatsu',-2.02,-65.9,math.pi,.08)]
res=[]
with sync_playwright() as p:
 for folder in ('r18-edge-candidate','r19-visual'):
  b=p.chromium.launch(executable_path='/tmp/chromium',headless=True,args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
  page=b.new_page(viewport={'width':640,'height':400},device_scale_factor=1);errors=[];http=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('response',lambda r:http.append((r.status,r.url)) if r.status>=400 else None)
  page.goto(f'http://127.0.0.1:{srv.server_port}/{folder}/?qa=1',wait_until='domcontentloaded',timeout=60000)
  page.wait_for_function("window.YomichiQA && document.querySelector('#start').textContent.includes('Начать прогулку')",timeout=240000)
  page.locator('#start').click();page.wait_for_timeout(2000);a=page.evaluate('YomichiQA.state()');page.keyboard.down('w');page.wait_for_timeout(3000);page.keyboard.up('w');c=page.evaluate('YomichiQA.state()');print(folder,'walk',math.hypot(c['x']-a['x'],c['z']-a['z']),flush=True)
  for name,x,z,yaw,pitch in poses:
   page.evaluate("([x,z,y,p])=>YomichiQA.naturalPose(x,z,y,p)",[x,z,yaw,pitch])
   page.wait_for_timeout(5500)
   result=page.evaluate("([x,z,y,p])=>{YomichiQA.naturalPose(x,z,y,p);return {png:YomichiQA.capture(),eye:YomichiQA.eye()}}",[x,z,yaw,pitch])
   (out/(folder+'-'+name+'.png')).write_bytes(base64.b64decode(result['png'].split(',')[1]));res.append({'release':folder,'pose':name,'eye':result['eye']});print(folder,name,result['eye'],flush=True)
  assert not errors and not http,(errors,http)
  b.close();(out/'report.json').write_text(json.dumps(res,indent=2,default=str))
srv.shutdown()
