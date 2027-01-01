from pathlib import Path
import sys,json,hashlib,collections,numpy as np
P=Path(__file__).resolve().parent;R=P.parent
sys.path.insert(0,str(R/'source-v6/authoring/kitahashi/people-machines/resident'))
from gltfutil import GL
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
S=R/'source-v6/authoring/kitahashi';old=GL(S/'people-machines/machines/capsule-rigged.glb')
raw=GL(S/'assets/district/capsule.glb');rig=GL(P/'capsule-rigged.glb');cook=GL(P/'cooked-before.glb');cRig=GL(P/'cooked-rigged.glb')
def mats(G):return G.g['materials']
def prims(G):return G.g['meshes'][0]['primitives']
def matname(G,p):return mats(G)[p['material']]['name']
def moving(G):return next(p for p in prims(G) if matname(G,p)=='Kitahashi | physical rotary grip')
def firstBase(G):return next(p for p in prims(G) if matname(G,p)=='Base_Color')
def triples(G,p):return G.a(p['indices']).reshape(-1,3)
def counter(G,p):return collections.Counter(map(tuple,triples(G,p)))
def attrib_equal(A,ap,B,bp):
 assert set(ap['attributes'])==set(bp['attributes'])
 for k,v in ap['attributes'].items():assert np.array_equal(A.a(v),B.a(bp['attributes'][k])),k
def verify(A,B,label):
 aa=firstBase(A);bb=firstBase(B);mv=moving(B)
 assert counter(A,aa)==counter(B,bb)+counter(B,mv)
 assert len(triples(B,mv))==402
 attrib_equal(A,aa,B,bb);attrib_equal(A,aa,B,mv)
 assert prims(B)[-1] is mv
 assert A.g['images']==B.g['images'] and A.g['textures']==B.g['textures'] and A.g['samplers']==B.g['samplers'] and A.g['nodes']==B.g['nodes'] and A.g.get('extensionsRequired')==B.g.get('extensionsRequired')
 assert B.g['materials'][:-1]==A.g['materials'] and {**B.g['materials'][-1],'name':A.g['materials'][aa['material']]['name']}==A.g['materials'][aa['material']]
 assert B.raw[:A.g['buffers'][0]['byteLength']]==A.raw[:A.g['buffers'][0]['byteLength']]
 # Every non-crank original primitive, including the additional Base_Color
 # clipped substrate fragment primitive and the original label primitives,
 # remains identical byte-for-byte across the split.
 ia=prims(A).index(aa)
 for i,p in enumerate(prims(A)):
  if i==ia:continue
  q=prims(B)[i];assert p==q and np.array_equal(triples(A,p),triples(B,q));attrib_equal(A,p,B,q)
 total0=sum(len(triples(A,p)) for p in prims(A));total1=sum(len(triples(B,p)) for p in prims(B));assert total0==total1==16610
 return {'label':label,'baseBefore':len(triples(A,aa)),'fixedAfter':len(triples(B,bb)),'jointAfter':len(triples(B,mv)),'totalGeometryBefore':total0,'totalGeometryAfter':total1,'nonCrankPrimitivesPreserved':len(prims(A))-1,'sourceLabelIndicesAndUVUnchanged':True,'sourceClippedBaseFragmentPrimitivePreserved':True,'imagesTexturesSamplersNodesMaterialIdentical':True,'binaryPrefixIdentical':True}
proof=[verify(raw,rig,'corrected raw source'),verify(cook,cRig,'exact current day cooked decoded')]
# The exact 402 crank source index triples and all associated rest attributes
# match the old accepted rig, which preceded the new substrate contact cut.
assert counter(old,moving(old))==counter(rig,moving(rig))==counter(cRig,moving(cRig))
attrib_equal(old,moving(old),rig,moving(rig));attrib_equal(rig,moving(rig),cRig,moving(cRig))
assert old.g['asset']['extras']['rotaryRig']['pivotMeters']==rig.g['asset']['extras']['rotaryRig']['pivotMeters']==[-.0015,.3425,.217]
assert rig.g['asset']['extras']['rotaryRig']['axis']=='local+Z'
q=json.load(open(P/'kinetic.json'));assert q['upstreamAdaptedSHA256']==sha(S/'assets/district/capsule.glb') and q['riggedSHA256']==sha(P/'capsule-rigged.glb')
row=next(x for x in json.load(open(R/'v6-day-pre-cook/imports/placements.json'))['models'] if x['id']=='ky-capsule')
assert row['sourceSha256']==sha(P/'cooked-before.glb') and row['adaptedSourceSha256']==q['upstreamAdaptedSHA256']
result={'status':'PASS','proof':proof,'exact402JointIndexTriplesAndAllAttributesMatchOldAcceptedRig':True,'rigPivotMeters':[-.0015,.3425,.217],'axis':'local+Z','oldRigSHA256':sha(S/'people-machines/machines/capsule-rigged.glb'),'rawSourceSHA256':q['upstreamAdaptedSHA256'],'rawRiggedSHA256':q['riggedSHA256'],'cookedUnriggedSHA256':sha(P/'cooked-before.glb'),'cookedRiggedDecodedSHA256':sha(P/'cooked-rigged.glb'),'kineticSHA256':sha(P/'kinetic.json')}
(P/'proof.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
