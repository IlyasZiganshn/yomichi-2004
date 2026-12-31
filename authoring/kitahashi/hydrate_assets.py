"""Losslessly restore an oversized source asset from the checked source archive.
Refuses to replace user-edited geometry, validates both transport SHA and raw SHA.
The raw original is not duplicated in Git. Run before assemble or the build wrapper.
"""
from pathlib import Path
import json,hashlib,gzip
K=Path(__file__).resolve().parent;M=json.loads((K/'source-archive/manifest.json').read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
for a in M['sources']:
 p=(K/a['target']).resolve();assert p.is_relative_to(K)
 if p.is_file():
  if sha(p.read_bytes())!=a['sha256']:raise ValueError('Edited local model differs from checked source: '+a['target']+'; use a clean source checkout for exact release rebuild')
  continue
 if 'archiveParts' in a:
  fragments=[]
  for part in a['archiveParts']:
   z=(K/part['file']).resolve();assert z.is_relative_to(K);piece=z.read_bytes();assert len(piece)==part['bytes'] and sha(piece)==part['sha256'];fragments.append(piece)
  g=b''.join(fragments)
 else:
  z=(K/a['archive']).resolve();assert z.is_relative_to(K);g=z.read_bytes()
 assert len(g)==a['archiveBytes'] and sha(g)==a['archiveSHA256'];b=gzip.decompress(g);assert len(b)==a['bytes'] and sha(b)==a['sha256'];p.parent.mkdir(exist_ok=True,parents=True);t=p.with_suffix('.hydrate-tmp');t.write_bytes(b);t.replace(p);print('restored exact',a['target'],a['sha256'])
