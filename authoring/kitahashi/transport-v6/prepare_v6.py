"""Derive an exact, cook-safe V6 authored tree and optical asset mirror.
Original raw scene and K/assets never modified. P1 then P0 before lock.
"""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess,sys
PROFILE_FILES=['lighting-profile.json','sky-angular.bin.gz','sky-display.json','sky-display.bin.gz','sky-radiance.json']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(*args):subprocess.run([sys.executable,*map(str,args)],check=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('raw',type=Path);p.add_argument('source_assets',type=Path);p.add_argument('profile',type=Path);p.add_argument('out',type=Path);p.add_argument('--no-contact',action='store_true');a=p.parse_args()
 S,R,K,P,O=[x.resolve()for x in [a.source,a.raw,a.source_assets,a.profile,a.out]]
 assert not O.exists() and S!=R and K!=R and not S.name.startswith('v5-');O.mkdir(parents=True)
 N=S/'authoring/kitahashi/native';C=S/'authoring/kitahashi/contact-atlas'
 doc=json.loads((R/'imports/placements.json').read_text());assert 'surfaceGI'not in doc and 'contactAtlas'not in doc and all(m['url'].endswith('.glb') and 'adaptedSourceSha256'not in m for m in doc['models'])
 manifest={}
 for m in doc['models']:
  url=m['url'];src=R/'imports'/url;base=K/url;h=sha(src);assert base.is_file() and sha(base)==h,'Raw source differs from source assets: '+url
  manifest[m['id']]={'url':url,'sourceRawSHA256':h,'sourceAssetSHA256':h}
 D=O/'authored';shutil.copytree(R,D);G=O/'glass';run(N/'tag_clear_glass.py',D,G);glass=json.loads((G/'thin-glass-source.json').read_text())
 for model,row in glass.items():
  v=manifest[model];src=G/'imports'/v['url'];assert row['sourceSHA256']==v['sourceRawSHA256'] and sha(src)==row['derivedSHA256'];shutil.copy2(src,D/'imports'/v['url']);v['glassDerivedSHA256']=row['derivedSHA256']
 if not a.no_contact:
  Q=O/'charts';run(C/'chart_build.py',D,Q);chart=json.loads((Q/'chart-layout.json').read_text())
  for model,row in chart['sourceLineage'].items():
   v=manifest[model];expected=v.get('glassDerivedSHA256',v['sourceRawSHA256']);assert row['sourceSHA256']==expected;src=Q/'imports'/v['url'];assert sha(src)==row['derivedSHA256'];shutil.copy2(src,D/'imports'/v['url']);v['chartDerivedSHA256']=row['derivedSHA256']
 for name in PROFILE_FILES:shutil.copy2(P/name,D/name)
 # Cook and source archive must consume precisely derived authored GLBs,
 # never the old K/assets; mirror only referenced assets, preserving paths.
 M=O/'optical-assets';M.mkdir()
 for model,v in manifest.items():
  u=v['url'];src=D/'imports'/u;expected=v.get('chartDerivedSHA256',v.get('glassDerivedSHA256',v['sourceRawSHA256']));assert sha(src)==expected
  dst=M/u;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst);assert sha(dst)==expected;v['opticalAssetSHA256']=expected
 assert sha(D/'imports/placements.json')==sha(R/'imports/placements.json')
 receipt={'sourceRawPlacementsSHA256':sha(R/'imports/placements.json'),'sourceWorldSHA256':sha(R/'world.json'),'profileFilesSHA256':{x:sha(D/x)for x in PROFILE_FILES},'assets':manifest,'sourceGlassReceiptSHA256':sha(G/'thin-glass-source.json'),'chartReceiptSHA256':None if a.no_contact else sha(Q/'chart-layout.json')}
 (O/'asset-chain.json').write_text(json.dumps(receipt,indent=1))
 run(N/'preflight_v6.py',D,'--out',O/'preflight.json');run(N/'geometry_lock.py',D,O/'optical-lock.json')
 print('Frozen authored/source mirror exact:',D,M,'models',len(manifest),'asset chain',sha(O/'asset-chain.json'))
if __name__=='__main__':main()
