#!/usr/bin/env python3
# Invoked only after independent browser slot is formally released.
import json,sys,time,base64,threading,functools,pathlib,os
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
from PIL import Image
import numpy as np
D=pathlib.Path(__file__).parent
PATH=pathlib.Path(sys.argv[1]).resolve();OUT=pathlib.Path(sys.argv[2]).resolve();MODE=sys.argv[3]
OUT.mkdir(parents=True,exist_ok=True)
class H(SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
s=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(PATH)));threading.Thread(target=s.serve_forever,daemon=True).start()
poses=[('gate',12.25,24,1.6,-.07),('market',20,27.5,1.57,-.03),('alley',22,19,.4,-.05),('near',15.65,27.37,.14,-.27),('aki',0,-12,0,-.07),('crossing',0,-24,0,-.05),('far',57.16,23.5,-1.57,-.04),('court',-4,-43,.8,-.05),('near-old-glass',-2.4,6.5,-1.45,-.03),('old-window',2.82,7.4,1.57,-.06),('photo-room',4.5,6.45,-.12,-.08)]
report={'mode':MODE,'root':str(PATH),'captures':[],'errors':[],'failed':[],'http':[],'warnings':[]}
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE') or None,args=['--no-sandbox','--no-zygote','--disable-dev-shm-usage','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-watchdog'])
 try:
  p=b.new_page(viewport={'width':416,'height':234})
  p.on('pageerror',lambda e:report['errors'].append(str(e)))
  p.on('requestfailed',lambda r:report['failed'].append([r.url,r.failure]))
  p.on('response',lambda r:report['http'].append([r.status,r.url.split('/')[-1]]))
  p.on('console',lambda m:report['errors'].append(m.text) if m.type=='error' else report['warnings'].append(m.text[:800]) if m.type=='warning' else None)
  q='?qa=1'+('&exactBaseline=1'if MODE=='baseline'else '')+('&engineProfile=1'if MODE!='original' else '')+(''.join('&'+x+'=1' for x in sys.argv[4:]))
  start=time.monotonic();p.goto('http://127.0.0.1:%d/%s'%(s.server_port,q),wait_until='domcontentloaded')
  p.wait_for_function('!document.getElementById("start").disabled',timeout=120000)
  report['loadSeconds']=time.monotonic()-start;print('ready',MODE,round(report['loadSeconds'],2),p.locator('#status').inner_text(),flush=True)
  if not p.locator('#start').inner_text().startswith('Начать'):raise RuntimeError('Failed startup: '+p.locator('#status').inner_text())
  for name,*camera in poses:
   start=time.monotonic()
   r=p.evaluate("""p=>{YomichiQA.pose(...p);let data=YomichiQA.capture();return {data,diag:YomichiQA.state().renderer}}""",camera)
   data=base64.b64decode(r['data'].split(',')[1]);(OUT/(name+'.png')).write_bytes(data)
   diag=r['diag'];rec={'name':name,'camera':camera,'captureSeconds':time.monotonic()-start,'diagnostics':diag};report['captures'].append(rec)
   assert not diag['contextLost'] and diag['glError']==0
   print(name,'secs',round(rec['captureSeconds'],2),'tri',diag['imports']['visibleTriangles'],'calls',diag['imports']['drawCalls'],'mirror',diag.get('mirrors'),flush=True)
   (OUT/'report.json').write_text(json.dumps(report,indent=1))
  # Fixed exposure and no actor/time drift for image parity above. Actual Start
  # and W afterwards exercise real interactive code. Timed poses are not a
  # substitute for ordinary user input or an endurance gate.
  p.evaluate('()=>YomichiQA.pose(12.25,23.95,1.57,-.06)')
  p.locator('#start').click(force=True);p.wait_for_function('document.querySelector("#cover").hidden',timeout=15000)
  p.wait_for_timeout(600)
  a=p.evaluate('YomichiQA.state()');start=time.monotonic()
  p.keyboard.down('w');p.wait_for_timeout(4000);p.keyboard.up('w')
  p.wait_for_timeout(8000);bstate=p.evaluate('YomichiQA.state()')
  dt=time.monotonic()-start;report['ordinary']={'seconds':dt,'movement':float(np.hypot(bstate['x']-a['x'],bstate['z']-a['z'])),'frames':bstate['renderer']['frames']-a['renderer']['frames'],'before':a['renderer'],'after':bstate['renderer']}
  print('ordinary',report['ordinary']['movement'],report['ordinary']['frames'],round(dt,2),flush=True)
  if report['errors'] or report['failed'] or any(x[0]>=400 for x in report['http']):raise AssertionError('browser/network errors')
  assert not bstate['renderer']['contextLost'] and not bstate['renderer']['glError']
 finally:
  (OUT/'report.json').write_text(json.dumps(report,indent=1));b.close();s.shutdown()
