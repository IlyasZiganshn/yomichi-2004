"""Exact raw source overlay for the two northern trees only; no newer runtime or building fields replaced."""
from pathlib import Path
import hashlib,json,sys,tempfile,os
D=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
dump=lambda x:json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()
def apply(root):
 root=root.resolve();assert root.name not in ['v5-arch-nature-preflight','v5-north-preflight','v4-authored','v3-sealed','v4-sealed'];p=root/'imports/placements.json';w=root/'world.json';m=json.loads(p.read_text());W=json.loads(w.read_text());assert not m.get('textureStorage');delta=json.loads((D/'delta.json').read_text());models={a['id']:a['url']for a in m['models']};assert all('aki-'+n in models for n in ['moriyama','weaver','tada','komatsu']);changes={}
 for d in delta:
  href=models[d['new']['model']];assert href==d['exactSourceGLB'];h=sha((root/'imports'/href).read_bytes());assert h==d['sourceSHA256'];old,new=d['old'],d['new'];i=[i for i,t in enumerate(m['instances'])if t in [old,new]];assert len(i)==1;m['instances'][i[0]]=new;s=d['oldSolid'];n=d['newSolids'];
  if s in W['solids']:
   assert not any(t in W['solids']for t in n);i=W['solids'].index(s);W['solids'][i:i+1]=n
  else:assert all(W['solids'].count(a)==1 for a in n)
 for path,b in [(p,dump(m)),(w,dump(W))]:
  a=path.read_bytes()
  if a==b:continue
  f=tempfile.NamedTemporaryFile(dir=path.parent,prefix='.north-tree-',delete=False);f.write(b);f.close();os.chmod(f.name,0o644);os.replace(f.name,path);changes[str(path.relative_to(root))]=[sha(a),sha(b)]
 print(json.dumps(changes,indent=2))
if __name__=='__main__':apply(Path(sys.argv[1]))
