import sys,json,collections,hashlib
from pathlib import Path
import numpy as np
sys.path.insert(0,'legacy-r16/deps');sys.path.insert(0,'r16-kyoto')
from shapely.geometry import Polygon
from build import *
from build_horizon import rect
import audit_all_overlap
OUT=Path('r16-crossfix/out');audit_all_overlap.OUT=OUT
old=Path('r16-kyoto/out/higashi-west-r16.glb.gz');new=OUT/'higashi-west-r16.glb.gz'
o=next(x for x in json.load(open('r16-kyoto/out/horizon-receipt.json'))if x['modelId']=='horizon-west')
r=json.load(open(OUT/'higashi-west-r16.glb.json'));name='kyoh_data_data75__13'
def fps_glb(p):
 _,d,a=read(p);C=collections.Counter();positions=[]
 for q in d['meshes'][0]['primitives']:
  ix=a(q['indices']).reshape(-1,3);xyz=a(q['attributes']['POSITION'])[ix];ns=a(q['attributes']['NORMAL'])[ix];uv=a(q['attributes']['TEXCOORD_0'])[ix];positions.extend(xyz.reshape(-1,3));mat=d['materials'][q['material']]['name']
  for p,n,t in zip(xyz,ns,uv):C[(mat,p.astype('f4').tobytes(),n.astype('f4').tobytes(),t.astype('f4').tobytes())]+=1
 return C,np.asarray(positions)
def fps_target(x):
 j=next(j for j,h in enumerate(x['houses'])if h['name']==name);h=x['houses'][j];w=Writer();seed=int(name.split('__')[-1])+j*71
 house(w,name,h['width'],h['depth'],h['height'],h['elevation'],h['centerLocal'],h['yaw'],h['brief'],seed,far=True)
 C=collections.Counter()
 for k,parts in w.parts.items():
  for p,n,uv,_ in parts:C[('R16 physical '+k,p.astype('f4').tobytes(),np.tile(n,(3,1)).astype('f4').tobytes(),uv.astype('f4').tobytes())]+=1
 return C
a,A=fps_glb(old);b,B=fps_glb(new);u,v=fps_target(o),fps_target(r);assert all(a[k]>=n for k,n in u.items()) and all(b[k]>=n for k,n in v.items())
assert a-u==b-v,'unrelated triangle changes'
unchanged_count=sum((a-u).values())
assert np.array_equal(A.min(0),B.min(0)) and np.array_equal(A.max(0),B.max(0)),(A.min(0),A.max(0),B.min(0),B.max(0))
# All 81 own reconstructed building oriented footprint pairs across actual 12 groups.
allr=json.load(open('r16-kyoto/out/near-receipt.json'))+[r if x['modelId']=='horizon-west'else x for x in json.load(open('r16-kyoto/out/horizon-receipt.json'))];H=[]
for x in allr:
 for h in x['houses']:
  c=np.array(h['centerLocal'])+np.array(x['placement']['position'])[[0,2]];d=np.array([h['width'],h['depth']]);P=Polygon(rect(c,d,h['yaw']));Q=Polygon(rect(c,d*np.array([.86,.85]),h['yaw']))
  H.append((x['modelId'],h['name'],P,Q))
pairs=[]
for i,(m,a,P,Q)in enumerate(H):
 for n,b,R,S in H[i+1:]:
  ar=P.intersection(R).area
  if ar>1e-6:
   pairs.append({'groupA':m,'nameA':a,'groupB':n,'nameB':b,'roofProjectionM2':ar,'bodyProjectionM2':Q.intersection(S).area,'roofA_bodyB_M2':P.intersection(S).area,'bodyA_roofB_M2':Q.intersection(R).area})
proof=json.load(open(OUT/'southeast-clearance-proof.json'))
for p in pairs:
 if {p['nameA'],p['nameB']}=={proof['near'],proof['horizon']}:p.update(verticalClearanceM=proof['verticalClearanceM'],actual3DIntersection=False)
report={'houses':len(H),'testedPairs':len(H)*(len(H)-1)//2,'projectedOverlapPairs':pairs,'unresolvedCrossGroupPairs':[p for p in pairs if p.get('actual3DIntersection',True)],'oldTargetTriangles':sum(u.values()),'newTargetTriangles':sum(v.values()),'unchangedOtherTriangleCornersPositionNormalUVAndMaterialCount':unchanged_count,'originalGroupAABBExact':True,'oldBounds':[A.min(0).tolist(),A.max(0).tolist()],'newBounds':[B.min(0).tolist(),B.max(0).tolist()]}
(OUT/'all-81-crossgroup-audit.json').write_text(json.dumps(report,indent=2));print(report,flush=True)
audit_all_overlap.audit(new)
