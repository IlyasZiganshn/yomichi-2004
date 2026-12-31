"""Apply as last authored pre-cook hook, strictly after the five-tree Aki overlay."""
import sys,os,hashlib,tempfile
from pathlib import Path
D=Path(__file__).resolve().parent;root=Path(sys.argv[1]);assert root.name not in ['source-v4','source-next','source','v5-arch-nature-preflight','v4-authored'];K=root/'authoring/kitahashi';P=K/'prepare_v3.py';s=P.read_text();assert 'avenue-clearance-v4b/apply.py' in s;dst=K/'north-tree-clearance-v5';tag="\n# Ground-seated, source-identical northern trees; clear of four new homes and the exact walk-loop.\nsubprocess.run([sys.executable,str(K/'north-tree-clearance-v5/apply.py'),str(d)],check=True)\n"
def atom(p,b):
 if p.exists()and p.read_bytes()==b:return
 p.parent.mkdir(exist_ok=True,parents=True);f=tempfile.NamedTemporaryFile(dir=p.parent,prefix='.north-tree-',delete=False);f.write(b);f.close();os.chmod(f.name,0o644);os.replace(f.name,p)
for p in sorted(D.rglob('*')):
 if p.is_file()and '__pycache__'not in p.parts:atom(dst/p.relative_to(D),p.read_bytes())
if tag not in s:assert 'north-tree-clearance-v5/apply.py'not in s;atom(P,(s+tag).encode())
print(hashlib.sha256(P.read_bytes()).hexdigest())
