"""Atomic authored V6 nature overlay; validate *all* old/new rows before modifying any file.
Use only in a new RAW staging directory before physical native/GPU optical lock and bake.
This script never overwrites frozen known builds; it is independent of renderer/runtime code.
"""
from pathlib import Path
import json,hashlib,os,sys,tempfile
D=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest();J=lambda p:json.loads(p.read_text());dump=lambda x:(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n').encode()
def append_unique(xs,ys,key):
 for y in ys:
  same=[x for x in xs if key(x)==key(y)]
  if same:assert same==[y],('ledger conflict',key(y))
  else:xs.append(y)
def apply(root):
 root=root.resolve();assert root.is_dir() and not (root/'manifest.json').exists() and root.name not in ['v3-sealed','v4-sealed','v5-playable','sealed-v5-test','v6-r2-geometry','v5-raw-recovered','source-v6','v5-source'], 'new raw staging only';I=root/'imports';p=I/'placements.json';w=root/'world.json';Q=J(D/'delta.json');M=J(p);W=J(w);assert not M.get('textureStorage');A=I/'credits';prior={x['id']:x for x in M['models']};changes={};rows=M['instances'];sol=W['solids'];plans=[];status=[]
 # Stage exact bytes and source registrations. Refuse conflicting IDs/assets.
 for x in Q['models']:
  id=x['id'];u=x['url'];g={k:x[k]for k in ['id','url']};b=(D/'pack'/u).read_bytes();assert sha(b)==x['sha256'];target=I/u
  if id in prior:assert g==prior[id] and target.is_file() and sha(target.read_bytes())==x['sha256'],('model conflict',id)
  else:assert not target.exists() or sha(target.read_bytes())==x['sha256'];M['models'].append(g);plans.append((target,b))
 for r in Q['rows']:
  old,new=r['old'],r['new'];matches=[i for i,t in enumerate(rows)if t.get('landmark')==old['landmark']];assert len(matches)==1,(old['landmark'],matches);i=matches[0];assert rows[i] in [old,new],('placement conflict',old['landmark'],rows[i]);state=rows[i]==new;status.append(state);rows[i]=new
  a,b=r['oldSolids'],r['newSolids']
  if b:
   if state:
    assert not any(x in sol for x in a) and all(sol.count(x)==1 for x in b),('installed collider conflict',old['landmark'])
   else:
    assert all(sol.count(x)==1 for x in a) and not any(x in sol for x in b),('raw collider conflict',old['landmark'])
    k=sol.index(a[0])if a else len(sol)
    for x in a:sol.remove(x)
    sol[k:k]=b
  # No broad box/no old invisible collision, actual old action and walk graph unchanged.
 assert len(set(status))==1,'partially installed overlay, restore raw stage snapshot';assert len(set(x['id']for x in M['models']))==len(M['models']);assert sum(1 for x in rows if x['model'] in {v['id']for v in Q['models']})==len(Q['rows'])
 W['district']['onlineModelTypes']=len(M['models']);W['district']['placements']=len(rows)
 # Merge instead of replacing previously licensed source facts and visibility cook locks.
 ns=A/'nature-sources.json';facts=A/'nature-asset-facts.json';co=A/'canopy-visibility.json';c=J(ns);f=J(facts);o=J(co);append_unique(c,Q['sources'],lambda x:x['source'])
 for k,v in Q['assetFacts'].items():
  assert k not in f or f[k]==v,('source fact conflict',k);f[k]=v
 append_unique(o['models'],Q['canopyRows'],lambda x:x['asset']);o['triangles']=sum(x['triangles']for x in o['models']);o['rays']=sum(x['uniquePositionNormals']*x['raysPerSample']for x in o['models'])
 lines=['Authentic Nature V6 — licensed source mesh geometry, original photographs and PBR, in a connected Japanese district. No Afterlight model, image or code.']+[f"{v['name']} — {v['author']} — {v['license']} {v['licenseURL']} — {v['source']}" for v in Q['sources']]+['Adaptation: metric roots and scale, source duplicate/degenerate pine triangles only removed, official cutout alpha, MikkTSpace source-derived tangents, model-local ambient visibility glTF UV1. Exact source and derived asset hashes: nature-v6-source-lock.json. No author endorsement.']
 credits=root/'CREDITS.txt';c0=credits.read_text();add='imports/credits/CREDITS-NATURE-V6.txt';c0=c0 if add in c0 else c0.rstrip()+'\n'+add+'\n'
 plans.extend([(p,dump(M)),(w,dump(W)),(ns,dump(c)),(facts,dump(f)),(co,dump(o)),(A/'CREDITS-NATURE-V6.txt',('\n'.join(lines)+'\n').encode()),(A/'nature-v6-source-lock.json',dump({'version':Q['version'],'inputGeometry':Q['inputGeometry'],'sourceFiles':J(D/'SOURCE-LOCK.json'),'sources':Q['sources'],'models':Q['models'],'expandedGeometryBudget':Q['expandedGeometryBudget']})),(credits,c0.encode())])
 # Stage all changed bytes first. os.replace leaves any shared hardlinked input inode untouched.
 pending=[]
 try:
  for path,b in plans:
   a=path.read_bytes()if path.exists()else None
   if a==b:continue
   path.parent.mkdir(parents=True,exist_ok=True)
   f=tempfile.NamedTemporaryFile(dir=path.parent,prefix='.nature-v6-',delete=False)
   with f:f.write(b);f.flush();os.fsync(f.fileno())
   os.chmod(f.name,0o644);pending.append((Path(f.name),path));changes[str(path.relative_to(root))]=[sha(a)if a is not None else None,sha(b)]
  for tmp,path in pending:os.replace(tmp,path)
 finally:
  for tmp,path in pending:tmp.unlink(missing_ok=True)
 print(json.dumps(changes,indent=2));return changes
if __name__=='__main__':apply(Path(sys.argv[1]))
