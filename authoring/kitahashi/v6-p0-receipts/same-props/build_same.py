"""Source-aware exact same-material contact patches. Inputs are the accepted
post-within vending source and post-contact booth raw model. Do not alter
placements or globally change doubleSided/UV/material state."""
from pathlib import Path
import sys,json,copy,hashlib,collections
import numpy as np
P=Path(__file__).resolve().parent;ROOT=P.parent
# Reuse the already verified geometric partition & QA-compatible pair solver.
sys.path.insert(0,str(ROOT/'props-within-v6'))
from mesh_doc import read,acc,prims,inst,cross
from examine_pairs import pair_scan
from build_within import pack,index,emit_fragments,clip_face
# Prior contact merge is not imported as build_contacts to avoid module name
# conflicts; booth is handled by exact append-only fragments as vending.
SHA=lambda x:hashlib.sha256(x).hexdigest()
K=ROOT/'source-v6/authoring/kitahashi/assets';RAW=ROOT/'v6-authored/imports'
SOURCES={'ky-vending':(K/'district/vending.glb','district/vending.glb','b4cf4a4dd89f3d7fa69f63d5afc5fa020e526309b2c573d8fed81ca985add3ee'),'green-booth':(RAW/'infra/green-booth.glb','infra/green-booth.glb','e3652402360bcab1908e3e4e2cacf6a38f71def7bd000324513adc25c93b5eaa')}
PLACEMENTS={'ky-vending':{'position':[43.12,.034,21.83],'yaw':0,'scale':1},'green-booth':{'position':[25.45,.035,21.9],'yaw':0,'scale':1}}
def components(T):
 edge=collections.defaultdict(list);parent=list(range(len(T)))
 def root(i):
  while i!=parent[i]:parent[i]=parent[parent[i]];i=parent[i]
  return i
 def join(i,j):
  a,b=root(i),root(j);parent[b]=a
 for i,t in enumerate(T):
  vv=[tuple(np.round(p,6)) for p in t]
  for u,v in zip(vv,vv[1:]+vv[:1]):edge[tuple(sorted((u,v)))].append(i)
 for rr in edge.values():
  for o in rr[1:]:join(rr[0],o)
 groups=collections.defaultdict(list)
 for i in range(len(T)):groups[root(i)].append(i)
 return lambda i:groups[root(i)]
def build(mid,src,rel,expected):
 raw=src.read_bytes();assert SHA(raw)==expected,(mid,SHA(raw));j,b=read(src);original=bytes(b);pp=list(prims(j,b));X=inst(PLACEMENTS[mid])
 pi=7 if mid=='ky-vending' else 0
 n,me,pi0,p,P0,I,T,M=pp[pi];assert pi0==pi
 W=(T@X[:3,:3].T+X[:3,3]).astype('f4')
 # Original exact QA face keys; vending's preceding Material.010 indices
 # were edited by previous accepted patch but primitive7 geometry is identical.
 if mid=='ky-vending':
  old=ROOT/'props-within-v6/install-rehearsal/imports/district/vending.glb'
  # v6-authored is still old raw source on this run, guard exact source prefix.
  prior=RAW/'district/vending.glb';j0,b0=read(prior)
  priorp=list(prims(j0,b0))[7];assert np.array_equal(priorp[6],T) and np.array_equal(priorp[5],I)
  comp=components(T);keep=sorted(comp(288));drop=sorted(comp(492));assert len(keep)==3 and len(drop)==25
  note='Foreground red trim source component (3 triangles, 90.76um closer at actual witness) preserved; broader 25-face panel clipped only beneath strip.'
 else:
  keep=[5598,5599];drop=[986,987,5610,5611]
  assert all(np.max(abs(T[x,:,2]+.35))<1e-6 for x in keep+drop)
  note='Continuous green exterior centre-column rear face retained; two internal shelf/bracket rear caps clipped only under exterior post footprint.'
 A=W[keep];B=W[drop];pairs=pair_scan(A,B);exact=[r for r in pairs if r['exact']]
 print(mid,'physical contact source exact pairs',len(exact),'all measured near pairs',len(pairs),flush=True)
 assert all(r['same'] for r in pairs) and exact
 target=collections.defaultdict(list)
 # Only the measured contact between these source-defined role components.
 # Include all positive near intersections so sub-ratio slivers are not re-
 # introduced when retained substrate fragments are triangulated.
 for r in pairs:target[drop[r['j']]].append(r)
 gone=np.zeros(len(I),bool);frags=[];area=0.
 for i,entries in sorted(target.items()):
  ws,ar=clip_face(W[i],entries)
  if ws is None:continue
  gone[i]=True;frags.extend((i,w) for w in ws);area+=float(ar)
 assert gone.any() and not gone[keep].any()
 oldm=copy.deepcopy(j['materials']);oldimg=copy.deepcopy(j['images'])
 p['indices']=index(j,b,I[~gone]);emit_fragments(j,b,original,me,p,I,frags)
 assert j['materials']==oldm and j['images']==oldimg and bytes(b[:len(original)])==original
 dest=P/'export'/rel;dest.parent.mkdir(parents=True,exist_ok=True);result=pack(j,b);dest.write_bytes(result)
 return {'model':mid,'path':rel,'inputSHA256':expected,'outputSHA256':SHA(result),'bytes':len(result),'primitive':pi,'material':p['material'],'sourceFaceCount':len(I),'authorityFaces':keep,'backingFaces':drop,'removedSourceFaces':np.flatnonzero(gone).tolist(),'retainedFaceIDs':np.flatnonzero(~gone).tolist(),'fragmentOriginFaces':[i for i,w in frags],'sourcePairCountExact':len(exact),'sourcePairsExact':[{'authorityFace':keep[r['i']],'backingFace':drop[r['j']],'exactAreaM2':float(r['exactArea'])} for r in exact],'sourceMeasuredNearPairs':len(pairs),'trimAreaM2':area,'sourceDecision':note}
if __name__=='__main__':
 proof=[build(mid,s,rel,h) for mid,(s,rel,h) in SOURCES.items()]
 (P/'build-proof.json').write_text(json.dumps({'assets':proof,'patchesPriorContactOutputOnly':True,'materialAndPositionUnchanged':True},indent=2)+'\n')
 for q in proof:print(q['model'],q['outputSHA256'],'cut',q['trimAreaM2'],'removed',q['removedSourceFaces'],'fragments',len(q['fragmentOriginFaces']))
