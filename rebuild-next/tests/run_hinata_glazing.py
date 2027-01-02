"""Actual exact candidate geometry and fresh light, three fixed matched states.
No old GI; ordinary input is measured independently. WARP is not physical GPU."""
import hashlib,http.server,json,mimetypes,math,threading,time,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
mimetypes.add_type('text/javascript','.mjs');mimetypes.add_type('text/javascript','.js')
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=server.serve_forever,daemon=True).start()
out=Path('hinata-glazing-receipt');out.mkdir(exist_ok=True)
receipt={'scope':'Real WARP exact room geometry. Matched HDR mode 2 appliance-only and mode 3 audited closed panes plus source-tagged single sheets. Actual linear readback and separate route. Other glazing provisional.','variants':[]}
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,args=['--use-gl=angle','--use-angle=d3d11-warp','--ignore-gpu-blocklist'])
 try:
  page=b.new_page(viewport={'width':1000,'height':650});e=[];h=[];l=[]
  page.on('pageerror',lambda x:e.append(str(x)));page.on('response',lambda x:h.append(x.url) if x.status>=400 else None);page.on('console',lambda x:l.append(x.text) if x.type=='error' else None)
  page.goto(f'http://127.0.0.1:{server.server_port}/rebuild-next/slice/?qa=1&width=1000&art=1&room=1&candidateLight=1&leaves=1&hdr=1',wait_until='domcontentloaded')
  page.wait_for_function("document.querySelector('#start')?.disabled===false || document.querySelector('#status')?.textContent.includes('Не удалось')",timeout=420000)
  assert not page.locator('#start').is_disabled(),page.locator('#status').inner_text()
  for mode in (2,3):
   page.evaluate('(m)=>AkiSliceQA.hdr(m)',mode)
   page.evaluate("document.querySelector('#cover').hidden=true")
   inspections=[]
   for i in range(7):
    v=page.evaluate('(i)=>AkiSliceQA.inspection(i)',i)
    s=v['stats'];assert s['candidateMode']==2 and s['hdrMode']==mode and s['measuredThinSheets']==9 and s['closedPaneTriangles']==756 and s['taggedSheetRanges']>0 and s['candidateFieldSHA256']=='0bde68db01a8303e3f250e82f00268c768209ada42f23a622587fd83180cfa24'
    assert s['roomReplacedFaces']==34 and s['removedLegacyFaces']==3780 and not s['pilotEnabled'] and not s['glError'] and not s['contextLost'] and 'Direct3D11' in s['renderer']
    if mode:
     probe=page.evaluate('AkiSliceQA.hdrProbe()');assert probe['bad']==0 and probe['peak']>=0 and s['hdrFormat']=='RGBA16F';v['linearReadback']=probe
    page.locator('#world').screenshot(path=str(out/f'glass-{mode}-view-{i}.png'),timeout=90000);inspections.append(v)
   if mode:assert any(v['linearReadback']['peak']>1 for v in inspections),'No HDR values above one captured'
   receipt['variants'].append({'mode':mode,'inspections':inspections})
  assert all([i['view'] for i in v['inspections']]==[i['view'] for i in receipt['variants'][0]['inspections']]for v in receipt['variants'])
  page.evaluate("document.querySelector('#cover').hidden=false")
  page.get_by_role('button',name='Начать прогулку').click();page.wait_for_function('AkiSliceQA.state().frames>0',timeout=90000)
  before=page.evaluate('AkiSliceQA.state()');start=time.monotonic();page.keyboard.down('w')
  while True:
   page.wait_for_timeout(1000);after=page.evaluate('AkiSliceQA.state()')
   if after['walking']>=8 or time.monotonic()-start>75:break
  page.keyboard.up('w');after=page.evaluate('AkiSliceQA.state()');page.keyboard.press('Escape')
  receipt['route']={'before':before,'after':after,'movedM':math.hypot(after['x']-before['x'],after['z']-before['z']),'targetM':8,'reached':after['walking']>=8,'elapsed':time.monotonic()-start}
  receipt.update(pageErrors=e,httpErrors=h,consoleErrors=l)
  assert receipt['route']['movedM']>1 and not e and not h and not l and after['stats']['glError']==0 and not after['stats']['contextLost']
  receipt['status']='PASS'
 except Exception as e:
  receipt['status']='FAIL';receipt['failure']=str(e);print(traceback.format_exc(),flush=True)
  try:page.screenshot(path=str(out/'failure.png'),timeout=12000)
  except Exception:pass
  raise
 finally:
  receipt['screenshots']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.glob('*.png')}
  (out/'report.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(json.dumps(receipt,ensure_ascii=False,indent=2),flush=True);b.close();server.shutdown()
