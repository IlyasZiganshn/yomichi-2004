"""Fetch physically documented PBR sources from Poly Haven and reject errors, thumbnails and changed bytes."""
from pathlib import Path
import urllib.request as url, json,concurrent.futures,hashlib,io
from PIL import Image
D=Path(__file__).resolve().parent
ids={'rough_wood':['Diffuse','nor_gl','arm','Displacement'],'japanese_wooden_wall':['Diffuse','nor_gl','arm','Displacement'],'japanese_cedar_planks':['Diffuse','nor_gl','arm','Displacement'],'plastered_wall':['Diffuse','nor_gl','arm','Displacement']}
def get(url_):
 req=url.Request(url_,headers={'User-Agent':'Yomichi-material-calibration/1.0'});return url.urlopen(req,timeout=35).read()
def material(asset):
 data=json.loads(get('https://api.polyhaven.com/files/'+asset))
 info=json.loads(get('https://api.polyhaven.com/info/'+asset))
 print(asset,info.get('dimensions'),info.get('authors'),list(data)[:7],flush=True)
 rec=[]
 for ch in ids[asset]:
  f=data[ch]['1k']['jpg'];suffix={'Diffuse':'diff','Displacement':'disp'}.get(ch,ch)
  out=D/(asset+'_'+suffix+'.jpg');ex=D.parent/'scans'/out.name
  blob=ex.read_bytes() if ex.exists() else (out.read_bytes() if out.exists() else get(f['url']))
  assert hashlib.md5(blob).hexdigest()==f['md5'],(asset,ch)
  assert Image.open(io.BytesIO(blob)).size==(1024,1024)
  if not ex.exists():out.write_bytes(blob)
  rec.append(dict(id=asset,catalog='https://polyhaven.com/a/'+asset,license='CC0-1.0',license_url='https://polyhaven.com/license',channel=ch,file=('../scans/'+out.name if ex.exists() else out.name),url=f['url'],sha256=hashlib.sha256(blob).hexdigest(),dimensions_metres=[round(v/1000,4) for v in info.get('dimensions',[])],authors=info.get('authors')))
 return rec
with concurrent.futures.ThreadPoolExecutor(3) as p:r=list(p.map(material,ids))
(D/'manifest.json').write_text(json.dumps(sum(r,[]),indent=2,ensure_ascii=False))
