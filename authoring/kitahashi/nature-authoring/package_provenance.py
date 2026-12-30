"""Write only provenance of assets actually used. Do not claim authorship, listening or visual parity."""
from pathlib import Path
import json,hashlib
P=Path(__file__).resolve().parent;S=P/'source';O=P/'out';W=P/'working';R=O/'provenance';R.mkdir(exist_ok=True)
ids={r['id'].removeprefix('nature-') for r in json.loads((O/'nature-placements.json').read_text())['models']}
spec=json.loads((W/'modelspec.json').read_text());usage={}
for id in sorted(ids):
 src=spec[id]['source'];usage.setdefault(src,[]).append(id)
rows=[]
for k,mid in usage.items():
 if k=='street-tree':d={'name':'Town Street Tree Kit','author':'Free Game 3D Assets','source':'https://3d.freegameui.net/models/town-street-tree-kit','file':'https://3d-api.freegameui.net/files/models/town-street-tree-kit/19b2b9ff7c68/glb.glb?dl=1','license':'CC0-1.0','licenseURL':'https://3d.freegameui.net/license'}
 elif k in ('tokuwa','bonsai'):
  j=json.loads((S/(k+'.json')).read_text());assert j['license']['slug']=='by';d={'name':j['name'],'author':j['user']['displayName'],'source':j['viewerUrl'],'license':'CC-BY-4.0','licenseURL':'https://creativecommons.org/licenses/by/4.0/','file':'https://huggingface.co/datasets/allenai/objaverse/resolve/main/glbs/'+('000-080/' if k=='tokuwa' else '000-011/')+j['uid']+'.glb'}
 elif k=='rock_moss':
  md=json.loads((S/'rock-index.json').read_text())['gltf']['1k']['gltf'];d={'name':'Rock Moss Set 01','author':'Kless Gyzen / Poly Haven','source':'https://polyhaven.com/a/rock_moss_set_01','file':md['url'],'license':'CC0-1.0','licenseURL':'https://polyhaven.com/license','includes':md['include']}
 else:
  j=json.loads((S/(k+'.json')).read_text());assert j['license']=='CC0-1.0';d={'name':j['name'],'author':'Free Game 3D Assets','source':j['page'],'license':'CC0-1.0','licenseURL':'https://3d.freegameui.net/license','file':j['url']}
 path=(S/(k+'.glb')) if k!='rock_moss' else S/'rock_moss/rock_moss.gltf';d['fileBytes']=path.stat().st_size;d['sha256']=hashlib.sha256(path.read_bytes()).hexdigest();d['modelIds']=mid
 d['modifications']='Blender transform/metric anchoring, selected objects, geometry and texture optimization, cutout and physically-based material adaptation. No author endorsement.'
 if k=='tokuwa':d['modifications']+=' Original cultivar leaf channels adapted to green summer pigment; retained authored leaf silhouettes/UVs and trunk.'
 rows.append(d)
(R/'nature-sources.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
(R/'CREDITS-nature.txt').write_text('YOMICHI 2004: adapted outdoor 3D models\n\n'+'\n\n'.join(f'{d["name"]} — {d["author"]}\n{d["source"]}\n{d["license"]} ({d["licenseURL"]})\n{d["modifications"]}' for d in rows)+'\n')
(R/'nature-asset-facts.json').write_text(json.dumps({i:{**spec[i],'runtimeBytes':(O/'imports'/'nature'/(i+'.glb')).stat().st_size,'runtimeSHA256':hashlib.sha256((O/'imports'/'nature'/(i+'.glb')).read_bytes()).hexdigest()} for i in sorted(ids)},ensure_ascii=False,indent=2))
print('asset licenses',len(rows),'runtime models',len(ids))
