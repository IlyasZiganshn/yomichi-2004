"""Actual Windows software-raster source terrain GPU draw. Not gameplay."""
import json,threading,http.server,mimetypes,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
mimetypes.add_type('text/javascript','.mjs')
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start()
out=Path('terrain-render-receipt');out.mkdir(exist_ok=True)
errors=[];http=[];logs=[];receipt={}
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,args=['--use-gl=angle','--use-angle=d3d11-warp','--ignore-gpu-blocklist'])
 page=b.new_page(viewport={'width':1000,'height':1150})
 page.on('pageerror',lambda e:errors.append(str(e)));page.on('console',lambda m:logs.append({'type':m.type,'text':m.text}))
 page.on('response',lambda r:http.append({'status':r.status,'url':r.url}) if r.status>=400 else None)
 try:
  page.goto(f'http://127.0.0.1:{srv.server_port}/rebuild-next/diagnostic/terrain.html',wait_until='domcontentloaded')
  page.wait_for_function('window.terrainReady===true',timeout=20000)
  page.get_by_role('button',name='Запустить проверку').click()
  page.wait_for_function('window.terrainResult!==undefined',timeout=120000)
  receipt=page.evaluate('window.terrainResult')
  assert not errors and not http and receipt['status']=='PASS',receipt
  assert 'Direct3D11' in receipt['renderer'],receipt
 except Exception as e:
  receipt['runnerFailure']=str(e);print(traceback.format_exc(),flush=True);raise
 finally:
  receipt.update(pageErrors=errors,httpErrors=http,console=logs,environment='Windows software WARP requested, no gameplay/hardware FPS claim')
  (out/'report.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(json.dumps(receipt,indent=2),flush=True)
  try:
   page.locator('#view').screenshot(path=str(out/'terrain.png'),timeout=10000)
  except Exception as e:print('Screenshot error:',e)
  b.close();srv.shutdown()
