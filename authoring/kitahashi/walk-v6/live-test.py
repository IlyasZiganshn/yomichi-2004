from pathlib import Path
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright
import argparse,threading,time,json,math,hashlib,os
p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('out',type=Path);a=p.parse_args();root=a.root.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
class H(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
s=ThreadingHTTPServer(('127.0.0.1',0),partial(H,directory=str(root)));threading.Thread(target=s.serve_forever,daemon=True).start();url=f'http://127.0.0.1:{s.server_port}/'
r={'passed':False,'errors':[],'failed':[],'http':[],'events':[],'renderer':None}
obs="""(()=>{let gl=WebGL2RenderingContext.prototype,get=gl.getUniformLocation,put=gl.uniform3fv,m=new WeakMap;window.__witness={eye:null,eyes:[],events:[]};gl.getUniformLocation=function(...args){let l=get.apply(this,args);if(l&&args[1]==='eye')m.set(l,true);return l};gl.uniform3fv=function(l,a){if(m.has(l)){let p=Array.from(a.slice(0,3));__witness.eye=p;__witness.eyes.push([performance.now(),...p]);if(__witness.eyes.length>2500)__witness.eyes.shift()}return put.apply(this,arguments)};for(const k of ['keydown','keyup','pointerdown','pointerup'])document.addEventListener(k,e=>__witness.events.push([k,e.isTrusted,e.code||e.pointerType]),true)})()"""
try:
 with sync_playwright() as w:
  b=w.chromium.launch(executable_path=os.environ.get('YOMI_TEST_CHROMIUM','/usr/bin/chromium'),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist'])
  c=b.new_context(viewport={'width':468,'height':288},accept_downloads=True);c.add_init_script(obs);page=c.new_page();page.on('pageerror',lambda e:r['errors'].append(str(e)));page.on('requestfailed',lambda q:r['failed'].append([q.url,q.failure]));page.on('response',lambda e:r['http'].append([e.status,e.url]));page.goto(url,wait_until='domcontentloaded');page.wait_for_function("!document.querySelector('#start').disabled",timeout=90000);assert page.locator('#headbob').is_checked();page.locator('#start').click();page.wait_for_function("document.querySelector('#cover').hidden && __witness.eye",timeout=40000)
  def get():return page.evaluate("async()=>({p:(await import('./audio/game-audio.js')).statusAudio().player,eye:__witness.eye,n:__witness.eyes.length})")
  def walk(seconds=5):
   first=get();samples=[];page.keyboard.down('w')
   t=time.monotonic()
   try:
    while time.monotonic()-t<seconds:
     page.wait_for_timeout(140);samples.append(get())
   finally:page.keyboard.up('w')
   last=get();return {'first':first,'last':last,'samples':samples,'distance':math.hypot(last['p']['x']-first['p']['x'],last['p']['z']-first['p']['z'])}
  page.wait_for_timeout(1200);r['withBob']=walk(6);assert r['withBob']['distance']>.5,r['withBob']['distance']
  ys=[p['eye'][1] for p in r['withBob']['samples'] if p['eye']];r['bobYRange']=max(ys)-min(ys);assert r['bobYRange']>.008
  page.wait_for_timeout(1200);r['standing']=get();r['standingEyeY']=r['standing']['eye'][1];assert abs(r['standingEyeY']-1.605)<.006
  with page.expect_download(timeout=25000) as f: page.keyboard.press('p')
  f.value.save_as(str(out/'ordinary-p.png'))
  # Pause and change user-visible setting, then continue actual controls.
  page.keyboard.press('Escape');page.wait_for_selector('#cover',state='visible');page.locator('#settings summary').click();page.locator('#headbob').uncheck();page.locator('#start').click();page.wait_for_function("document.querySelector('#cover').hidden");page.wait_for_timeout(500)
  r['withoutBob']=walk(5);assert r['withoutBob']['distance']>.5;ys=[p['eye'][1] for p in r['withoutBob']['samples'] if p['eye']];r['disabledYRange']=max(ys)-min(ys);assert r['disabledYRange']<.004
  r['renderer']=page.evaluate("()=>{const g=document.querySelector('canvas').getContext('webgl2'),d=g.getExtension('WEBGL_debug_renderer_info');return {name:d?g.getParameter(d.UNMASKED_RENDERER_WEBGL):'unknown',error:g.getError(),lost:g.isContextLost()}}")
  r['trusted']=page.evaluate("__witness.events.every(e=>e[1])");r['peopleRequests']=[x for x in r['http'] if any(k in x[1] for k in ['/imports/residents/','resident-render','photographer-render','resident-life','photographer-life'])];assert not r['peopleRequests'];assert r['trusted'] and not r['errors'] and not r['failed'] and not r['renderer']['error'] and not r['renderer']['lost'];r['passed']=True;b.close()
finally:
 s.shutdown();(out/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2))
print({k:r[k] for k in ['passed','bobYRange','disabledYRange','standingEyeY','peopleRequests','renderer']})
