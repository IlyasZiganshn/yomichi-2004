#!/usr/bin/env python3
"""Supplemental raw same-material overlay after earlier contact install.
Vending may instead be mirrored into current source K/assets by exact SHA.
Green booth must be applied ONLY after previous contact installer generated e365... ."""
from pathlib import Path
import argparse,json,hashlib,shutil
P=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def install(root,which,check=False):
 r=Path(root).resolve();assert check or r.name not in {'v6-authored','v5-playable','v5-source','source-v6'},'fresh authored stage only'
 p=json.load(open(P/'build-proof.json'));q=json.load(open(P/'verification/result.json'));k=json.load(open(P/'verification/khronos.json'));assert q['status']==k['status']=='PASS' and q['targetedActualSubstantialPairsEliminated']==7
 jobs=[]
 for a in p['assets']:
  if which!='all' and a['model']!=which:continue
  old=r/'imports'/a['path'];new=P/'export'/a['path'];assert sha(old)==a['inputSHA256'],f'exact prior output mismatch {a["model"]}';assert sha(new)==a['outputSHA256'];jobs.append((old,new,a))
 if not check:
  for old,new,a in jobs:shutil.copy2(new,old);assert sha(old)==a['outputSHA256']
 print(json.dumps({'status':'PASS','checkOnly':check,'files':[{'model':a['model'],'path':a['path'],'sha256':a['outputSHA256']} for _,_,a in jobs],'noWorldOrPlacementMutation':True},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('runtime',type=Path);p.add_argument('--model',choices=['all','ky-vending','green-booth'],default='all');p.add_argument('--check',action='store_true');a=p.parse_args();install(a.runtime,a.model,a.check)
