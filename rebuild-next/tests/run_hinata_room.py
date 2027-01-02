"""Real WARP draw and ordinary input; fixed-camera inspection explicitly separate."""
import hashlib,http.server,json,mimetypes,math,threading,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
mimetypes.add_type('text/javascript','.mjs');mimetypes.add_type('text/javascript','.js')
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=server.serve_forever,daemon=True).start()
out=Path('hinata-room-receipt');out.mkdir(exist_ok=True)
receipt={'scope':'Actual WARP rendering; inspection is a fixed static viewpoint, not gameplay; both ordinary walks separately checked. Direct only: no old pilot GI or production approval.','variants':[]}
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,args=['--use-gl=angle','--use-angle=d3d11-warp','--ignore-gpu-blocklist'])
 try:
  for room in (0,1):
   page=b.new_page(viewport={'width':1000,'height':650});e=[];h=[];l=[]
   page.on('pageerror',lambda x:e.append(str(x)));page.on('response',lambda x:h.append(x.url) if x.status>=400 else None);page.on('console',lambda x:l.append(x.text) if x.type=='error' else None)
   page.goto(f'http://127.0.0.1:{server.server_port}/rebuild-next/slice/?qa=1&width=1000&art=1&room={room}',wait_until='domcontentloaded')
   page.wait_for_function("document.querySelector('#start')?.disabled===false || document.querySelector('#status')?.textContent.includes('Не удалось')",timeout=420000)
   assert not page.locator('#start').is_disabled(),page.locator('#status').inner_text()
   page.get_by_role('button',name='Начать прогулку').click();page.wait_for_function('AkiSliceQA.state().frames>0',timeout=90000)
   before=page.evaluate('AkiSliceQA.state()')
   page.keyboard.down('w');page.wait_for_timeout(14000);page.keyboard.up('w');after=page.evaluate('AkiSliceQA.state()')
   page.keyboard.press('Escape');page.wait_for_function("document.querySelector('#cover').hidden===false")
   # Paused draw at a designated legal camera; capture canvas without menu overlay.
   page.evaluate("document.querySelector('#cover').hidden=true")
   inspections=[]
   for index in range(3):
    it=page.evaluate('(i)=>AkiSliceQA.inspection(i)',index)
    page.locator('#world').screenshot(path=str(out/f'room-{room}-view-{index}.png'),timeout=90000);inspections.append(it)
   inspection=inspections[0]
   state=inspection['stats'];moved=math.hypot(after['x']-before['x'],after['z']-before['z'])
   assert moved>1 and state['glError']==0 and not state['contextLost'] and 'Direct3D11' in state['renderer']
   assert bool(state['roomCandidate'])==bool(room) and bool(state['artCandidate']) and state['pilotEnabled']==0 and not state['pilotRawSHA256']
   assert state['removedLegacyFaces']==3780 and state['roomReplacedFaces']==34*room and not e and not h and not l
   receipt['variants'].append(dict(room=room,inspections=inspections,before=before,after=after,movedM=moved,inspection=inspection,pageErrors=e,httpErrors=h,consoleErrors=l));page.close()
  assert [i['view'] for i in receipt['variants'][0]['inspections']]==[i['view'] for i in receipt['variants'][1]['inspections']]
  receipt['status']='PASS'
 except Exception as e:
  receipt['status']='FAIL';receipt['failure']=str(e);print(traceback.format_exc(),flush=True)
  try:page.screenshot(path=str(out/'failure.png'),timeout=12000)
  except Exception:pass
  raise
 finally:
  receipt['screenshots']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.glob('*.png')}
  (out/'report.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(json.dumps(receipt,ensure_ascii=False,indent=2),flush=True);b.close();server.shutdown()
