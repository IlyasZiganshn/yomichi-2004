import os
"""Real no-query gameplay. Inputs are trusted Playwright controls. The camera is observed (not written) from WebGL uniforms.
No YomichiQA, scripted pose, simulated clocks, disabled collisions or runtime data mutation. 600 s of live playing required for endurance."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
import time,os,math,json,threading,traceback,hashlib,sys,argparse
from playwright.sync_api import sync_playwright
from PIL import Image,ImageStat
P=argparse.ArgumentParser();P.add_argument('root',type=Path);P.add_argument('out',type=Path);P.add_argument('--browser',default=os.environ.get('CHROMIUM_EXECUTABLE') or None);P.add_argument('--url');P.add_argument('--seconds',type=float,default=600);P.add_argument('--w',type=int,default=468);P.add_argument('--h',type=int,default=288);P.add_argument('--quest',action='store_true');P.add_argument('--north',action='store_true');P.add_argument('--dynamic',action='store_true');P.add_argument('--focus',choices=('rail','letter'),required=True);P.add_argument('--patrol',action='store_true',help='uninterrupted ordinary endurance without scripted tasks');P.add_argument('--compact',action='store_true',help='omit independently proven resident, capsule and merchant detours');P.add_argument('--skip-shots',action='store_true');a=P.parse_args();root=a.root.resolve();out=a.out.resolve();out.mkdir(exist_ok=True,parents=True)
R={'kind':'focused ordinary entry with visible Aki arrival selection, physically held controls; public audio status read-only','testApi':False,'viewport':[a.w,a.h],'expectedPlayingS':a.seconds,'errors':[],'warnings':[],'bad':[],'failed':[],'events':[],'shots':[],'http':0,'files':{},'passed':False};t0=time.monotonic()
for n in ['index.html','main.js','render.js','imports-render.mjs','kitahashi.mjs','world.json','scene.bin.gz','imports/placements.json']:
 if (root/n).is_file():R['files'][n]=hashlib.sha256((root/n).read_bytes()).hexdigest()
def event(name,detail=None):
 j={'event':name,'t':round(time.monotonic()-t0,2)}
 if detail is not None:j['value']=detail
 R['events'].append(j);print(j,flush=True);save()
def save():R['wallSeconds']=round(time.monotonic()-t0,2);(out/'report.json').write_text(json.dumps(R,ensure_ascii=False,indent=2))
class H(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
s=ThreadingHTTPServer(('127.0.0.1',0),partial(H,directory=str(root)));threading.Thread(target=s.serve_forever,daemon=True).start();url=a.url or f'http://127.0.0.1:{s.server_port}/';assert '?' not in url
OBS="""
(()=>{let ctx=WebGL2RenderingContext.prototype,locations=new WeakMap, get=ctx.getUniformLocation,put=ctx.uniform3fv, v3=ctx.uniform3f;let state={p:null,f:null,last:null,t:-1,dt:0,usable:0,maxGap:0,seq:0,consumed:-1,n:0,m:0,lost:0,input:[],pMin:[1e6,1e6],pMax:[-1e6,-1e6]};window.__walkWitness=state;ctx.getUniformLocation=function(prog,name){let loc=get.apply(this,arguments);if(loc&&(name==='eye'||name==='fw'||name==='origin'))locations.set(loc,name);return loc};ctx.uniform3fv=function(loc,val){let n=locations.get(loc);if(n==='eye')state.p=[val[0],val[1],val[2]];if(n==='fw'){state.f=[val[0],val[1],val[2]];state.seq++;}return put.apply(this,arguments)};ctx.uniform3f=function(loc,x,y,z){if(locations.get(loc)==='origin'&&x>15&&z>20&&z<28)state.resident=[x,y,z];return v3.apply(this,arguments)};let last=null;function sample(t){let live=document.querySelector('#cover')?.hidden===true,modal=document.querySelector('dialog[open]');if(live&&!modal&&state.p&&state.f&&state.consumed!==state.seq){state.consumed=state.seq;if(state.last&&state.t>0){let q=window.__audioStatus?.().player;if(q){let d=Math.hypot(q.x-state.last[0],q.z-state.last[1]);state.m+=d;}let gap=(t-state.t)/1000;state.maxGap=Math.max(state.maxGap,gap);state.dt+=gap;state.usable+=Math.min(2,gap)}let q=window.__audioStatus?.().player||{x:state.p[0],z:state.p[2]};state.last=[q.x,q.z];state.pMin=[Math.min(state.pMin[0],q.x),Math.min(state.pMin[1],q.z)];state.pMax=[Math.max(state.pMax[0],q.x),Math.max(state.pMax[1],q.z)];state.n++;state.t=t;}else if(!live||modal){state.t=-1;state.last=null}requestAnimationFrame(sample)}requestAnimationFrame(sample);document.addEventListener('webglcontextlost',()=>state.lost++,true);document.addEventListener('keydown',e=>{if(!e.repeat)state.input.push([e.code,e.isTrusted])},true)})()
"""
try:
 with sync_playwright()as pl:
  b=pl.chromium.launch(executable_path=a.browser,headless=True,proxy=({'server':os.environ['HTTPS_PROXY']} if a.url and 'HTTPS_PROXY' in os.environ else None),args=['--no-sandbox','--no-zygote','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-watchdog']);c=b.new_context(viewport={'width':a.w,'height':a.h},device_scale_factor=1,accept_downloads=True);c.add_init_script(OBS);c.add_init_script("""(()=>{let p=WebGL2RenderingContext.prototype,get=p.getUniformLocation,write=p.uniform4fv,old=p.drawElements,use=p.useProgram,N=new WeakMap,tracked=new WeakSet,current=null,o=window.__photographerWitness={paletteWrites:0,draws:0,first:null,last:null,delta:0};p.getUniformLocation=function(prog,n){let l=get.apply(this,arguments);if(l&&n==='jointRows[0]'){N.set(l,true);tracked.add(prog)}return l};p.useProgram=function(v){current=v;return use.apply(this,arguments)};p.uniform4fv=function(l,x){if(N.get(l)){o.paletteWrites++;let a=Array.from(x);if(!o.first)o.first=a;o.last=a;o.delta=Math.max(o.delta,...a.map((v,i)=>Math.abs(v-o.first[i])));}return write.apply(this,arguments)};p.drawElements=function(){if(tracked.has(current))o.draws++;return old.apply(this,arguments)}})()""");p=c.new_page();p.set_default_timeout(30000);p.on('pageerror',lambda e:R['errors'].append(str(e)));p.on('requestfailed',lambda v:R['failed'].append([v.failure,v.url]));p.on('console',lambda x:R['warnings'].append(x.text[:230]) if x.type=='error' or (x.type=='warning' and len(R['warnings'])<40) else None)
  def resp(v):
   R['http']+=1
   if v.status>=400:R['bad'].append([v.status,v.url])
  p.on('framenavigated',lambda f:R.setdefault('navigations',[]).append([round(time.monotonic()-t0,2),f.url]) if f==p.main_frame else None);p.on('response',resp);p.goto(url,wait_until='domcontentloaded',timeout=75000);p.wait_for_function("document.querySelector('#start:not(:disabled)')?.textContent.includes('Начать')",timeout=180000)
  event('ready',{'seconds':round(time.monotonic()-t0,2),'title':p.title()});assert p.evaluate('!window.YomichiQA');p.locator('#settings summary').click();p.locator('#arrival').select_option('aki');p.locator('#settings summary').click();p.locator('#start').click(timeout=45000);p.wait_for_function("document.querySelector('#cover').hidden&&__walkWitness.n>=2&&!!__walkWitness.f",timeout=65000);p.evaluate("async()=>{let m=await import(new URL('audio/game-audio.js',location.href));window.__audioStatus=m.statusAudio}");p.wait_for_function("__audioStatus().state==='running'&&__audioStatus().walkSeconds>0.02",timeout=60000)
  def sample():return p.evaluate("()=>{let s=__walkWitness,a=__audioStatus(),q=a.player;return {x:q.x,y:q.y,z:q.z,yaw:q.yaw,room:a.room,crossing:a.crossing,resident:s.resident||null,n:s.n,m:s.m,live:s.dt,foregroundRendered:s.usable,worstFrameGap:s.maxGap,lost:s.lost,pMin:s.pMin,pMax:s.pMax,playing:document.getElementById('cover').hidden,action:document.querySelector('#use').hidden?null:document.querySelector('#use').textContent}}")
  event('started',sample());held=set()
  def motion(want):
   global held
   for k in sorted(held-want):p.keyboard.up(k)
   for k in sorted(want-held):p.keyboard.down(k)
   held=set(want)
  def frames(n=2):
   p.evaluate("(n)=>new Promise(r=>{let i=0;function f(){if(++i>=n)r();else requestAnimationFrame(f)};requestAnimationFrame(f)})",n)
  def shot(label):
   if a.skip_shots:return
   motion(set())
   with p.expect_download(timeout=70000)as dl:p.keyboard.press('p')
   q=out/(label+'.png');dl.value.save_as(str(q));im=Image.open(q).convert('RGB');st=ImageStat.Stat(im.resize((48,28))).stddev;assert max(st)>5,'blank photo';R['shots'].append([label,im.size,q.stat().st_size,hashlib.sha256(q.read_bytes()).hexdigest(),sample()]);save()
  def walk(x,z,tol=.55,max_seconds=100):
   q=sample();start=time.monotonic();lastgood=start;best=1e5;progress=0;print('walking to',x,z,'from',q['x'],q['z'],flush=True)
   while True:
    dx=x-q['x'];dz=z-q['z'];d=math.hypot(dx,dz)
    if d<tol:break
    if d<best-.14:best=d;lastgood=time.monotonic()
    if time.monotonic()-progress>15:
     progress=time.monotonic();R['heartbeat']=q;save();print('moving',round(q['x'],2),round(q['z'],2),'towards',x,z,'d=',round(d,2),flush=True)
    if time.monotonic()-start>max_seconds or time.monotonic()-lastgood>(95 if -33<q['z']<-26 and abs(q['x'])<4.0 else 26):
     motion(set());event('failed waypoint',{'target':[x,z],'actual':q});raise RuntimeError('walk stalled before '+str((x,z)))
    bearing=math.atan2(dx,-dz);error=(bearing-q['yaw']+math.pi)%(2*math.pi)-math.pi
    if abs(error)>.16:
     motion(set());rotate(bearing);q=sample();continue
    want={'w'}
    if d>3:want.add('Shift')
    if d<.85:want.add('c')
    motion(want);frames(2 if d>2.5 else 1);q=sample()
   motion(set());return sample()
  def rotate(yaw):
   for i in range(180):
    q=sample();d=(yaw-q['yaw']+math.pi)%(2*math.pi)-math.pi
    if abs(d)<.13:break
    motion({'ArrowRight' if d>0 else 'ArrowLeft'});frames(3 if abs(d)>.8 else 1);motion(set())
   q=sample();assert abs((yaw-q['yaw']+math.pi)%(2*math.pi)-math.pi)<.25, 'Keyboard turning did not align player'
  sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'qa-independent'));from walk_nav import Navigator
  navigator=Navigator(json.loads((root/'world.json').read_text()),margin=.36)
  def nav(x,z,tol=.30):
   v=sample();route=navigator.route([v['x'],v['z']],[x,z]);event('planned walk toward '+str([x,z]),route)
   for xx,zz in route:walk(xx,zz,tol,max_seconds=180)
  def pause_resume():
   motion(set());p.keyboard.press('Escape');p.wait_for_function("!document.getElementById('cover').hidden");assert 'Продолжить' in p.locator('#start').inner_text();p.locator('#start').click(timeout=45000);p.wait_for_function("document.getElementById('cover').hidden");frames(2);event('pause/resume',sample())
  def interact(label):
   motion(set());p.wait_for_function("s=>!document.getElementById('use').hidden&&document.getElementById('use').textContent.includes(s)",arg=label,timeout=12000);p.keyboard.press('e');p.wait_for_selector('dialog[open]',timeout=12000);txt=p.locator('dialog[open]').inner_text();event('trusted E: '+label,{'camera':sample(),'text':txt[:260]});return p.locator('dialog[open]')
  def closed():
   p.keyboard.press('Escape');p.wait_for_function("!document.querySelector('dialog[open]')")

  nav(0,8.48,.40);nav(2.1,8.48,.24);walk(4.47,8.48,.14);walk(4.47,6.12,.17);rotate(1.08)
  frames(2);shot('01-hoshino-counter');d=interact('отпечатки');d.get_by_role('button',name='Спросить Хосино о контактном листе',exact=True).click();R['line']=d.inner_text();assert 'лавка Сэки' in R['line'];d.get_by_role('button',name='Посмотреть отпечаток',exact=True).click();d.locator('button').first.click();R['inventory']=p.evaluate("JSON.parse(localStorage.getItem('yomichi.aki.keepsakes.v1')||'{}')");d.get_by_role('button',name='Спросить Хосино о контактном листе',exact=True).click();assert 'найду негатив' in d.inner_text();closed();frames(2);shot('02-receipt');
  R['skinWitness']=p.evaluate("(()=>{let q=window.__photographerWitness;return {paletteWrites:q.paletteWrites,draws:q.draws,maxJointDelta:q.delta}})()");R['contextLost']=p.evaluate("document.querySelector('canvas').getContext('webgl2').isContextLost()");R['glError']=p.evaluate("document.querySelector('canvas').getContext('webgl2').getError()");R['eventsTrusted']=p.evaluate('__walkWitness.input.every(k=>k[1])');R['final']=sample()
  R['passed']=bool(R['skinWitness']['draws']>0 and R['skinWitness']['maxJointDelta']>.01 and R['inventory']['photo'] and not(R['bad'] or R['failed'] or R['errors'] or R['contextLost'] or R['glError']) and R['eventsTrusted'] and R['final']['m']>7);event('Hoshino ordinary review',R['passed']);b.close()
except BaseException as e:
 R['exception']=str(e);save();traceback.print_exc();raise
finally:save();s.shutdown()
