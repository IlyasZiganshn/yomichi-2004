from components import GLB,root
import json,pathlib,numpy as np,hashlib
out=pathlib.Path('aki-r16/out');p=json.load(open('r16-base/imports/placements.json'));models={m['url'].split('?')[0].split('/')[-1]:m for m in p['models']};result=[]
for name in sorted(out.glob('*.glb.gz')):
 r=json.load(open(name.with_suffix('').with_suffix('.json')));old=GLB(root/name.name);new=GLB(name)
 def bbox(g):
  P=[]
  for prim in g.j['meshes'][0]['primitives']:
   v,i=g.faces(prim);P.append(v[i].reshape(-1,3))
  P=np.concatenate(P);return [P.min(0).tolist(),P.max(0).tolist()]
 ob,nb=bbox(old),bbox(new);m=models[name.name];assert m['sourceSha256']==hashlib.sha256(old.raw).hexdigest();delta=(np.asarray(nb)-np.asarray(ob)).tolist();result.append({'id':m['id'],'sourceFile':name.name,'originalRawSha256':m['sourceSha256'],'sourceSha256':hashlib.sha256(new.raw).hexdigest(),'decodedBytes':r['decodedBytes'],'transferBytes':r['transferBytes'],'gzipSha256':r['gzipSha256'],'adaptedSourceSha256Preserve':m['adaptedSourceSha256'],'originalBounds':ob,'candidateBounds':nb,'difference':delta,'addedTriangles':r['addedTriangles']});print(m['id'],'bounds delta',np.round(delta,5).tolist())
(out/'integration.json').write_text(json.dumps(result,indent=2))
