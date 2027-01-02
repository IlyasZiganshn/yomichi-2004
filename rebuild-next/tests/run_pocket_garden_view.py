"""Actual West loop WARP fixed inspections, plus ordinary spawn and W movement.
Fixed views are not represented as player traversal."""
import hashlib,http.server,json,mimetypes,threading,time,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
mimetypes.add_type('text/javascript','.mjs');mimetypes.add_type('text/javascript','.js')
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=server.serve_forever,daemon=True).start()
out=Path('pocket-garden-view-receipt');out.mkdir(exist_ok=True);receipt={'raisedStaticViewIndices':[48],'scope':'Actual exact original street, yards, loop geometry and union support. Ordinary initial start/W separate from seven fixed loop inspections.'}
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,args=['--use-gl=angle','--use-angle=d3d11-warp','--ignore-gpu-blocklist'])
 try:
  page=b.new_page(viewport={'width':1000,'height':650});e=[];h=[];l=[]
  page.on('pageerror',lambda x:e.append(str(x)));page.on('response',lambda x:h.append(x.url) if x.status>=400 else None);page.on('console',lambda x:l.append(x.text)if x.type=='error'else None)
  page.goto(f'http://127.0.0.1:{server.server_port}/rebuild-next/slice/?qa=1&width=1000&context=2&west=1&leaves=1&yards=1&loop=1&garden=1',wait_until='domcontentloaded')
  page.wait_for_function("document.querySelector('#start')?.disabled===false || document.querySelector('#status')?.textContent.includes('Не удалось')",timeout=420000)
  assert not page.locator('#start').is_disabled(),page.locator('#status').inner_text()
  page.evaluate("document.querySelector('#cover').hidden=true");views=[]
  for i in (38,39,43,44,45,46,47,48):
   v=page.evaluate('(i)=>AkiSliceQA.inspection(i)',i);s=v['stats']
   assert s['westTriangles']==32374 and s['westSupportTriangles']==2396 and s['gardenTriangles']==1716 and s['gardenSupportTriangles']==1016 and s['gardenPlantTriangles']==27710 and s['loopSupportTriangles']==620 and s['loopTriangles']==1704 and s['yardTriangles']==3400 and s['yardPlants']==6 and not s['glError'] and not s['contextLost']
   page.locator('#world').screenshot(path=str(out/f'loop-view-{i}.png'),timeout=90000);views.append(v)
  receipt['views']=views
  page.evaluate("document.querySelector('#cover').hidden=false");page.get_by_role('button',name='Начать прогулку').click();page.wait_for_function('AkiSliceQA.state().frames>0',timeout=90000)
  before=page.evaluate('AkiSliceQA.state()');start=time.monotonic();page.keyboard.down('w')
  while True:
   page.wait_for_timeout(500);after=page.evaluate('AkiSliceQA.state()')
   if after['walking']>=5 or time.monotonic()-start>70:break
  page.keyboard.up('w');after=page.evaluate('AkiSliceQA.state()');page.keyboard.press('Escape')
  moved=after['walking']-before['walking'];assert moved>1 and not e and not h and not l and not after['stats']['glError'] and not after['stats']['contextLost']
  receipt.update(route={'before':before,'after':after,'movedM':moved,'elapsed':time.monotonic()-start},pageErrors=e,httpErrors=h,consoleErrors=l,status='PASS')
 except Exception as e:
  receipt['status']='FAIL';receipt['failure']=str(e);print(traceback.format_exc(),flush=True)
  try:page.screenshot(path=str(out/'failure.png'),timeout=12000)
  except Exception:pass
  raise
 finally:
  receipt['screenshots']={f.name:hashlib.sha256(f.read_bytes()).hexdigest()for f in out.glob('*.png')};(out/'report.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(json.dumps(receipt,ensure_ascii=False,indent=2),flush=True);b.close();server.shutdown()
