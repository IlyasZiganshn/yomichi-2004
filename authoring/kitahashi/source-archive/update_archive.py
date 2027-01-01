"""Local authoring release helper: create deterministic lossless archived transport for updated large source assets."""
from pathlib import Path
import json,gzip,hashlib,sys
K=Path(sys.argv[1]).resolve();M=K/'source-archive/manifest.json'
doc=json.loads(M.read_text());items={r['target']:r for r in doc['sources']}
sha=lambda b:hashlib.sha256(b).hexdigest()
for rel in sys.argv[2:]:
 p=(K/rel).resolve();assert p.is_relative_to(K) and p.is_file()
 b=p.read_bytes();h=sha(b)
 old=items.get(rel)
 if old and old['sha256']==h:continue
 if not old and len(b)<=10_500_000:continue
 z=gzip.compress(b,compresslevel=6,mtime=0);parts=[]
 for i in range(0,len(z),8*1024*1024):
  q=z[i:i+8*1024*1024];name='source-archive/'+h[:20]+'.gz.part'+f'{len(parts)+1:02d}';f=K/name
  if f.exists():assert f.read_bytes()==q
  else:f.write_bytes(q)
  parts.append({'file':name,'bytes':len(q),'sha256':sha(q)})
 row={'target':rel,'bytes':len(b),'sha256':h,'archiveBytes':len(z),'archiveSHA256':sha(z),'archiveParts':parts}
 if old:row['previousSourceRevision']=old
 items[rel]=row;print(rel,len(b),h,len(z),len(parts))
doc['sources']=list(items.values());M.write_text(json.dumps(doc,indent=2)+'\n')
