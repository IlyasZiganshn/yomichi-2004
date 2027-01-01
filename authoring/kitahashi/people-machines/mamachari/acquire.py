from pathlib import Path
import json,hashlib,urllib.request as u
r=Path(__file__).resolve().parent;q=json.loads((r/'source.json').read_text());src=q['publicSource'];page=u.urlopen(q['sourcePage'],timeout=45).read().decode();assert 'CC0 1.0' in page and 'glb.glb' in page
b=u.urlopen(src,timeout=150).read();assert b[:4]==b'glTF' and hashlib.sha256(b).hexdigest()==q['sha256'];(r/'bikes-source.glb').write_bytes(b)
