"""Plan exact Git tree delta for receipt-gated merged Roots; no network/publish."""
from pathlib import Path
import hashlib,json,sys
def blob(f):
 b=f.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def index(root,exclude=()):
 root=Path(root).resolve()
 return {f.relative_to(root).as_posix():{'sha':blob(f),'size':f.stat().st_size,'source':str(f)} for f in root.rglob('*') if f.is_file() and f.relative_to(root).parts[0] not in exclude}
def tree(d):
 r={}
 for name,e in d.items():
  q=r;p=name.split('/')
  for x in p[:-1]:q=q.setdefault(x,{})
  q[p[-1]]=e['sha']
 def build(q):
  raw=b''
  for n,e in sorted(q.items(),key=lambda x:(x[0]+('/' if isinstance(x[1],dict) else '')).encode()):
   m,h=('40000',build(e)) if isinstance(e,dict) else ('100644',e);raw+=m.encode()+b' '+n.encode()+b'\0'+bytes.fromhex(h)
  return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 return build(r)
def diff(a,b):
 return [{'path':p,**({'delete':True} if p not in b else b[p])}for p in sorted(set(a)|set(b))if a.get(p,{}).get('sha')!=b.get(p,{}).get('sha')]
if __name__=='__main__':
 day,night,evening,merged=map(Path,sys.argv[1:5]);a=index(day);b=index(night);c=index(evening);m=index(merged);m0=index(merged,('night','evening'));m1=index(merged/'night');m2=index(merged/'evening')
 out={'day':{'oldTree':tree(a),'newRootOnlyTree':tree(m0),'delta':diff(a,m0)},'night':{'oldTree':tree(b),'newTree':tree(m1),'delta':diff(b,m1)},'evening':{'oldTree':tree(c),'newTree':tree(m2),'delta':diff(c,m2)},'mergedTree':tree(m),'totalFiles':len(m),'totalBytes':sum(x['size']for x in m.values())}
 print(json.dumps(out,ensure_ascii=False,indent=2))
