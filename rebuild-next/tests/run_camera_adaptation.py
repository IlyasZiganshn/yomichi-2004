"""Actual full five-asset geometry with fresh exact lightfield, fixed HDR
exposure, same legal viewpoints. Raised view clearly diagnostic only."""
import hashlib,http.server,json,mimetypes,math,threading,time,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
mimetypes.add_type('text/javascript','.mjs');mimetypes.add_type('text/javascript','.js')
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=server.serve_forever,daemon=True).start()
out=Path('camera-adaptation-receipt');out.mkdir(exist_ok=True)
receipt={'scope':'Actual exact HDR viewport metering with asynchronous PBO, outdoor-interior-outdoor fixed inspections and separate ordinary 8m walk; same source radiance/geometry, no source light multiplier.'}
field=Path('generated/aki-slice/neighborhood-lightfield/neighborhood-lightfield.json');fieldSHA=hashlib.sha256(field.read_bytes()).hexdigest()
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,args=['--use-gl=angle','--use-angle=d3d11-warp','--ignore-gpu-blocklist'])
 try:
  page=b.new_page(viewport={'width':1000,'height':650});e=[];h=[];l=[]
  page.on('pageerror',lambda x:e.append(str(x)));page.on('response',lambda x:h.append(x.url) if x.status>=400 else None);page.on('console',lambda x:l.append(x.text) if x.type=='error' else None)
  page.goto(f'http://127.0.0.1:{server.server_port}/rebuild-next/slice/?qa=1&width=1000&art=1&room=1&roof=1&lived=1&neighborhoodLight=1&hdr=1&leaves=1&adapt=1',wait_until='domcontentloaded')
  page.wait_for_function("document.querySelector('#start')?.disabled===false || document.querySelector('#status')?.textContent.includes('Не удалось')",timeout=420000)
  assert not page.locator('#start').is_disabled(),page.locator('#status').inner_text()
  # Same actual geometry and fixed camera poses; adaptation driven solely
  # by actual rendered linear HDR samples; fixed inspection is not movement.
  page.evaluate("document.querySelector('#cover').hidden=true")
  receipt['phases']=[]
  for phase,i in enumerate((3,0,3)):
   t=time.monotonic();states=[]
   while time.monotonic()-t<12 or len(states)<3:
    v=page.evaluate('(i)=>AkiSliceQA.inspection(i)',i);s=v['stats']
    assert s['candidateMode']==2 and s['neighborhoodLight']==1 and s['candidateFieldSHA256']==fieldSHA and s['hdrMode']==3 and s['hdrFormat']=='RGBA16F' and not s['glError'] and not s['contextLost']
    assert s['cameraMeter'] is not None
    v['elapsed']=time.monotonic()-t;states.append(v)
    if len(states)==1:page.locator('#world').screenshot(path=str(out/f'phase-{phase}-first.png'),timeout=90000)
    page.wait_for_timeout(110)
   page.locator('#world').screenshot(path=str(out/f'phase-{phase}-last.png'),timeout=90000)
   readback=page.evaluate('AkiSliceQA.hdrProbe()');assert readback['bad']==0
   receipt['phases'].append({'index':phase,'view':i,'states':states,'readback':readback})
  ends=[p['states'][-1]['stats'] for p in receipt['phases']]
  assert all(s['cameraMeter']['samples']>0 and s['cameraMeter']['p50']>0 for s in ends)
  assert ends[1]['cameraMeter']['p50']<ends[0]['cameraMeter']['p50']*.5
  assert ends[1]['exposure']>ends[0]['exposure']*1.5
  assert ends[2]['exposure']<ends[1]['exposure']*.8
  assert max(s['cameraMeter']['target'] for s in ends)<=1.138688389449667*8+1e-6
  page.evaluate("document.querySelector('#cover').hidden=false")
  page.get_by_role('button',name='Начать прогулку').click();page.wait_for_function('AkiSliceQA.state().frames>0',timeout=90000)
  before=page.evaluate('AkiSliceQA.state()');start=time.monotonic();page.keyboard.down('w')
  while True:
   page.wait_for_timeout(1000);after=page.evaluate('AkiSliceQA.state()')
   if after['walking']>=8 or time.monotonic()-start>80:break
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
