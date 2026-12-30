"""Matched native framebuffer captures. A pose is not counted as walking or fast frame rate."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
import argparse,threading,json,time,base64,hashlib,io,sys,os
from PIL import Image,ImageStat,ImageChops,ImageOps,ImageDraw
p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('out',type=Path);p.add_argument('--w',type=int,default=672);p.add_argument('--h',type=int,default=378);p.add_argument('--subset',default='');a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
class H(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
s=ThreadingHTTPServer(('127.0.0.1',0),partial(H,directory=str(a.root.resolve())));threading.Thread(target=s.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{s.server_port}/?qa=1'
poses=[('entry',12.53,22.65,-.012,.031),('western-passage',13.15,17.5,-.039,.04),('maple-garden',12.69,11.33,0.64,-.01),('under-trellis',15.6,8.74,1.23,-.03),('basin',18.65,8.04,.07,-.35),('east-return',20.27,15.92,3.09,.045),('notice',19.98,10.54,1.57,-.13)]
if a.subset:poses=[v for v in poses if v[0] in a.subset.split(',')];
r={'kind':'paired diagnostic, camera-only, not walk', 'poses':{},'http_bad':[],'js_errors':[],'failed':[]};clock=time.monotonic()
try:
 with sync_playwright() as pl:
  b=pl.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE') or None,headless=True,args=['--no-sandbox','--no-zygote','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-watchdog']); pg=b.new_page(viewport={'width':a.w,'height':a.h},device_scale_factor=1);pg.on('response',lambda v:r['http_bad'].append([v.status,v.url]) if v.status>=400 else None);pg.on('requestfailed',lambda v:r['failed'].append([v.failure,v.url]));pg.on('pageerror',lambda v:r['js_errors'].append(str(v)))
  pg.goto(url,wait_until='domcontentloaded');pg.wait_for_function('!!window.YomichiQA',timeout=150000); print('world loaded',round(time.monotonic()-clock,1),flush=True)
  print('world build',pg.evaluate('YomichiQA.world().build'),flush=True)
  for name,*pose in poses:
   dat=pg.evaluate("a=>{YomichiQA.pose(...a);let s=YomichiQA.state();return {c:[s.x,s.y,s.z,s.yaw,s.pitch,s.fov,s.lockExposure],png:YomichiQA.capture()}}",pose)
   by=base64.b64decode(dat['png'].split(',')[1]);im=Image.open(io.BytesIO(by)).convert('RGB');std=ImageStat.Stat(im.resize((64,36))).stddev; assert max(std)>3, f'blank {name}';(a.out/(name+'.png')).write_bytes(by);r['poses'][name]={'sha':hashlib.sha256(by).hexdigest(),'size':im.size,'camera':dat['c'],'seconds':round(time.monotonic()-clock,2)};print(name,r['poses'][name],flush=True);(a.out/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
  r['glLost']=pg.evaluate("document.querySelector('#world').getContext('webgl2').isContextLost()");b.close()
finally:
 r['seconds']=round(time.monotonic()-clock,2);(a.out/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));s.shutdown()
imgs=[]
for name,*_ in poses:
 i=Image.open(a.out/(name+'.png')).convert('RGB');i.thumbnail((384,216));imgs.append((name,i.copy()))
if imgs:
 out=Image.new('RGB',(768,236*((len(imgs)+1)//2)),(34,34,34));d=ImageDraw.Draw(out)
 for j,(n,i) in enumerate(imgs):xx=j%2*384;yy=j//2*236;out.paste(i,(xx,yy));d.text((xx+8,yy+216),n,fill='white')
 out.save(a.out/'sheet.jpg',quality=91)
