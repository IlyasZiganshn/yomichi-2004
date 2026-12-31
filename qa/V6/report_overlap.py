"""Convert exact world-space overlap groups to a triage report with coordinate and source labels."""
from pathlib import Path
import json,csv,collections,argparse
P=argparse.ArgumentParser();P.add_argument('audit',type=Path);a=P.parse_args();d=a.audit
j=json.load(open(d/'extraction.json'));own=j['owners'];mat=j['materials'];raw=list(csv.DictReader(open(d/'overlap-groups.tsv'),delimiter='\t'));groups=[]
for q in raw:
 for k in ('ownerA','ownerB','matA','matB','category','pairs','sameWinding','opposedWinding','vertexDuplicates','dynamicPairs','triA','triB'):q[k]=int(q[k])
 for k in ('sumOverlapM2','maxPairAreaM2','maxExactAreaM2','minPlaneSeparationM','maxPlaneSeparationM','x','y','z'):q[k]=float(q[k])
 A,B=own[q['ownerA']],own[q['ownerB']];M,N=mat[q['matA']],mat[q['matB']];q['sourceA']=A;q['sourceB']=B;q['materialA']=M;q['materialB']=N
 q['crossOwner']=q['ownerA']!=q['ownerB'];q['differentMaterial']=q['matA']!=q['matB']
 q['categoryName']=['exact-ish opaque','exact-ish alpha','near 2mm opaque','near 2mm alpha'][q['category']]
 q['priority']='P0_VALIDATE_VISUAL' if q['category']==0 and q['crossOwner'] and q['differentMaterial'] and q['maxExactAreaM2']>.0001 else 'REVIEW' if q['category']==0 else 'NEAR_REVIEW'
 groups.append(q)
def brief(q):
 return {k:q[k] for k in ('categoryName','pairs','vertexDuplicates','sumOverlapM2','maxPairAreaM2','maxExactAreaM2','triA','triB','x','y','z','minPlaneSeparationM','maxPlaneSeparationM','crossOwner','differentMaterial')}|{'a':q['sourceA'].get('model',q['sourceA']['label']),'b':q['sourceB'].get('model',q['sourceB']['label']),'labelA':q['sourceA']['label'],'labelB':q['sourceB']['label'],'matA':q['materialA']['label'],'matB':q['materialB']['label']}
p0=sorted([q for q in groups if q['priority']=='P0_VALIDATE_VISUAL'],key=lambda q:(q['maxExactAreaM2'],q['sumOverlapM2']),reverse=True)
agg=collections.Counter();npairs=collections.Counter()
for q in groups:
 key=f"{q['categoryName']} / {'cross' if q['crossOwner'] else 'within'}-owner / {'different' if q['differentMaterial'] else 'same'} material"
 agg[key]+=1;npairs[key]+=q['pairs']
modelp=collections.Counter()
for q in p0:
 modelp[(q['sourceA'].get('model',q['sourceA']['label']),q['sourceB'].get('model',q['sourceB']['label']))]+=q['pairs']
jout={'scope':'2.46M exact static placed triangles. Near-parallel positive-area world overlap, exact band <=0.15mm, near <=2mm, projected area >=1e-8m²+0.5% of smaller tri. Counts represent triangle-pair intersections, NOT unique visible damaged surfaces or area union: overlapping transparent/decals/internal shell may be intentional. P0_VALIDATE_VISUAL means unresolved exact opaque cross-owner differing material overlap risk, strict quarantine until fixed or actual verified occluded/intentional; no automatic deletion. Same-owner duplicates may still cause visual faults.','totalGroups':len(groups),'pairCount':sum(q['pairs']for q in groups),'categories':dict(agg),'categoryPairs':dict(npairs),'priorityExactCrossOwnerDifferentMaterialGroups':len(p0),'priorityExactCrossOwnerDifferentMaterialPairs':sum(q['pairs']for q in p0),'topRisk':list(map(brief,p0[:80])),'topExactOpaqueWithinAny':list(map(brief,sorted([q for q in groups if q['category']==0],key=lambda x:x['sumOverlapM2'],reverse=True)[:50])),'topModelPairsByCount':[{'a':a,'b':b,'pairs':c}for (a,b),c in modelp.most_common(30)]}
(d/'overlap-detailed.json').write_text(json.dumps(groups,ensure_ascii=False,indent=1));(d/'overlap-summary.json').write_text(json.dumps(jout,ensure_ascii=False,indent=2));print('groups',jout['totalGroups'],'pairs',jout['pairCount'],'priority',jout['priorityExactCrossOwnerDifferentMaterialGroups'],jout['priorityExactCrossOwnerDifferentMaterialPairs'])
for q in p0[:15]:
 a=brief(q);print(a['a'],'/',a['b'],'mat',a['matA'],'vs',a['matB'],'max exact',round(a['maxExactAreaM2'],4),'pairs',a['pairs'],'xyz',a['x'],a['y'],a['z'])
