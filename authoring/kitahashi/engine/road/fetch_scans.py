from pathlib import Path
import concurrent.futures,json,hashlib,subprocess
p=Path(__file__).resolve().parent/'source';p.mkdir(exist_ok=True)
ua='YomichiGame/1.0 (https://github.com/IlyasZiganshn/yomichi-2004; offline game material research)'
def fetch(url,dst):
 subprocess.run(['curl','--silent','--show-error','--location','--fail','--retry','2','--max-time','90','--user-agent',ua,url,'-o',str(dst)],check=True)
def get(n):
 f=p/(n+'.json')
 if not f.is_file():fetch('https://api.polyhaven.com/files/'+n,f)
 d=json.loads(f.read_text())
 for kind in ['Diffuse','nor_gl','Rough']:
  x=d[kind]['2k']['jpg']; dest=p/(n+'-'+kind+'.jpg')
  if not dest.is_file() or hashlib.md5(dest.read_bytes()).hexdigest()!=x['md5']:fetch(x['url'],dest)
  assert x['md5']==hashlib.md5(dest.read_bytes()).hexdigest()
  print(dest.name,dest.stat().st_size,'md5 exact',flush=True)
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(3)as e:list(e.map(get,['asphalt_02','asphalt_04','worn_asphalt']))
