import urllib.request,concurrent.futures,pathlib,hashlib
from PIL import Image
assets=['painted_plaster_wall','white_plaster_02','japanese_cedar_planks','old_planks_02','grey_roof_tiles','corrugated_iron_04','galvanized_sheet_metal']
roles=['diff','nor_gl','rough','arm']
out=pathlib.Path('facade-scans');out.mkdir(exist_ok=True)
def one(t):
 a,r=t;name=f'{a}_{r}_2k.jpg'; p=out/name
 if p.exists():return (name,p.stat().st_size)
 u=f'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/{a}/{name}'
 try:
  with urllib.request.urlopen(u,timeout=20) as f:b=f.read()
  if not b.startswith(b'\xff\xd8'):return name,'not jpeg'
  p.write_bytes(b);img=Image.open(p);img.verify();return(name,len(b),hashlib.sha256(b).hexdigest()[:12])
 except Exception as e:return name,str(e)
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
 for x in pool.map(one,[(a,r) for a in assets for r in roles]):print(*x,flush=True)
