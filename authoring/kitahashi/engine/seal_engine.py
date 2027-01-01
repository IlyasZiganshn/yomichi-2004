"""Prepare a last-stage district build for the game's final checks & release packager.
Preserves originals/rollback. Supplied full mixed-scene lighting is authoritative.
"""
import argparse,hashlib,json,subprocess,sys,shutil
from pathlib import Path
E=Path(__file__).resolve().parent
def run(cmd,*args):subprocess.run([sys.executable,str(E/cmd),*map(str,args)],check=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def seal(d,assets,bake,cache,ground):
 p=d/'imports/placements.json';j=json.loads(p.read_text());assert j.get('models')and j.get('instances')
 if not all(m['url'].endswith('.glb')for m in j['models']):raise ValueError('Run on raw assembled district, not an already sealed web build')
 run('integrate_imports.py',d);run('road/install_day_road.py',d);run('install_targets.py',d);run('install_pacing.py',d)
 run('install_transport.py',bake,d,'--samples',128)
 if ground:
  src=ground/'ground-receivers.bin.gz';assert src.is_file()and (ground/'ground-report.json').is_file()
  shutil.copy2(src,d/'imports/ground-receivers.bin.gz')
  print('Native-only ground atlas supplied:',sha(src))
 run('pack_textures.py',d,'--assets-dir',assets,'--cache',cache/'texture-cook')
 run('tier_pages.py',d)
 run('pack_gzip.py',d,'--source-cache',cache/'cooked-glbs')
 j=json.loads(p.read_text())
 for row in j['models']:
  model=assets/row['url'].removesuffix('.gz');assert model.is_file() and sha(model)==row['adaptedSourceSha256'], 'changed adapted model after sealing'
 print('Sealed colour/shadow/transport/density stages on',len(j['models']),'adapted model types. Regenerate public hashes + portable build after remaining game stages.')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('dist',type=Path);a.add_argument('--assets-dir',type=Path,default=E.parent/'assets');a.add_argument('--lighting',required=True,type=Path);a.add_argument('--cache',required=True,type=Path);a.add_argument('--ground',type=Path);v=a.parse_args();seal(v.dist.resolve(),v.assets_dir.resolve(),v.lighting.resolve(),v.cache.resolve(),v.ground)
