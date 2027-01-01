from pathlib import Path
import json,hashlib,subprocess,concurrent.futures
D=Path(__file__).resolve().parents[1]/'sources/scans'
def fetch(k):
 doc=json.loads((D/(k+'.json')).read_text())
 for dest,key in [('diff','Diffuse'),('arm','arm'),('nor_gl','nor_gl')]:
  item=doc[key]['1k']['jpg']; f=D/f'{k}_{dest}.jpg';subprocess.run(['curl','-fLsS','--retry','2','--max-time','50',item['url'],'-o',str(f)],check=True)
  if item.get('md5') and hashlib.md5(f.read_bytes()).hexdigest()!=item['md5']:raise ValueError(f)
with concurrent.futures.ThreadPoolExecutor(3)as pool:list(pool.map(fetch,['brown_mud_03','clean_asphalt','concrete_floor_02']))
