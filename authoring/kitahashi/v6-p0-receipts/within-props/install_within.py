#!/usr/bin/env python3
"""Exact three-model source overlay; apply before native optical bake/cook."""
from pathlib import Path
import argparse,json,hashlib,shutil
P=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def install(root,check=False):
 r=Path(root).resolve();assert check or r.name not in {'v6-authored','v5-playable','v5-source','source-v6'},'fresh staging destination only'
 p=json.load(open(P/'build-proof.json'));q=json.load(open(P/'verification/result.json'));k=json.load(open(P/'verification/khronos.json'));i=json.load(open(P/'verification/integrity.json'))
 assert q['status']==k['status']==i['status']=='PASS' and q['gateContinuous'] and len(q['groups'])==6 and not q['newExactSemanticGroups']
 jobs=[]
 for a in p['assets']:
  target=r/'imports'/a['path'];source=P/'export'/a['path']
  assert sha(target)==a['sourceSHA256'],f'changed exact input {a["path"]}'
  assert sha(source)==a['outputSHA256'],f'changed exact output {a["path"]}'
  jobs.append((source,target))
 if not check:
  for s,t in jobs:
   shutil.copy2(s,t);assert sha(s)==sha(t)
 print(json.dumps({'status':'PASS','checkOnly':check,'runtime':str(r),'files':[{'path':a['path'],'sha256':a['outputSHA256']} for a in p['assets']],'noWorldPlacementGameplayMutation':True},indent=2))
if __name__=='__main__':
 c=argparse.ArgumentParser();c.add_argument('root',type=Path);c.add_argument('--check',action='store_true');a=c.parse_args();install(a.root,a.check)
