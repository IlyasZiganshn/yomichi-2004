#!/usr/bin/env python3
import os
"""V5 production SH-only actual ordinary play and matched street/interior captures.

The first browser opens ordinary no-query URL and obtains a P screenshot after
trusted keyboard movement; no camera API. The second browser opens the existing
QA camera at fixed exposure. Each browser closes before the next launches.
"""
import argparse,sys,time,json,hashlib,threading,math,base64,functools,shutil
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
from PIL import Image,ImageStat,ImageDraw
P=argparse.ArgumentParser();P.add_argument('dist',type=Path);P.add_argument('out',type=Path);P.add_argument('--w',type=int,default=672);P.add_argument('--h',type=int,default=378);P.add_argument('--reference',type=Path);P.add_argument('--views',help='comma-separated subset of named diagnostic views');P.add_argument('--browser',default=os.environ.get('CHROMIUM_EXECUTABLE') or None);a=P.parse_args()
r=a.dist.resolve();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True);W,H=a.w,a.h
class Hdl(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
POSES=[
 ('gate',[12.25,23.95,1.57,-.04],True),
 ('aki',[-.28,14.15,.035,.051],True),
 ('merchant',[56.1921917359,18.8116410321,.22558,-.044],True),
 ('north',[1.75,-57.5,0.,-.04],True),
 ('district-far',[63.0,23.95,-1.57,-.025],True),
 ('court-entry',[13.18,17.85,0.,-.03],True),
 ('wisteria',[15.05,8.75,1.45,-.035],True),
 ('garden-return',[20.44,11.50,-1.85,-.035],True),
 ('hoshino-front',[.20,7.30,1.570796,-.065],True),
 ('hoshino-workroom',[4.50,6.45,.84,-.085],True),
 ('hinata-front',[.20,-7.055,1.570796,-.065],True),
 ('kikuya-front',[-.20,-2.42,-1.570796,-.065],True),
 ('imai-front',[-.20,7.135,-1.570796,-.035],True),
 ('arakawa-front',[-.20,-8.245,-1.570796,-.035],True),
 ('rail',[-.65,-25.25,.05,-.035],True),
 ('kikuya-room',[-4.7,-2.2,-1.570796,-.085],True),
 ('hinata-room',[4.35,-6.6,1.570796,-.085],True),
 ('imai-room',[-5.7,7.0,-1.570796,-.075],True),
 ('hoshino-angled',[.40,8.80,1.166,-.035],True),
 ('komatsu-stall',[-1.20,-62.75,0.,-.045],True),
 ('moriyama-works',[-15.18,-59.955,-1.570796,-.055],True),
 ('weaver-loom',[-15.92,-51.55,-1.570796,-.045],True),
 ('tada-veranda',[4.94,-58.61,1.570796,-.025],True)]
if a.views:
 wants=set(a.views.split(','));assert wants and wants<={n for n,_,_ in POSES};POSES=[z for z in POSES if z[0]in wants]

ARGS=['--no-sandbox','--no-zygote','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-watchdog']
report={'viewport':[W,H],'renderer':'Chromium WebGL2 SwiftShader (software texture tier; not user hardware)','surfaceMode':'district-sh-only','ordinary':None,'candidate':[],'reference':[],'errors':[],'failed':[],'bad':[],'warnings':[],'http':0,'passed':False}
# Exact runtime receipt for independent QA; never claim a different dist.
report['sourceHashes']={k:hashlib.sha256((r/k).read_bytes()).hexdigest() for k in ['index.html','main.js','render.js','imports-render.mjs','rough-ibl.mjs','day-road.mjs','world.json','imports/placements.json','imports/irradiance.json','imports/ground-receivers.bin.gz']}
sourceDoc=json.loads((r/'imports/placements.json').read_text());assert 'surfaceGI' not in sourceDoc and not(r/'imports/surface-gi.json').exists()
def save():
 (o/'report.json').write_text(json.dumps(report,indent=1,ensure_ascii=False))
def url(path):
 s=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Hdl,directory=str(path)));threading.Thread(target=s.serve_forever,daemon=True).start();return s,f'http://127.0.0.1:{s.server_port}/'
def connect(p):
 p.on('pageerror',lambda e:report['errors'].append(str(e)));p.on('requestfailed',lambda x:report['failed'].append([x.url,x.failure]))
 def resp(x):
  report['http']+=1
  if x.status>=400:report['bad'].append([x.url,x.status])
 p.on('response',resp)
 p.on('console',lambda m:report['errors'].append(m.text[:1200]) if m.type=='error' else report['warnings'].append(m.text[:800]) if m.type=='warning' else None)
def ready(p,u):
 t=time.monotonic();p.goto(u,wait_until='domcontentloaded',timeout=90000)
 p.wait_for_function("document.querySelector('#start:not(:disabled)')?.textContent.includes('Начать')",timeout=180000)
 return round(time.monotonic()-t,3)
