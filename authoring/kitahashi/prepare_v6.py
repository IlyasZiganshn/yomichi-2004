"""Assemble V6 source geometry before physical profile-specific native transport.
Only new raw staging directories; no frozen candidate edits.
"""
from pathlib import Path
import argparse,subprocess,sys,shutil,json,hashlib,gzip
import numpy as np
K=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('--profile',choices=['day','evening','night'],default='day');p.add_argument('--work',type=Path,required=True);p.add_argument('--geometry-only',action='store_true');a=p.parse_args();D=a.raw.resolve();W=a.work.resolve();assert D.is_dir() and not W.exists() and D.name not in ['v5-playable','v5-raw-recovered','v5-source']
W.mkdir(parents=True)
def run(f,*args):subprocess.run([sys.executable,str(f),*map(str,args)],check=True)
run(K/'prepare_v5.py',D)
repair=K/'architecture-repair-v6';target=W/'scene-native-v6.bin.gz'
run(repair/'apply_native_patch.py',D/'scene.bin.gz',repair/'native-repair-r5.json',K/'manifests',target)
target2=W/'scene-native-v6-backing.bin.gz'
run(repair/'apply_native_patch.py',target,repair/'terrain-backing-final.json',K/'manifests',target2)
target3=W/'scene-native-v6-same-material.bin.gz'
run(repair/'apply_native_same_material.py',target2,repair/'native-same-material-final.json',K/'manifests',target3)
shutil.copy2(target3,D/'scene.bin.gz')
# Source-grounded fitted vegetation package is applied after the exact native repair.
run(K/'props-contact-v6/install_contacts.py',D,'--check')
run(K/'props-contact-v6/install_contacts.py',D)
run(K/'nature-v6/apply.py',D)
run(K/'same-material-v6/apply.py',D)
# Keep original 406979 canonical packed triangle IDs, but regenerate
# actual conservative occlusion metadata from the new physical surfaces.
run(K.parent/'visibility/prepare_occlusion.py',D,D/'opaque-rects.json')
w=D/'world.json';j=json.loads(w.read_text());raw=gzip.decompress((D/'scene.bin.gz').read_bytes());v=np.frombuffer(raw,dtype=[('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')]).reshape(-1,3);assert len(v)==406979;j['district']['oldTrianglesReplaced']=int((v['flag'][:,0]==-1).sum());j['district']['onlineModelTypes']=len(json.loads((D/'imports/placements.json').read_text())['models']);j['build']='Аки и Кита-хаси · Август 2004 · Тихая прогулка';w.write_text(json.dumps(j,ensure_ascii=False,separators=(',',':')))
# Stable authored sky and optical sun source; no runtime day/night color swap.
profile=K/'lighting-v6'/a.profile
for n in ['lighting-profile.json','sky-angular.bin.gz','sky-display.bin.gz','sky-display.json','sky-radiance.json']:shutil.copy2(profile/n,D/n)
print('V6 repaired geometry and source optical profile:',a.profile)
if a.geometry_only:sys.exit(0)
# Derive actual clear thin sheets first, then independent physical atlas UVs.
glass=W/'clear-glass';charts=W/'contact-charts'
run(K/'native/tag_clear_glass.py',D,glass);shutil.copytree(glass/'imports',D/'imports',dirs_exist_ok=True)
run(K/'contact-atlas/chart_build.py',D,charts);shutil.copytree(charts/'imports',D/'imports',dirs_exist_ok=True)
# Source assets mirror for exact GPU cooking. Keep authoritative source models
# pristine and prove raw final source bytes without treating derived UV as art.
mirror=W/'optical-assets';shutil.copytree(K/'assets',mirror)
doc=json.loads((D/'imports/placements.json').read_text());receipt={}
for m in doc['models']:
 f=D/'imports'/m['url'];g=mirror/m['url'];g.parent.mkdir(parents=True,exist_ok=True)
 if not g.exists() or f.read_bytes()!=g.read_bytes():shutil.copy2(f,g)
 receipt[m['id']]={'path':m['url'],'rawSHA256':hashlib.sha256(f.read_bytes()).hexdigest()}
(W/'optical-asset-receipt.json').write_text(json.dumps(receipt,indent=2))
run(K/'native/geometry_lock.py',D,W/'optical-lock.json')
