import json,pathlib,hashlib,numpy as np
from components import GLB,root
out=pathlib.Path('aki-r16/out');p=json.load(open('r16-base/imports/placements.json'));r=json.load(open('r16-base/imports/contact-atlas.json'));models={m['id']:m for m in p['models']};rows=[]
for e in r['entries']:
 model=e['modelId'];n=models[model]['url'].split('?')[0].split('/')[-1];new=out/n
 if not new.exists():continue
 old=GLB(root/n);cand=GLB(new);assert old.j['nodes'][e['nodeIndex']]==cand.j['nodes'][e['nodeIndex']];o=old.j['meshes'][e['meshIndex']]['primitives'][e['primitiveIndex']];c=cand.j['meshes'][e['meshIndex']]['primitives'][e['primitiveIndex']];assert o==c
 checks={}
 for attr,i in o['attributes'].items():
  a,b=old.read(i),cand.read(i);assert np.array_equal(a,b);checks[attr]=hashlib.sha256(a.tobytes()).hexdigest()
 if 'indices' in o:assert np.array_equal(old.read(o['indices']),cand.read(c['indices']));checks['indices']=hashlib.sha256(old.read(o['indices']).tobytes()).hexdigest()
 rows.append({'modelId':model,'instanceIndex':e['instanceIndex'],'nodeIndex':e['nodeIndex'],'meshIndex':e['meshIndex'],'primitiveIndex':e['primitiveIndex'],'uvAccessor':e['uvAccessor'],'originalContactAdaptedSourceSha256':e['adaptedSourceSha256'],'newRawSourceSha256':hashlib.sha256(cand.raw).hexdigest(),'exactAttributeAndIndexArraySha256':checks})
print('exact contact rows',len(rows));assert len(rows)==8
(out/'contact-rows.json').write_text(json.dumps(rows,indent=2))
