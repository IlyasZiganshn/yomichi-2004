"""Actual browser shader execution. Separate API processes and retain failures."""
import json,threading,http.server,os,mimetypes,sys,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
mimetypes.add_type('text/javascript','.mjs')
mimetypes.add_type('text/javascript','.js')
mimetypes.add_type('text/plain','.wgsl')
api=os.environ.get('YOMI_GPU_API','webgl2')
assert api in ('webgl2','webgpu')
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H)
threading.Thread(target=srv.serve_forever,daemon=True).start()
out=Path('gpu-contract-receipt');out.mkdir(exist_ok=True)
errors=[];console=[];http=[];receipt={'api':api,'status':'FAIL'}
with sync_playwright() as p:
 args=(['--use-gl=angle','--use-angle=d3d11-warp','--ignore-gpu-blocklist'] if os.name=='nt' else ['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']) if api=='webgl2' else []
 b=p.chromium.launch(headless=True,args=args)
 page=b.new_page(viewport={'width':1000,'height':700})
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('console',lambda m:console.append({'level':m.type,'text':m.text}))
 page.on('response',lambda r:http.append({'status':r.status,'url':r.url,'contentType':r.headers.get('content-type','')}))
 try:
  page.goto(f'http://127.0.0.1:{srv.server_port}/rebuild-next/diagnostic/?api={api}',wait_until='domcontentloaded')
  page.wait_for_function('window.yomichiDiagnosticReady===true',timeout=20000)
  page.get_by_role('button',name='Запустить проверку').click(timeout=10000)
  page.wait_for_function('window.yomichiGpuContract!==undefined',timeout=55000)
  receipt=page.evaluate('window.yomichiGpuContract')
  assert not errors,errors
  assert receipt[api]['status']=='PASS' or (api=='webgpu' and receipt[api]['status']=='BLOCKED'),receipt
 except Exception as e:
  receipt['runnerFailure']=str(e)
  print(traceback.format_exc(),flush=True)
  raise
 finally:
  receipt.update(pageErrors=errors,console=console,http=http,api=api,environment='Windows hosted runner; D3D11 WARP requested for WebGL2; no hardware FPS claim' if os.name=='nt' else 'Software renderer requested for WebGL2')
  try:receipt['body']=page.locator('body').inner_text(timeout=3000)
  except Exception as e:receipt['bodyError']=str(e)
  (out/'report.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
  print(json.dumps(receipt,indent=2),flush=True)
  try:page.screenshot(path=str(out/'report.png'),timeout=8000)
  except Exception as e:print('Screenshot failed:',e,flush=True)
  try:b.close()
  finally:srv.shutdown()
