from playwright.sync_api import sync_playwright
from pathlib import Path
import threading,http.server,functools,time,json,math
PORT=8771
class Handler(http.server.SimpleHTTPRequestHandler):
 def log_message(self,format,*args):
  if args and len(args)>1 and str(args[1]).startswith(('4','5')):super().log_message(format,*args)
serve=http.server.ThreadingHTTPServer(('127.0.0.1',PORT),functools.partial(Handler,directory='r9'));threading.Thread(target=serve.serve_forever,daemon=True).start()
URL=f'http://127.0.0.1:{PORT}/';out=Path('r11-qa');out.mkdir(exist_ok=True);report={};errors=[];badHTTP=[];logs=[]
CAPTURE="""(()=>{const orig=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...args){const x=orig.call(this,t,...args);if(this.id==='world'&&t==='webgl2'&&x){window.testGL=x;window.testExt=x.getExtension('WEBGL_lose_context')||window.testExt;}return x};window.documentToken=Math.random()})();"""
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/tmp/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-gpu-sandbox'])
 def make(extra=''):
  ctx=b.new_context(viewport={'width':640,'height':360});q=ctx.new_page();q.add_init_script(CAPTURE+extra)
  q.on('pageerror',lambda e:errors.append(str(e)));q.on('response',lambda r:badHTTP.append([r.status,r.url]) if r.status>=400 else None)
  q.on('console',lambda m:logs.append([m.type,m.text[:240]]) if m.type in ['warning','error'] else None)
  return ctx,q
 def awaitReady(q,label,timeout=200000):
  q.wait_for_function("document.querySelector('#status')?.textContent.includes('Можно идти.')&&!document.querySelector('#start').disabled",timeout=timeout)
  q.wait_for_function("window.testGL&&!window.testGL.isContextLost()",timeout=5000)
  d=q.evaluate("({url:location.href,token:window.documentToken,status:document.querySelector('#status').textContent,errors:window.testGL.getError(),qa:window.YomichiQA?.state(),canvas:[document.querySelector('#world').width,document.querySelector('#world').height]})")
  print(label,'READY',d['url'],d['status'],d['errors'],d['qa']['renderer']['imports']['textureStorage'] if d['qa'] else '',flush=True)
  assert d['errors']==0 and ('gpu=compat' not in d['url'])
  q.screenshot(path=str(out/(label+'-menu.png')));return d
 def walk(q,label,state=None):
  q.locator('#start').click();q.wait_for_function("document.querySelector('#cover').hidden",timeout=15000)
  q.keyboard.down('w');q.wait_for_timeout(1300);q.keyboard.up('w');q.wait_for_timeout(400)
  q.screenshot(path=str(out/(label+'-walk.png')))
  if state and state['qa']:
   e=q.evaluate("window.YomichiQA.state()");s=state['qa'];d=math.hypot(e['x']-s['x'],e['z']-s['z'])
   print(label,'WALK',d,'GPU',e['renderer']['glError'],'models',e['renderer']['imports']['models'],flush=True)
   assert d>.01 and e['renderer']['glError']==0 and not e['renderer']['contextLost'] and e['renderer']['imports']['models']==139
   return d,e
  assert q.evaluate("window.testGL.getError()")==0;return None,None
 # Ordinary entry and real restored context: same document, camera position, URL.
 c,q=make();q.goto(URL+'?qa=1',wait_until='domcontentloaded');norm=awaitReady(q,'normal-day');dist,before=walk(q,'normal-day',norm);report['normal']={'distance':dist,'base':norm['qa']['renderer']['imports']['textureStorage']}
 q.evaluate("window.testExt.loseContext()")
 q.wait_for_function("document.querySelector('#status')?.textContent.includes('потерял графический')",timeout=15000)
 q.evaluate("window.testExt.restoreContext()")
 restored=awaitReady(q,'restored-in-place');assert restored['token']==norm['token'] and restored['url']==norm['url']
 delta=math.hypot(restored['qa']['x']-before['x'],restored['qa']['z']-before['z']);assert delta<.2,delta
 d,_=walk(q,'restored-in-place',restored);report['inPlace']={'sameDocument':True,'cameraDelta':delta,'distance':d}
 # Normal UI launches both other profiles, no alternate mode query.
 for m in ('evening','night','day'):
  q.keyboard.press('Escape');q.wait_for_function("!document.querySelector('#cover').hidden")
  q.locator('#settings summary').click();q.locator('#lighting-mode').select_option(m);q.locator('#lighting-apply').click()
  q.wait_for_function("document.querySelector('#status')?.textContent.includes('Можно идти.')",timeout=200000)
  d=awaitReady(q,'ordinary-'+m);walk(q,'ordinary-'+m,d);report['ordinary-'+m]={'url':d['url'],'errors':d['errors']}
 c.close()
 # Force a real, never-restored loss during initial GPU allocation: the game
 # should reload the same exact URL once, not send the player to another mode.
 fault="""(()=>{const get=HTMLCanvasElement.prototype.getContext;HTMLCanvasElement.prototype.getContext=function(t,...a){const x=get.call(this,t,...a);if(t==='webgl2'&&this.id==='world'&&x&&!sessionStorage.getItem('testBootLoss')){sessionStorage.setItem('testBootLoss','1');const ext=x.getExtension('WEBGL_lose_context');setTimeout(()=>ext.loseContext(),100);}return x;}})();"""
 c,q=make(fault);nav=[];q.on('framenavigated',lambda f:nav.append(f.url) if f==q.main_frame else None);q.goto(URL+'?qa=1',wait_until='domcontentloaded')
 d=awaitReady(q,'same-url-auto-reload');assert len([u for u in nav if u.startswith(URL)])==2,nav
 v,_=walk(q,'same-url-auto-reload',d);report['autoReload']={'navigations':nav,'distance':v};c.close()
 # Exercise hardware-streaming policy in software test explicitly. Keep ordinary
 # game controls and exact world; use QA solely to expose residency counters.
 c,q=make();q.goto(URL+'?qa=1&streamTest=1',wait_until='domcontentloaded');d=awaitReady(q,'stream');base=d['qa']['renderer']['imports']['textureStorage']
 q.wait_for_function("window.YomichiQA.state().renderer.imports.textureStorage.detail.uploads>=8",timeout=90000)
 after=q.evaluate("YomichiQA.state().renderer.imports.textureStorage");print('STREAM',json.dumps(after),flush=True)
 assert after['detail']['peakEstimate']<=after['detail']['budget'] and after['detail']['failed']==0 and after['detail']['maxResidentEdge']>=512 and after['blockBytes']==base['blockBytes']
 q.screenshot(path=str(out/'stream-detail-menu.png'));v,e=walk(q,'stream',d);report['stream']={'base':base,'after':after,'distance':v}
 c.close()
 # Fallback no ETC uses the same bounded stream and ordinary Start.
 c,q=make();q.goto(URL+'?qa=1&streamTest=1&forceFallback=1',wait_until='domcontentloaded');d=awaitReady(q,'fallback')
 q.wait_for_function("window.YomichiQA.state().renderer.imports.textureStorage.detail.uploads>=1",timeout=90000)
 f=q.evaluate("YomichiQA.state().renderer.imports.textureStorage");print('FALLBACK',json.dumps(f),flush=True)
 assert f['gpuFormat']=='embedded' and f['detail']['peakEstimate']<=f['detail']['budget'] and f['detail']['failed']==0
 v,_=walk(q,'fallback',d);report['fallback']={'texture':f,'distance':v};c.close();b.close()
 report.update({'errors':errors,'badHTTP':badHTTP,'logs':logs})
 print('ERRORS',errors,badHTTP,logs[:10],flush=True)
 (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 assert not errors and not badHTTP
