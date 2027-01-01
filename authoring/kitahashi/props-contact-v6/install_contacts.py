#!/usr/bin/env python3
"""Install independently validated actual contact delta after R2/R3 assembly,
before all native GI bakes and cook. Refuse changed target hashes or missing
original instance records; unrelated placement rows from other agents preserved.
"""
from pathlib import Path
import argparse,json,hashlib,math,shutil
P=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def install(root,check=False):
 root=Path(root).resolve();assert root.name not in {'v5-playable','v5-source','v6-r2-geometry','source-v6'},'use fresh authored staging root; never mutate frozen baseline'
 r=json.load(open(P/'contact-proof.json'));v=json.load(open(P/'verification/result.json'));assert v['status']=='PASS' and len(v['resolved'])==27 and not v['newExactGroups']
 im=root/'imports';mp=im/'placements.json';wp=root/'world.json';pl=json.load(open(mp));w=json.load(open(wp));models={m['id']:m for m in pl['models']};tasks=[]
 for a in r['assets']:
  mid=a['model'];old=im/a['sourceRel'];new=P/'export'/a['outputRel'];target=im/a['outputRel']
  assert models[mid]['url']==a['sourceRel'] and sha(old)==a['sourceSHA256'],f'changed input {mid}'
  assert sha(new)==a['outputSHA256'],f'changed output {mid}'
  if a['sourceRel']!=a['outputRel']:assert not target.exists(),f'variant already exists {target}'
  tasks.append((new,target))
  if a['sourceRel']==a['outputRel']:
   # Raw placements currently have no lock fields; preserve future raw locks.
   for key in ('sourceSha256','sha256'):
    if key in models[mid]:
     assert models[mid][key]==a['sourceSHA256'],(mid,key)
     models[mid][key]=a['outputSHA256']
   if 'bytes' in models[mid]:models[mid]['bytes']=a['bytes']
 for row in r['variantModels']:
  assert row['id'] not in models, f'duplicate {row["id"]}'
  pl['models'].append(row)
 for edit in r['instanceChanges']:
  ids=[i for i,q in enumerate(pl['instances']) if q==edit['old']]
  assert len(ids)==1,(edit['old'],ids)
  pl['instances'][ids[0]]=edit['new']
 # New actual trough collider, no other position / interaction / collider change.
 c=r['newCollider'];assert not any(x[-1]==c[-1] for x in w['solids'])
 w['solids'].append(c)
 def gap(x,z):
  return min(math.hypot(max(0,abs(x-s[0])-s[2]/2),max(0,abs(z-s[1])-s[3]/2)) for s in w['solids'] if s[4]>.24 and s[5]<1.6)
 clearance=min(gap(36.5+(40.2-36.5)*i/148,25.3) for i in range(149));assert clearance>.21,('changed local route',clearance)
 if not check:
  for new,target in tasks:
   target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(new,target)
   assert sha(target)==sha(new)
  mp.write_text(json.dumps(pl,ensure_ascii=False,indent=2)+'\n');wp.write_text(json.dumps(w,ensure_ascii=False,separators=(',',':'))+'\n')
 print(json.dumps({'status':'PASS','checkOnly':check,'assets':len(tasks),'exactGroupsResolved':len(v['resolved']),'newExactGroups':len(v['newExactGroups']),'corridorMinM':clearance,'sourcePlacementSHA256':r['sourcePlacementSHA256'],'installedFiles':[{ 'path':str(t.relative_to(root)), 'sha256':sha(n)} for n,t in tasks]},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--check',action='store_true');a=p.parse_args();install(a.root,a.check)
