#!/usr/bin/env python3
import os
"""V4 actual ordinary play; exact surface-GI isolation and matched street captures.

The first browser opens ordinary no-query URL and obtains a P screenshot after
trusted keyboard movement; no camera API. The second browser opens the existing
QA camera at fixed exposure. Each browser closes before the next launches.
"""
import argparse,sys,time,json,hashlib,threading,math,base64,functools,shutil
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
from PIL import Image,ImageStat,ImageDraw
P=argparse.ArgumentParser();P.add_argument('dist',type=Path);P.add_argument('out',type=Path);P.add_argument('--w',type=int,default=672);P.add_argument('--h',type=int,default=378);P.add_argument('--reference',type=Path);P.add_argument('--gi-off',type=Path,help='new isolated private comparison copy; only one metadata marker removed');P.add_argument('--diagnostic-no-surface',action='store_true',help='explicit unvalidated surface field excluded; runtime SH-only diagnostic, not release');P.add_argument('--views',help='comma-separated subset of named diagnostic views');P.add_argument('--browser',default=os.environ.get('CHROMIUM_EXECUTABLE') or None);a=P.parse_args()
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
 ('hoshino-workroom',[4.50,6.45,.84,-.085],False),
 ('hinata-front',[.20,-7.055,1.570796,-.065],True),
 ('kikuya-front',[-.20,-2.42,-1.570796,-.065],True),
 ('imai-front',[-.20,7.135,-1.570796,-.035],True),
 ('arakawa-front',[-.20,-8.245,-1.570796,-.035],True),
 ('rail',[-.65,-25.25,.05,-.035],True)]
if a.views:
 wants=set(a.views.split(','));assert wants and wants<={n for n,_,_ in POSES};POSES=[z for z in POSES if z[0]in wants]
assert not (a.diagnostic_no_surface and a.gi_off), 'Already SH fallback diagnostic'
ARGS=['--no-sandbox','--no-zygote','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-watchdog']
report={'viewport':[W,H],'renderer':'Chromium WebGL2 SwiftShader (software texture tier; not user hardware)','diagnosticNoSurface':a.diagnostic_no_surface,'ordinary':None,'candidate':[],'reference':[],'giOff':[],'surfaceIsolation':None,'errors':[],'failed':[],'bad':[],'warnings':[],'http':0,'passed':False}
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
  start=read();p.keyboard.down('w');p.wait_for_timeout(2000);p.keyboard.up('w')
  p.wait_for_function("(origin)=>Math.hypot(__visAudio().player.x-origin.x,__visAudio().player.z-origin.z)>.35",arg=start['player'],timeout=15000)
  after=read();p.wait_for_timeout(300)
  with p.expect_download(timeout=90000) as dl:p.keyboard.press('p')
  f=o/'ordinary-P.png';dl.value.save_as(str(f));z=verify_png(f)
  report['ordinary']={'start':start,'after':after,'moveMetres':math.hypot(after['player']['x']-start['player']['x'],after['player']['z']-start['player']['z']),'readySeconds':load,'image':z}
  assert after['playing'] and after['lost']==0 and ['KeyW',True]in after['input']
  save();print('Ordinary trusted Start/W/P',report['ordinary']['moveMetres'],'m',z['dimensions'],flush=True)
 finally:b.close();s.shutdown()
def isolated_gi_off(path):
 # A fresh local copy; source candidate and every non-marker byte untouched.
 # Copies (not writable hardlinks) avoid accidental mutations in frozen release.
 assert not path.exists() and path.resolve()!=r
 shutil.copytree(r,path)
 q=path/'imports/placements.json';j=json.loads(q.read_bytes());on=json.loads((r/'imports/placements.json').read_bytes());assert j==on and 'surfaceGI'in j
 marker=j.pop('surfaceGI');q.write_text(json.dumps(j,ensure_ascii=False,separators=(',',':')))
 original={v.relative_to(r)for v in r.rglob('*')if v.is_file()};cloned={v.relative_to(path)for v in path.rglob('*')if v.is_file()};assert original==cloned
 changed=[];total=0
 def digest(p):
  h=hashlib.sha256()
  with p.open('rb') as f:
   for x in iter(lambda:f.read(1<<20),b''):h.update(x)
  return h.hexdigest()
 for rel in sorted(original):
  total+=(r/rel).stat().st_size
  if digest(r/rel)!=digest(path/rel):changed.append(str(rel))
 assert changed==['imports/placements.json'] and j=={k:v for k,v in on.items()if k!='surfaceGI'}
 report['surfaceIsolation']={'changedFiles':changed,'sourceFiles':len(original),'sourceBytes':total,'removedMarker':marker}
 save();return path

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
   if kind=='candidate':
    if a.diagnostic_no_surface:assert field and not field['active'] and field['vertices']==0,(name,field)
    else:assert field and field['active'] and field['vertices']>0 and field['matchedRows']==field['rows'],(name,field)
   if kind=='giOff':assert field and not field['active'] and field['vertices']==0,(name,field)
   rec={'view':name,'camera':pose,'matchedOldScene':isMatched,'lockedExposure':q['state'].get('lockExposure'),'deviceTier':d['imports']['textureStorage'],'image':im,'drawSeconds':round(time.monotonic()-t,3),'renderer':d}
   report[kind].append(rec);save();print(kind,name,'size',im['dimensions'],'tri',d['imports']['visibleTriangles'],'secs',rec['drawSeconds'],flush=True)
 finally:b.close();s.shutdown()
try:
 with sync_playwright() as pw:
  ordinary(pw)
  matched(pw,r,'candidate')
  if a.reference:matched(pw,a.reference.resolve(),'reference')
  if a.gi_off:
   matched(pw,isolated_gi_off(a.gi_off.resolve()),'giOff')
   import numpy as np
   diffs=[]
   for name,_,_ in POSES:
    x=np.asarray(Image.open(o/'candidate'/(name+'.png')).convert('RGB'),dtype=np.float32);y=np.asarray(Image.open(o/'giOff'/(name+'.png')).convert('RGB'),dtype=np.float32);assert x.shape==y.shape
    delta=np.abs(x-y);d=np.maximum.reduce(delta,axis=2);l=x@np.array([.2126,.7152,.0722]);z=y@np.array([.2126,.7152,.0722]);dif=l-z
    diffs.append({'view':name,'differentPixels':int((d>0).sum()),'fractionPixelsDeltaGT3':float((d>3).mean()),'meanAbsRGB8':float(delta.mean()),'lumaDeltaMean':float(dif.mean()),'maxRGB8':int(d.max())})
   report['surfaceIsolation']['matchedViews']=diffs
   assert any(q['fractionPixelsDeltaGT3']>.005 for q in diffs if q['view'] in {'hoshino-front','hinata-front','kikuya-front','merchant','gate'}),'Measured field did not alter any target surface in actual rendered images.'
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