def verify_png(path):
 im=Image.open(path).convert('RGB');assert max(ImageStat.Stat(im.resize((48,27))).stddev)>5,'Blank image'
 return {'dimensions':list(im.size),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
def ordinary(pw):
 s,u=url(r);b=pw.chromium.launch(executable_path=a.browser,args=ARGS)
 try:
  c=b.new_context(viewport={'width':W,'height':H},device_scale_factor=1,accept_downloads=True)
  c.add_init_script("window.__visLost=0;window.__visInput=[];document.addEventListener('webglcontextlost',()=>__visLost++,true);document.addEventListener('keydown',e=>{if(!e.repeat)__visInput.push([e.code,e.isTrusted])},true);")
  p=c.new_page();connect(p);load=ready(p,u);assert p.evaluate('!window.YomichiQA')
  p.locator('#start').click(timeout=45000);p.wait_for_function("document.querySelector('#cover').hidden",timeout=60000)
  p.evaluate("async()=>{let m=await import(new URL('audio/game-audio.js',location.href));window.__visAudio=m.statusAudio}")
  p.wait_for_function("__visAudio().state==='running'&&__visAudio().walkSeconds>0.02",timeout=60000)
  read=lambda:p.evaluate("()=>({player:__visAudio().player,lost:__visLost,input:__visInput,playing:document.querySelector('#cover').hidden})")
  # Software raster can take longer than two wall seconds for one RAF. Hold
  # the actual trusted key until two+ game motion steps are observed; never
  # release then wait for motion no longer requested. No pose/time writing.
  start=read();heldStart=time.monotonic();p.keyboard.down('w')
  try:
   p.wait_for_function("(origin)=>Math.hypot(__visAudio().player.x-origin.x,__visAudio().player.z-origin.z)>.35",arg=start['player'],timeout=45000)
  except BaseException:
   after=read();report['ordinaryAttempt']={'start':start,'after':after,'heldSeconds':time.monotonic()-heldStart,'moveMetres':math.hypot(after['player']['x']-start['player']['x'],after['player']['z']-start['player']['z']),'readySeconds':load,'passedMotion':False};save();raise
  finally:p.keyboard.up('w')
  heldSeconds=time.monotonic()-heldStart;after=read();p.wait_for_timeout(300)
  with p.expect_download(timeout=90000) as dl:p.keyboard.press('p')
  f=o/'ordinary-P.png';dl.value.save_as(str(f));z=verify_png(f)
  report['ordinary']={'start':start,'after':after,'moveMetres':math.hypot(after['player']['x']-start['player']['x'],after['player']['z']-start['player']['z']),'readySeconds':load,'heldSeconds':heldSeconds,'image':z}
  assert after['playing'] and after['lost']==0 and ['KeyW',True]in after['input']
  save();print('Ordinary trusted Start/W/P',report['ordinary']['moveMetres'],'m',z['dimensions'],flush=True)
 finally:b.close();s.shutdown()
def matched(pw,path,kind):
 s,u=url(path);b=pw.chromium.launch(executable_path=a.browser,args=ARGS)
 try:
  p=b.new_page(viewport={'width':W,'height':H},device_scale_factor=1);connect(p);load=ready(p,u+'?qa=1&engineProfile=1');print('Ready',kind,load,flush=True)
  dst=o/kind;dst.mkdir(exist_ok=True)
  for name,pose,isMatched in POSES:
   if kind=='reference' and not isMatched:continue
   t=time.monotonic()
   q=p.evaluate("p=>{YomichiQA.pose(...p);const image=YomichiQA.capture();return {image,state:YomichiQA.state()}}",pose)
   f=dst/(name+'.png');f.write_bytes(base64.b64decode(q.pop('image').split(',')[1]));im=verify_png(f);d=q['state']['renderer']
   assert not d['contextLost'] and d['glError']==0,(name,d)
   field=d['imports'].get('surfaceIrradiance')
   if kind=='candidate':assert field and not field['active'] and field['vertices']==0,(name,field) # explicit V5 production fallback, no measured vertex field claim
   rec={'view':name,'camera':pose,'matchedOldScene':isMatched,'lockedExposure':q['state'].get('lockExposure'),'deviceTier':d['imports']['textureStorage'],'image':im,'drawSeconds':round(time.monotonic()-t,3),'renderer':d}
   report[kind].append(rec);save();print(kind,name,'size',im['dimensions'],'tri',d['imports']['visibleTriangles'],'secs',rec['drawSeconds'],flush=True)
 finally:b.close();s.shutdown()
try:
 with sync_playwright() as pw:
  ordinary(pw)
  matched(pw,r,'candidate')
  if a.reference:matched(pw,a.reference.resolve(),'reference')
 assert not report['errors'] and not report['failed'] and not report['bad']
 report['passed']=True
finally:
 save()
 # Diagnostic contact sheet, full raw PNG captures retained individually.
 if report['candidate']:
  tiles=[];tw,th=336,189
  for rec in report['candidate']:
   f=o/'candidate'/(rec['view']+'.png');tiles.append((rec['view'],Image.open(f).convert('RGB').resize((tw,th),Image.Resampling.LANCZOS)))
  cols=2;rows=(len(tiles)+cols-1)//cols;sheet=Image.new('RGB',(cols*tw,rows*(th+25)),(24,25,27));draw=ImageDraw.Draw(sheet)
  for i,(n,im)in enumerate(tiles):
   x=i%cols*tw;y=i//cols*(th+25);sheet.paste(im,(x,y));draw.text((x+6,y+th+5),n,fill=(235,235,235))
  sheet.save(o/'contact-sheet.png')
