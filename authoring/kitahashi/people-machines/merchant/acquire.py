"""Fetch only the six verified licensed source models, enforce pinned archive bytes; no downloads at runtime."""
import json,urllib.request,hashlib
from pathlib import Path
r=Path(__file__).resolve().parent
for p in json.loads((r/'export/market-provenance.json').read_text()):
 k=p['id'];assert p['license']=='CC BY 4.0';d=r/'sources'/k;d.mkdir(parents=True,exist_ok=True);meta=json.loads((r/'source-metadata'/(k+'.json')).read_text());now=json.load(urllib.request.urlopen('https://api.sketchfab.com/v3/models/'+meta['uid'],timeout=45));assert now['license']['slug']=='by' and now['isDownloadable'];b=urllib.request.urlopen(p['historicalArchive'],timeout=120).read();assert hashlib.sha256(b).hexdigest()==p['sourceSHA256'];(d/'model.glb').write_bytes(b);(d/'metadata.json').write_text(json.dumps(meta,ensure_ascii=False));(d/'archive-url.txt').write_text(p['historicalArchive'])
