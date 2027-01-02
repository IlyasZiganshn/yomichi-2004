"""Actual source-driven walk smoke. Windows software WARP, not hardware or release."""
import hashlib,http.server,json,mimetypes,math,threading,time,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
mimetypes.add_type('text/javascript','.mjs');mimetypes.add_type('text/javascript','.js')
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=server.serve_forever,daemon=True).start()
out=Path('aki-slice-receipt');out.mkdir(exist_ok=True)
receipt={'scope':'Actual first-person internal direct/sky-only slice, WARP, not final; no physical hardware FPS claim'};errors=[];http=[];logs=[]
with sync_playwright()as p:
 b=p.chromium.launch(headless=True,args=['--use-gl=angle','--use-angle=d3d11-warp','--ignore-gpu-blocklist'])
 page=b.new_page(viewport={'width':800,'height':500});page.on('pageerror',lambda e:errors.append(str(e)));page.on('console',lambda m:logs.append({'type':m.type,'text':m.text}))
 page.on('response',lambda r:http.append({'status':r.status,'url':r.url}) if r.status>=400 else None)
 try:
  t=time.monotonic();page.goto(f'http://127.0.0.1:{server.server_port}/rebuild-next/slice/?qa=1&width=640&pilot=1',wait_until='domcontentloaded')
  page.wait_for_function("document.querySelector('#start')?.disabled===false || document.querySelector('#status')?.textContent.includes('Не удалось')",timeout=420000)
  receipt['bootSeconds']=time.monotonic()-t;receipt['bootStatus']=page.locator('#status').inner_text();print('BOOT',receipt['bootStatus'],flush=True)
  assert not page.locator('#start').is_disabled(),receipt
  page.get_by_role('button',name='Начать прогулку').click();page.wait_for_function('window.AkiSliceQA.state().frames>0',timeout=90000)
  before=page.evaluate('AkiSliceQA.state()');receipt['before']=before
  def shadow_comparison(prefix):
   states=[]
   for mode in [0,1,2]:
    page.evaluate('(m)=>AkiSliceQA.shadow(m)',mode)
    page.locator('#world').screenshot(path=str(out/f'{prefix}-shadow-{mode}.png'),timeout=90000)
    states.append(page.evaluate('AkiSliceQA.state()'))
   page.evaluate('AkiSliceQA.shadow(1)');return states
  receipt['startShadowComparison']=shadow_comparison('start')
  def pilot_comparison(prefix):
   states=[]
   for enabled in [False,True]:
    stat=page.evaluate('(v)=>AkiSliceQA.pilot(v)',enabled)
    assert stat['pilotRawSHA256'] and stat['pilotEnabled']==int(enabled),stat
    page.locator('#world').screenshot(path=str(out/f'{prefix}-gi-{int(enabled)}.png'),timeout=90000)
    states.append(page.evaluate('AkiSliceQA.state()'))
   page.evaluate('()=>AkiSliceQA.pilot(false)');return states
  receipt['startGIComparison']=pilot_comparison('start');page.locator('#world').screenshot(path=str(out/'start.png'),timeout=90000)
  page.keyboard.down('w');page.wait_for_timeout(14000);page.keyboard.up('w')
  page.wait_for_timeout(300);after=page.evaluate('AkiSliceQA.state()');page.locator('#world').screenshot(path=str(out/'after-w.png'),timeout=90000);receipt['after']=after;receipt['afterShadowComparison']=shadow_comparison('after');receipt['afterGIComparison']=pilot_comparison('after')
  receipt['movementM']=math.hypot(after['x']-before['x'],after['z']-before['z'])
  page.keyboard.down('ArrowRight');page.wait_for_timeout(2000);page.keyboard.up('ArrowRight');turn=page.evaluate('AkiSliceQA.state()');page.locator('#world').screenshot(path=str(out/'turn.png'),timeout=90000);receipt['turn']=turn
  page.keyboard.press('Escape');page.wait_for_function("document.querySelector('#cover').hidden===false",timeout=10000)
  assert receipt['movementM']>.25 and abs(turn['yaw']-after['yaw'])>.02 and not errors and not http and not [x for x in logs if x['type']=='error'],receipt
  assert turn['stats']['glError']==0 and not turn['stats']['contextLost'] and 'Direct3D11' in turn['stats']['renderer'],receipt
  receipt['status']='PASS'
 except Exception as e:
  receipt['status']='FAIL';receipt['runnerFailure']=str(e);print(traceback.format_exc(),flush=True)
  try:page.screenshot(path=str(out/'failure.png'),timeout=12000)
  except Exception:pass
  raise
 finally:
  receipt.update(pageErrors=errors,httpErrors=http,console=logs,screenshots={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.glob('*.png')})
  (out/'report.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(json.dumps(receipt,ensure_ascii=False,indent=2),flush=True);b.close();server.shutdown()
