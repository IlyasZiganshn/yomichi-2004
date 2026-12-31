"""Output small, reviewable overlay files, NEVER edit the input authoring checkout itself.
Usage: python stage_source.py --input /path/to/current/authoring/kitahashi --out /path/to/empty/source-overlay
Then review and merge the output over an isolated copy of /authoring/kitahashi.
"""
from pathlib import Path
import argparse,shutil,json,hashlib
P=Path(__file__).resolve().parent;R=P/'pack';p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();B=a.input.resolve();O=a.out.resolve();assert O!=B and not O.is_relative_to(B) and not O.exists(),'Input must remain untouched and output must be a new folder.'
rd=lambda p:json.loads(p.read_text());old=rd(B/'manifests/architecture-placements.json');rem=rd(B/'manifests/architecture-removals.json');add=rd(R/'aki-north-placements.json');rm=rd(R/'aki-north-removals.json');names=set(rd(B/'manifests/names.json'));count=len(rm['objectNames']);assert all(q in names for q in rm['objectNames']);assert len(rm['objectNames'])==len(set(rm['objectNames']));assert set(q['id']for q in old['models']).isdisjoint(q['id']for q in add['models'])
for k in ['models','instances']:old[k]+=add[k]
rs=rem['objectNames'];assert isinstance(rs,list);rem['objectNames']=sorted(set(rs+rm['objectNames']))
scope=['manifests','assets/architecture','credits']
for s in scope:(O/s).mkdir(parents=True,exist_ok=True)
for n,val in [('architecture-placements',old),('architecture-removals',rem)]:(O/'manifests'/(n+'.json')).write_text(json.dumps(val,indent=2,ensure_ascii=False))
for q in add['models']:
 f=R/q['url'];source=rd(R/(q['id']+'-provenance.json'));assert hashlib.sha256(f.read_bytes()).hexdigest()==source['adapted_sha256'];shutil.copy2(f,O/'assets'/q['url']);shutil.copy2(R/(q['id']+'-provenance.json'),O/'credits'/(q['id']+'-provenance.json'))
shutil.copy2(R/'NORTH-SIGN-OFL.txt',O/'credits'/'NORTH-SIGN-OFL.txt');shutil.copy2(R/'AKI-NORTH-CREDITS.txt',O/'credits'/'AKI-NORTH-CREDITS.txt');shutil.copy2(R/'AKI-NORTH-provenance.json',O/'credits'/'AKI-NORTH-provenance.json');print('New',O,':',len(add['models']),'GLBs;',count,'explicit native replaced mesh names; zero altered colliders, rooms, actions or pre-existing instances.')
