"""Join raw deterministic native ray result to exact instance/material/source face IDs."""
import json,csv,argparse,collections,math,hashlib
from pathlib import Path
import numpy as np
P=argparse.ArgumentParser();P.add_argument('geometryAudit',type=Path);P.add_argument('visAudit',type=Path);P.add_argument('--world',type=Path,required=True);P.add_argument('--selected-only',action='store_true',help='Join exact keys actually tested, including within-owner different material');P.add_argument('--filename',default='visibility-detailed.json');a=P.parse_args();d=a.geometryAudit;o=a.visAudit
D=np.dtype([('xyz','<f4',(3,3)),('owner','<u4'),('material','<u4'),('face','<u4'),('flags','<u4')]);tr=np.memmap(d/'world-triangles.bin',D,mode='r')
ex=json.load(open(d/'extraction.json'));groups=json.load(open(d/'overlap-detailed.json'));ks=['ownerA','ownerB','matA','matB','category'];key=lambda x:tuple(int(x[k])for k in ks)
R=list(csv.DictReader(open(o/'visibility.tsv'),delimiter='\t'));selected={key(x)for x in R};G={key(x):x for x in groups if (key(x)in selected if a.selected_only else x['priority']=='P0_VALIDATE_VISUAL')};assert len(G)==len(R)
def tri(i):
 if int(i)<0:return None
 r=tr[int(i)];t=r['xyz'].astype('f8');n=np.cross(t[1]-t[0],t[2]-t[0]);n/=max(np.linalg.norm(n),1e-20);own=ex['owners'][int(r['owner'])];out={'worldTriangleIndex':int(i),'sourceOwnerIndex':int(r['owner']),'sourceFaceIndex':int(r['face']),'sourceOwner':own,'material':ex['materials'][int(r['material'])],'verticesWorldXYZ':t.tolist(),'outwardTriangleWindingNormal':n.tolist(),'drawFlags':int(r['flags'])}
 if own['kind']=='imported':
  prim=next((p for p in ex['primitives'] if p['model']==own['model'] and p['firstFace']<=r['face']<p['firstFace']+p['faces']),None)
  if prim:out.update(primitive=prim,primitiveLocalFaceIndex=int(r['face'])-prim['firstFace'])
 return out
xyz=lambda x,k:[float(x[k+s]) for s in ['X','Y','Z']] if math.isfinite(float(x[k+'X'])) else None
report=[]
for x in R:
 g=G[key(x)];assert int(x['pairsSeen'])==g['pairs'];y={k:g[k]for k in ks};y.update({k:g[k]for k in ['sourceA','sourceB','materialA','materialB','pairs','sameWinding','opposedWinding','maxExactAreaM2','sumOverlapM2']})
 y.update(classification=x['classification'],stats={k:int(x[k])for k in ['pairsSeen','pairsChecked','continuousBoxOrCull','points','raysBlocked','raysFacingCulled','raysOpen','pairsWithoutFacing']})
 if x['classification']=='EXPOSED':
  y['actualClearRayWitness']={'ordinaryReachableEyeXYZ':xyz(x,'eye'),'sharedProjectedPatchPointXYZ':xyz(x,'target'),'triangleA':tri(x['triA']),'triangleB':tri(x['triB'])}
 if int(x['blockerTri'])>=0:y['representativeActualOccluder']={'ordinaryReachableEyeXYZ':xyz(x,'blockedEye'),'patchPointXYZ':xyz(x,'blockedPoint'),'triangle':tri(x['blockerTri']),'occluderDistanceFromPatchM':float(x['blockerDistFromTarget'])}
 report.append(y)
report.sort(key=lambda x:(x['classification']!='EXPOSED',-x['maxExactAreaM2']))
counts=collections.Counter(x['classification']for x in report);stats={k:sum(q['stats'][k]for q in report)for k in ('pairsSeen','pairsChecked','continuousBoxOrCull','points','raysBlocked','raysFacingCulled','raysOpen','pairsWithoutFacing')}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
res={'scope':'Exact static triangle projection and actual opaque occlusion ray test; no runtime mutation. World collider flood .25m, ordinary connected standing/crouched eye grid .5m plus reachable capture/action faces. For every selected exact-risk polygon not already proven exposed, centroid + inward vertex samples, 48 nearest actual eyes and up to 160 azimuth/range/height-stratified whole-map eyes. Hardware depth quantization and actual visual artifacts still require live camera. EXPOSED = clear actual geometric line of sight to both drawn opaque surfaces, not necessarily observed flicker; CONTINUOUS_BOX_OR_CULL_PROOF = exact complete outward closed-box contact whose interiors cannot contain a player eye, or impossible simultaneous front-facing single-sided exact opposing surfaces; SAMPLED_OCCLUDED_UNRESOLVED = all tested rays physically blocked but finite sampling is NOT proof of all possible camera positions and unresolved release risk. No actor/train dynamic surfaces audited here.','worldSha256':sha(a.world),'geometrySceneSha256':ex['sceneSha256'],'placementSha256':ex['placementsSha256'],'eyeSampling':json.load(open(o/'walk-eyes.json')),'classificationCounts':dict(counts),'globalRayStats':stats,'pairsCountsMatched':True,'groups':report}
(o/a.filename).write_text(json.dumps(res,ensure_ascii=False,indent=2));print(dict(counts),stats)
