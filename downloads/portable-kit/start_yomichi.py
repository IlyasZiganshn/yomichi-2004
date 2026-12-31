"""Portable local server for Ёмити; Python 3.9+, standard library only. No Internet."""
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,unquote
import argparse,hashlib,json,threading,webbrowser,shutil,sys,signal
p=argparse.ArgumentParser();p.add_argument('--no-browser', action='store_true');args=p.parse_args()
root=(Path(__file__).resolve().parent/'game').resolve()
mf='manifest.sha256.json'
meta=json.loads((root/mf).read_bytes())['files']
for k,v in meta.items():
 f=(root/k).resolve()
 if root not in f.parents or f.is_symlink() or not f.is_file() or f.stat().st_size!=v['bytes'] or hashlib.sha256(f.read_bytes()).hexdigest()!=v['sha256']:raise SystemExit('Damaged release file: '+k)
allowed=frozenset(meta)|{mf}
class Serve(BaseHTTPRequestHandler):
 def do_GET(self):
  k=unquote(urlsplit(self.path).path).lstrip('/') or 'index.html'
  # Mode navigation from sealed day/evening/night roots uses a trailing slash.
  if k.endswith('/') and k+'index.html' in allowed:k+='index.html'
  if k not in allowed:return self.send_error(404)
  f=root/k
  self.send_response(200);self.send_header('Content-Type',{'.html':'text/html; charset=utf-8','.css':'text/css','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json','.gz':'application/gzip','.webp':'image/webp','.wav':'audio/wav','.ogg':'audio/ogg','.opus':'audio/ogg','.mp3':'audio/mpeg','.txt':'text/plain; charset=utf-8'}.get(f.suffix,'application/octet-stream'));self.send_header('Content-Length',str(f.stat().st_size));self.send_header('X-Content-Type-Options','nosniff');self.send_header('Cache-Control','no-cache');self.end_headers()
  try:
   with f.open('rb') as h:shutil.copyfileobj(h,self.wfile)
  except (BrokenPipeError,ConnectionResetError):pass
 def log_message(self,*args):pass
with ThreadingHTTPServer(('127.0.0.1',0),Serve) as server:
 url='http://127.0.0.1:%d/'%server.server_port;print(url,flush=True)
 if not args.no_browser:threading.Timer(.2,lambda:webbrowser.open(url,new=1)).start()
 try:server.serve_forever()
 except KeyboardInterrupt:pass
