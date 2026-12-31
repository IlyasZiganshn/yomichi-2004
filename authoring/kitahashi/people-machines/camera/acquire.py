"""Retrieve the original independently licensed camera GLBs. No network dependency in the game."""
from pathlib import Path
import json,urllib.request,hashlib,sys,tempfile,os
R=Path(__file__).resolve().parent;dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True);m=json.loads((R/'source-index.json').read_text())
for key,row in m.items():
 f=dest/(key+'.glb');h=hashlib.sha256()
 if f.is_file():
  with f.open('rb')as g:
   while b:=g.read(65536):h.update(b)
  if h.hexdigest()==row['sha256']:continue
  raise ValueError('Unexpected existing source; not overwritten: '+str(f))
 h=hashlib.sha256();n=0
 with tempfile.NamedTemporaryFile(dir=dest,delete=False) as g,urllib.request.urlopen(row['archive'],timeout=60)as r:
  temp=Path(g.name)
  while b:=r.read(65536):g.write(b);h.update(b);n+=len(b)
 if n!=row['bytes'] or h.hexdigest()!=row['sha256']:temp.unlink();raise ValueError('Source verification failure '+key)
 temp.replace(f);print(key,n,h.hexdigest())
