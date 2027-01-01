"""Acquire the real public CC0/CC BY meshes and all source texture files. The exact download lock is checked on all subsequent runs."""
from pathlib import Path
from urllib.parse import urljoin
import urllib.request as ur,json,hashlib,sys
P=Path(__file__).resolve().parents[1];D=P/'upstream';D.mkdir(exist_ok=True)
BASE='https://dl.polyhaven.org/file/ph-assets/Models'
def get(u):return ur.urlopen(ur.Request(u,headers={'User-Agent':'Yomichi2004/1.0 (public licensed artwork source verification)'}),timeout=70).read()
def fetch(url,path,expect=None):
 path.parent.mkdir(parents=True,exist_ok=True);b=get(url)if not path.exists()else path.read_bytes();h=hashlib.sha256(b).hexdigest();assert not expect or h==expect;(path).write_bytes(b);return dict(relative=str(path.relative_to(D)),url=url,bytes=len(b),sha256=h)
lock=P/'SOURCE-LOCK.json'
if lock.exists():
 data=json.loads(lock.read_text())
 for x in data:
  r=fetch(x['url'],D/x['relative'],x['sha256']);assert r==x
 sys.exit(0)
records=[];credits=[]
for n,uid,path,sha in [
 ('blackpine','f0cb4705f1c446c7bc393fdbfcdf024a','glbs/000-050/f0cb4705f1c446c7bc393fdbfcdf024a.glb','3f79ef476b048b1d79fcb2242d96b1060c5da6bf057884670e817109a713cbe5'),
 ('beech','0983d8933531491f9be71c669e8a907b','glbs/000-062/0983d8933531491f9be71c669e8a907b.glb','1b2e4c04c1f50e396e7e703e66ae2a54b73a711b1ed3ede86e50f55dc810f176')]:
 u='https://huggingface.co/datasets/allenai/objaverse/resolve/main/'+path
 m=json.loads(get('https://api.sketchfab.com/v3/models/'+uid));assert m['license']['slug']=='by' and 'creativecommons.org/licenses/by/4.0/' in m['license']['url'] and m['isDownloadable']
 (D/(n+'-model-metadata.json')).write_text(json.dumps(m,indent=2))
 r=fetch(u,D/(n+'.glb'),sha);records.append(r);credits.append(dict(key=n,name=m['name'],author=m['user']['displayName'],source=m['viewerUrl'],license='CC-BY-4.0',licenseURL=m['license']['url'],files=[r]));print(n,r['bytes'],flush=True)
for n,author,mask in [('fern_02','Rico Cilliers (modeling), Rob Tuytel (scanning)','fern_02'),('shrub_02','Rico Cilliers','shrub_02'),('potted_plant_02','Rico Cilliers','potted_plant_02_leaves')]:
 dd=D/n;src=f'{BASE}/gltf/1k/{n}/{n}_1k.gltf';r=fetch(src,dd/(n+'_1k.gltf'));rs=[r];j=json.loads((dd/(n+'_1k.gltf')).read_text())
 for x in sorted(set(v['uri']for v in j['buffers']+j['images'] if 'uri'in v)):
  u=f'{BASE}/jpg/1k/{n}/{Path(x).name}' if x.startswith('textures/') else urljoin(src,x);rs.append(fetch(u,dd/x))
 a=f'{BASE}/jpg/1k/{n}/{mask}_alpha_1k.jpg';rs.append(fetch(a,dd/'textures'/(mask+'_alpha_1k.jpg')))
 records+=rs;credits.append(dict(key=n,name=n,author=author,source='https://polyhaven.com/a/'+n,license='CC0-1.0',licenseURL='https://polyhaven.com/license',files=rs));print(n,sum(q['bytes']for q in rs),flush=True)
lock.write_text(json.dumps(records,indent=2));(P/'SOURCE-CREDITS.json').write_text(json.dumps(credits,ensure_ascii=False,indent=2));print('TOTAL',len(records),sum(q['bytes']for q in records),flush=True)
