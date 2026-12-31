"""Real no-query gameplay. Inputs are trusted Playwright controls. The camera is observed (not written) from WebGL uniforms.
No YomichiQA, scripted pose, simulated clocks, disabled collisions or runtime data mutation. 600 s of live playing required for endurance."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
import time,os,math,json,threading,traceback,hashlib,sys,argparse
from playwright.sync_api import sync_playwright
from PIL import Image,ImageStat
P=argparse.ArgumentParser();P.add_argument('root',type=Path);P.add_argument('out',type=Path);P.add_argument('--browser',default=os.environ.get('YOMI_TEST_CHROMIUM'));P.add_argument('--url');P.add_argument('--seconds',type=float,default=600);P.add_argument('--expect-manifest');P.add_argument('--hud-sha');P.add_argument('--w',type=int,default=468);P.add_argument('--h',type=int,default=288);P.add_argument('--quest',action='store_true');P.add_argument('--north',action='store_true');P.add_argument('--dynamic',action='store_true');P.add_argument('--patrol',action='store_true',help='uninterrupted ordinary endurance without scripted tasks');P.add_argument('--compact',action='store_true',help='omit independently proven resident, capsule and merchant detours');P.add_argument('--skip-shots',action='store_true');a=P.parse_args();root=a.root.resolve();out=a.out.resolve();out.mkdir(exist_ok=True,parents=True)
R={'kind':'V5 ordinary Aki start, real rail/pump/north loop and Hoshino actor/letter/map plus >=600s foreground excluding dialogs, actual trusted input only','testApi':False,'viewport':[a.w,a.h],'expectedPlayingS':a.seconds,'errors':[],'warnings':[],'bad':[],'failed':[],'events':[],'shots':[],'http':0,'files':{},'passed':False};t0=time.monotonic()
for n in ['index.html','main.js','render.js','imports-render.mjs','kitahashi.mjs','world.json','scene.bin.gz','imports/placements.json','touch-hud.mjs','photographer-life.mjs','photographer-render.mjs','crossing.js','crossing-render.js','audio/street-interactions.js','garden-ground.mjs','manifest.sha256.json']:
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
PHOTOGRAPHER_OBS="(()=>{let p=WebGL2RenderingContext.prototype,get=p.getUniformLocation,write=p.uniform4fv,old=p.drawElements,use=p.useProgram,N=new WeakMap,tracked=new WeakSet,current=null,o=window.__photographerWitness={paletteWrites:0,draws:0,first:null,last:null,delta:0};p.getUniformLocation=function(prog,n){let l=get.apply(this,arguments);if(l&&n==='jointRows[0]'){N.set(l,true);tracked.add(prog)}return l};p.useProgram=function(v){current=v;return use.apply(this,arguments)};p.uniform4fv=function(l,x){if(N.get(l)){o.paletteWrites++;let a=Array.from(x);if(!o.first)o.first=a;o.last=a;o.delta=Math.max(o.delta,...a.map((v,i)=>Math.abs(v-o.first[i])));}return write.apply(this,arguments)};p.drawElements=function(){if(tracked.has(current))o.draws++;return old.apply(this,arguments)}})()"
try:
 with sync_playwright()as pl:
  b=pl.chromium.launch(executable_path=a.browser,headless=True,proxy=({'server':os.environ['HTTPS_PROXY']} if a.url and 'HTTPS_PROXY' in os.environ else None),args=['--no-sandbox','--no-zygote','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-watchdog']);c=b.new_context(viewport={'width':a.w,'height':a.h},device_scale_factor=1,accept_downloads=True);c.add_init_script(OBS);c.add_init_script(PHOTOGRAPHER_OBS);p=c.new_page();p.set_default_timeout(30000);p.on('pageerror',lambda e:R['errors'].append(str(e)));p.on('requestfailed',lambda v:R['failed'].append([v.failure,v.url]));p.on('console',lambda x:R['warnings'].append(x.text[:230]) if x.type=='error' or (x.type=='warning' and len(R['warnings'])<40) else None)
  observed={}
  def resp(v):
   from urllib.parse import urlsplit
   pth=urlsplit(v.url).path
   for name in R['files']:
    if pth.endswith('/'+name) and not (name.endswith('.gz') or name in ('world.json','imports/placements.json')):observed[name]=v
   R['http']+=1
   if v.status>=400:R['bad'].append([v.status,v.url])
  p.on('framenavigated',lambda f:R.setdefault('navigations',[]).append([round(time.monotonic()-t0,2),f.url]) if f==p.main_frame else None);p.on('response',resp);p.goto(url,wait_until='domcontentloaded',timeout=75000);p.wait_for_function("document.querySelector('#start:not(:disabled)')?.textContent.includes('Начать')",timeout=180000)
  event('ready',{'seconds':round(time.monotonic()-t0,2),'title':p.title()});assert p.evaluate('!window.YomichiQA');
  R['observedHTTPModuleBytes']={}
  for name,v in observed.items():
   h=hashlib.sha256(v.body()).hexdigest();R['observedHTTPModuleBytes'][name]={'status':v.status,'sha256':h,'url':v.url};assert v.status==200 and h==R['files'][name],'runtime received different bytes '+name
  for name in ('main.js','render.js','touch-hud.mjs','photographer-life.mjs','photographer-render.mjs','crossing.js'):
   assert name in R['observedHTTPModuleBytes'],'missing real HTTP runtime '+name
  if a.hud_sha:assert R['observedHTTPModuleBytes']['touch-hud.mjs']['sha256']==a.hud_sha
  if 'manifest.sha256.json'in R['files'] or a.expect_manifest:
   R['liveManifestSha']=p.evaluate("async()=>{let x=await fetch('manifest.sha256.json',{cache:'no-store'});if(!x.ok)throw Error(x.status);const h=await crypto.subtle.digest('SHA-256',await x.arrayBuffer());return Array.from(new Uint8Array(h),v=>v.toString(16).padStart(2,'0')).join('')}")
   assert R['liveManifestSha']==(a.expect_manifest or R['files']['manifest.sha256.json'])
  save();p.locator('#settings summary').click();p.locator('#arrival').select_option('aki');p.locator('#settings summary').click();p.locator('#start').click(timeout=45000);p.wait_for_function("document.querySelector('#cover').hidden&&__walkWitness.n>=2&&!!__walkWitness.f",timeout=65000);p.evaluate("async()=>{let m=await import(new URL('audio/game-audio.js',location.href));window.__audioStatus=m.statusAudio}");p.wait_for_function("__audioStatus().state==='running'&&__audioStatus().walkSeconds>0.02",timeout=60000)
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
  from walk_nav import Navigator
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
  shot('00-entry')
  if True:
   # Need the first normal warning, not a shortened fixture or forced phase.
   nav(0,-26.30,.35);rotate(0);motion(set());event('near gate',sample())
   p.wait_for_function("['warning','lowering','closed','passing'].includes(__audioStatus().crossing?.phase)",timeout=120000)
   # A normal player can ignore buzzers and try to enter. The real gate/collision must stop them while the train physically goes through.
   def railstate():return sample()
   p.wait_for_function("['closed','passing','departing'].includes(__audioStatus().crossing?.phase)",timeout=35000)
   motion({'w','Shift'});blocked=[];states=set();pass_seen=False;start=time.monotonic();hold_until=start+2.0;photoed=False
   while time.monotonic()-start<100:
    frames(2);q=railstate();phase=q['crossing']['phase'];states.add(phase);src=q['crossing']['sourceX'];blocked.append({'x':q['x'],'z':q['z'],'phase':phase,'train':q['crossing']['train'],'sourceX':src,'time':round(time.monotonic()-t0,2)});R['railSamples']=blocked;save()
    if time.monotonic()>=hold_until:motion(set())
    if phase in ('passing','departing') and q['crossing']['train']:
     pass_seen=True
     if not photoed and phase=='passing' and src is not None and abs(src)<2.0:
      shot('01a-train-passing');photoed=True
    if phase=='idle' and pass_seen:break
   motion(set());R['railObservedPhases']=sorted(states);near=[r['z'] for r in blocked if r['phase'] in ('closed','passing','departing')];R['gateNoPenetration']=bool(near and min(near)>-28.15 and min(near)<-27.0);R['trainObserved']=pass_seen
   event('rail held motion stopped by closed gate',{'noPenetration':R['gateNoPenetration'],'minZ':min(near)if near else None,'passing':pass_seen,'sourceX':[r['sourceX'] for r in blocked if r['train']][::15]});assert R['gateNoPenetration'] and pass_seen
   nav(0,-26.55,.38);nav(0,-33.5,.50);R['afterTrainCrossed']=sample()['z']<-32.75
   event('rail real wait and cross',{'noClosedGatePenetration':R['gateNoPenetration'],'passAfter':R['afterTrainCrossed'],'trainObserved':pass_seen,'minimumClosedZ':min(near)if near else None,'phases':sorted(states),'camera':sample()});assert R['afterTrainCrossed']
   shot('01-past-rail')
   for xx,zz in [(0,-38.9),(2.1,-50),(0,-61.8),(-1.15,-61.8)]:
    nav(xx,zz,.42)
    event('north east approach',sample())
   rotate(0);motion(set());p.wait_for_function("!document.getElementById('use').hidden&&document.getElementById('use').textContent.includes('прилавок')",timeout=10000);p.keyboard.press('e');event('market from normal Aki spawn',{'state':sample(),'visible':p.locator('#toast').text_content()});shot('02-north-market')
   for xx,zz in [(-8.1,-62.5),(-12.95,-60.0),(-15.35,-60.94)]:nav(xx,zz,.30)
   rotate(-math.pi/2);p.wait_for_function("!document.getElementById('use').hidden&&document.getElementById('use').textContent.includes('Подкачать')",timeout=12000)
   for j in range(3):
    p.keyboard.press('e');p.wait_for_function("j=>{let u=document.getElementById('use');return !u.hidden&&(u.textContent.includes(j+'/3')||u.textContent.includes('на месте'))}",arg=j+1,timeout=30000);event('pump stroke '+str(j+1),p.locator('#use').text_content())
   shot('03-workshop');R['pump']=True
   nav(-16.10,-60.95,.17);rotate(-math.pi/2);R['insideMoriyama']=sample()['room'];assert R['insideMoriyama']=='cycle-repair';event('physical cycle shop inside entrance',sample());shot('03a-workshop-inside');nav(-15.35,-60.94,.25)
   R['railPass']=R['gateNoPenetration'] and R['afterTrainCrossed'] and R['trainObserved'] and R['pump'] and R.get('insideMoriyama')=='cycle-repair';event('rail + pump verified',R['railPass'])
   # Return on the north lane centreline. Let ordinary crossing safety hold movement if gate is active.
   for xx,zz in [(-12.7,-59),(-12.5,-44),(-11.48,-39.67),(-6.5,-39.08),(0,-38.9),(0,-33.2),(0,-25.7),(0,0)]:
    nav(xx,zz,.50);event('north west return and old street',sample())
    if zz in (-59,-44):shot('04-north-return'+str(abs(zz)))
  if True:
   def toward_studio():
    nav(0,8.48,.40);nav(2.1,8.48,.24);walk(4.47,8.48,.14);walk(4.47,6.33,.17);rotate(0)
   def toward_shop():
    nav(4.47,8.48,.18);nav(0,8.48,.35);nav(0,23.95,.40);nav(13.6,23.05,.20);rotate(0);m=interact('карту');R['mapDecoded']=m.locator('img').evaluate('async e=>{await e.decode();return e.naturalWidth>0}');assert R['mapDecoded'];closed();event('actual Kitahashi map',True);nav(13.6,23.95,.35);nav(31.48,23.95,.40);walk(31.48,22.45,.17);rotate(0)
   toward_studio();q=sample();turnToActor=math.atan2(6.17-q['x'],-(4.96-q['z']));rotate(turnToActor);shot('05-hoshino-actor');rotate(0);d=interact('отпечатки');ask=d.get_by_role('button',name='Спросить Хосино о контактном листе',exact=True);ask.click();R['hoshinoLineBefore']=d.inner_text();assert 'лавка Сэки' in R['hoshinoLineBefore'];event('actual Hoshino conversation before pickup',R['hoshinoLineBefore'][:350]);d.get_by_role('button',name='Посмотреть отпечаток',exact=True).click();d.locator('button').first.click();ask.click();R['hoshinoLineAfter']=d.inner_text();assert 'найду негатив' in R['hoshinoLineAfter'];event('actual Hoshino conversation after pickup',R['hoshinoLineAfter'][:350]);assert p.evaluate("JSON.parse(localStorage.getItem('yomichi.aki.keepsakes.v1')||'{}').photo");event('physical photo collection',d.inner_text()[:350]);closed();shot('01-photo-studio');toward_shop();d=interact('хозяйке');d.get_by_role('button',name='Сверить снимок с витриной',exact=True).click();d.get_by_role('button',name='Оставить хозяйке дубликат',exact=True).click();event('delivered duplicate',d.inner_text()[:350]);closed();shot('02-shop')
   nav(31.48,23.95,.4);nav(0,23.95,.4);toward_studio();d=interact('отпечатки');d.get_by_role('button',name='Убрать подписанный отпечаток в конверт',exact=True).click();event('completed postcard',d.inner_text()[:350]);closed();R['story']=p.evaluate("JSON.parse(localStorage.getItem('yomichi.kitahashi.postcard.1'))");assert R['story']['completed'] and R['story']['delivered'];p.keyboard.press('j');p.wait_for_selector('dialog[open]');event('walk diary finished',p.locator('dialog[open]').inner_text());closed();R['letterPass']=R['story']['completed'];event('letter regression verified',R['letterPass'])
  # No injected coordinates. Continue actual outdoor route, using static nav and real keyboard while keeping the same browser context.
  nav(4.47,8.48,.26);nav(0,8.48,.5);nav(0,23.95,.5)
  i=0
  while sample()['foregroundRendered']<a.seconds:
   outdoor=[(12,23.95),(55.5,23.95),(12,23.95),(0,23.95),(0,-20.3),(0,23.95)]
   for x,z in outdoor:
    try:nav(x,z,.68)
    except RuntimeError as e:
     # Failed source-planned route is not a crash. Report, then use the next connected waypoint.
     event('outdoor route detour',str(e));motion(set());frames(3)
    event('live endurance waypoint',sample());i+=1
    if i%6==2:shot('patrol-'+str(i))
    if sample()['foregroundRendered']>=a.seconds:break
  R['skinWitness']=p.evaluate("(()=>{let q=window.__photographerWitness;return {paletteWrites:q.paletteWrites,draws:q.draws,maxJointDelta:q.delta}})()");R['hoshinoPass']=bool(R.get('hoshinoLineBefore') and R.get('hoshinoLineAfter') and R['skinWitness']['draws']>0 and R['skinWitness']['maxJointDelta']>.01)
  R['targetPass']=R['railPass'] and R['letterPass'] and R['hoshinoPass'] and R.get('mapDecoded') and sample()['foregroundRendered']>=a.seconds
  pause_resume()
  motion(set());R['final']=sample();R['eventsTrusted']=p.evaluate('__walkWitness.input.every(k=>k[1])');R['glLost']=p.evaluate("document.querySelector('canvas').getContext('webgl2').isContextLost()");R['glError']=p.evaluate("document.querySelector('canvas').getContext('webgl2').getError()");R['audio']=p.evaluate('__audioStatus()');R['actualRenderer']=p.evaluate("()=>{let g=document.querySelector('canvas').getContext('webgl2'),q=g.getExtension('WEBGL_debug_renderer_info');return q?g.getParameter(q.UNMASKED_RENDERER_WEBGL):'undisclosed'}");shot('99-finish');R['passed']=bool(not(R['errors'] or R['bad'] or R['failed'] or R['final']['lost'] or R['glLost'] or R['glError']) and R['eventsTrusted'] and len(R.get('navigations',[]))==1 and R['targetPass'] and R['final']['m']>180 and R['final']['foregroundRendered']>=a.seconds);event('finished',R['passed']);b.close()
except BaseException as e:
 R['exception']=str(e);save();traceback.print_exc();raise
finally:save();s.shutdown()
