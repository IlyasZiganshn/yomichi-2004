"""Normal entry and keyboard only; diagnostic build has stale R21 lighting,
so this verifies physical movement/collisions, not lighting or final release."""
import sys,time,json,threading,http.server,base64,math,mimetypes
from pathlib import Path
from playwright.sync_api import sync_playwright
mimetypes.add_type('text/javascript','.mjs');mimetypes.add_type('text/javascript','.js')
root=Path('r22-south').resolve();out=Path('r22-bake/ordinary-diagnostic');out.mkdir(exist_ok=True)
GOALS=json.load(open('perimeter-r22/ordinary-route-goals.json'))['goals']
class H(http.server.SimpleHTTPRequestHandler):
 extensions_map={**http.server.SimpleHTTPRequestHandler.extensions_map,'.mjs':'text/javascript','.js':'text/javascript'}
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(root),**kw)
 def log_message(self,*args):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start()
res={'scope':'local R22 geometry and support diagnostic, actual normal keyboard, old physical lighting intentionally not acceptance','goals':len(GOALS),'passed':[],'trajectory':[]}
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',headless=True,args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage','--disable-gpu-sandbox'])
 page=b.new_page(viewport={'width':640,'height':400},device_scale_factor=1);errs=[];http=[];page.on('pageerror',lambda e:errs.append(str(e)));page.on('console',lambda m:errs.append(m.text)if m.type=='error' else None);page.on('response',lambda r:http.append((r.status,r.url))if r.status>=400 else None)
 page.add_init_script("window.__loss=[];document.addEventListener('webglcontextlost',e=>window.__loss.push('lost'),true)")
 t=time.monotonic();page.goto(f'http://127.0.0.1:{srv.server_port}/',wait_until='domcontentloaded',timeout=60000)
 held=set()
 def keys(wanted):
  global held
  for k in held-wanted:page.keyboard.up(k)
  for k in wanted-held:page.keyboard.down(k)
  held=set(wanted)
 try:
  page.wait_for_function("document.querySelector('#start')?.textContent.includes('Начать прогулку') && !document.querySelector('#start').disabled",timeout=240000)
  page.locator('#start').click();page.evaluate("async()=>{const m=await import('./audio/game-audio.js');window.__r22Audio=m.statusAudio}")
  page.wait_for_function("typeof __r22Audio==='function' && __r22Audio().state==='running' && __r22Audio().walkSeconds>0 && document.querySelector('#cover').hidden",timeout=120000)
  def read():return page.evaluate("()=>({p:__r22Audio().player,walk:__r22Audio().walkSeconds,ready:__r22Audio().ready,expected:__r22Audio().expected,playing:document.querySelector('#cover').hidden&&!document.hidden,loss:window.__loss.slice()})")
  a=read();print('START real ordinary',a,flush=True);res['bootSeconds']=time.monotonic()-t;begin=time.monotonic();lastLog=0;lastPhoto=None;goal=0;prev=a['p'];moved=0;lastMove=begin;lastGroundMark=None
  while goal<len(GOALS) and time.monotonic()-begin<720:
   a=read();pos=a['p'];assert a['playing'] and not a['loss'],a
   d=math.hypot(pos['x']-prev['x'],pos['z']-prev['z']);moved+=d
   if d>.025:lastMove=time.monotonic()
   prev=pos
   g=GOALS[goal];dx=g['x']-pos['x'];dz=g['z']-pos['z'];distance=math.hypot(dx,dz)
   if distance<.29:
    res['passed'].append({'goal':goal,'x':pos['x'],'z':pos['z'],'y':pos.get('y'),'section':g['section'],'elapsed':time.monotonic()-begin});goal+=1
    if g['section']!=lastPhoto:
     keys(set());page.screenshot(path=str(out/('section-'+str(goal)+'.png')),timeout=120000);lastPhoto=g['section'];print('SECTION',g['section'],goal,round(moved,2),flush=True)
    continue
   target=math.atan2(dx,-dz);err=(target-pos['yaw']+math.pi)%(2*math.pi)-math.pi;wanted=set()
   if err>.12:wanted.add('ArrowRight')
   if err<-.12:wanted.add('ArrowLeft')
   if abs(err)<.32:
    wanted.add('w')
    if distance>1.15 and abs(err)<.18:wanted.add('Shift')
   keys(wanted);page.wait_for_timeout(90)
   now=time.monotonic()
   if now-lastLog>3:
    e={'t':now-begin,'goal':goal,'x':pos['x'],'z':pos['z'],'y':pos.get('y'),'yaw':pos['yaw'],'distance':distance,'moved':moved};res['trajectory'].append(e);print('MOVE',goal,round(distance,2),round(moved,2),round(pos['x'],3),round(pos['z'],3),round(pos.get('y',0),3),flush=True);lastLog=now
    (out/'progress.json').write_text(json.dumps(res,indent=2))
   if abs(err)<.35 and now-lastMove>18:
    keys(set());page.screenshot(path=str(out/'blocked.png'),timeout=120000);raise RuntimeError(('no actual movement toward goal',goal,g,pos,err))
   assert not errs and not http,(errs,http)
  keys(set());res.update(seconds=time.monotonic()-begin,metres=moved,actualGoalCount=goal,final=read(),errors=errs,httpErrors=http,gl=page.evaluate("()=>{const g=document.querySelector('#world').getContext('webgl2');return {error:g.getError(),lost:g.isContextLost()}}"))
  print('RESULT',res['actualGoalCount'],res['metres'],res['seconds'],flush=True);assert goal==len(GOALS) and not res['gl']['error'] and not res['gl']['lost'] and res['final']['ready']==47
 except Exception as e:
  print('FAIL',repr(e),page.locator('#status').inner_text(),errs,http,flush=True);res['failure']=repr(e);res['errors']=errs;res['httpErrors']=http;raise
 finally:
  keys(set());b.close();(out/'report.json').write_text(json.dumps(res,indent=2,default=str))
srv.shutdown()
