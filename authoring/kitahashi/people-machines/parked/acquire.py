from pathlib import Path
import urllib.request,json,gzip
def get(url):
 with urllib.request.urlopen(url,timeout=80) as f: return f.read()
R=Path(__file__).resolve().parent;uid='5c17c582ef9549798f694b660feea42a';p=R.parent/'meta/object-paths.json.gz'
j=json.loads(get('https://api.sketchfab.com/v3/models/'+uid));print(j['name'],j['license'],j['description']);assert j['isDownloadable'] and j['license']['slug'] in ('by','cc0');(R/'metadata.json').write_text(json.dumps(j,ensure_ascii=False))
img=j['thumbnails']['images'];url=sorted(img,key=lambda im:abs(im['width']-512))[0]['url'];(R/'preview.jpg').write_bytes(get(url))
path=json.load(gzip.open(p))[uid];url='https://huggingface.co/datasets/allenai/objaverse/resolve/main/'+path;r=get(url);assert r[:4]==b'glTF';(R/'sedan.glb').write_bytes(r);(R/'archive-url.txt').write_text(url);print(len(r))
