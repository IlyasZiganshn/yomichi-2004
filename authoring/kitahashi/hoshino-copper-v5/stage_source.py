"""Create a self-contained isolated overlay, preserving all other V4/V5 source. Use the exact matching current authoring/kitahashi directory as input.
Does not mutate input or accept an unknown asset revision."""
from pathlib import Path
import argparse,json,hashlib,shutil
P=Path(__file__).resolve().parent;pack=P/'pack';A=argparse.ArgumentParser();A.add_argument('--input',type=Path,required=True);A.add_argument('--out',type=Path,required=True);a=A.parse_args();B=a.input.resolve();O=a.out.resolve();assert O!=B and not O.is_relative_to(B) and not O.exists();J=lambda p:json.loads(p.read_text());sh=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
oldGLB=B/'assets/architecture/aki-hoshino.glb';oldSha=sh(oldGLB);assert oldSha in ('bccadc7f156bc4fd45cfbbce1e425f1701ced52aa20e76aa137454637a1b937b','e6f2619b6cf1252bd879085d7f0e47f06a7e80b52e0149159eb681e4d1258a86','fb6495cc60a1a607bfd6e44ba66f817ec5159e57cb9bc2a0e876b5ad0b28b5ac')
R=J(B/'manifests/architecture-removals.json');bind=J(B/'manifests/architecture-placements.json');n=J(B/'manifests/names.json');ids=[243,*range(297,304)];assert all(n[i].startswith('E1 Hoshino Shashinkan')for i in ids);assert any(q['id']=='aki-hoshino' and q['url']=='architecture/aki-hoshino.glb' for q in bind['models']);assert sum(q['model']=='aki-hoshino'and q['position']==[3.67,0,7.3]for q in bind['instances'])==1
for k in ('manifests','assets/architecture','credits','surface-gi'):(O/k).mkdir(parents=True)
new=pack/'architecture/aki-hoshino.glb';ref=J(pack/'architecture/aki-hoshino.refinement.json');assert sh(new)==ref['refinedSha256'];R['objectNames']=sorted(set(R['objectNames'])|{n[i]for i in ids});(O/'manifests/architecture-removals.json').write_text(json.dumps(R,indent=2,ensure_ascii=False));shutil.copy2(new,O/'assets/architecture/aki-hoshino.glb')
if (B/'credits/aki-hoshino-provenance.json').is_file():shutil.copy2(B/'credits/aki-hoshino-provenance.json',O/'credits/HOSHINO-before-copper-historical-provenance.json')
shutil.copy2(pack/'aki-hoshino-provenance.json',O/'credits/aki-hoshino-provenance.json');shutil.copy2(pack/'HOSHINO-REPAIR-CREDITS.txt',O/'credits/HOSHINO-REPAIR-CREDITS.txt')
for po in ('surface-gi/aki-hoshino.refinement.json','credits/SURFACE-REFINEMENT-provenance.json','surface-gi/provenance.json'):
 f=B/po
 if not f.exists():continue
 data=J(f)
 if po.endswith('.refinement.json'):
  shutil.copy2(f,O/'surface-gi/aki-hoshino.before-copper-historical.refinement.json');shutil.copy2(pack/'architecture/aki-hoshino.refinement.json',O/po)
 else:
  arr=data['models'];entry=next(q for q in arr if q['model']=='aki-hoshino');hist=data.setdefault('historicalModelRefinements',[]);hist.append({**entry,'supersededBy':'Hoshino source copper repair V5'});entry.update(J(pack/'model-validation.json'))
  data['newTrianglesAdded']=sum(m['refinedFaces']-m['sourceFaces']for m in arr);data['newVerticesAdded']=sum(m['addedVertices']for m in arr);data['maxPeakProcessMiB']=max(m['peakProcessMiB']for m in arr);(O/po).write_text(json.dumps(data,indent=2,ensure_ascii=False))
if (B/'surface-gi/budget.json').exists():
 old=J(B/'surface-gi/budget.json');shutil.copy2(B/'surface-gi/budget.json',O/'surface-gi/budget-v4-historical.json');old['needsRecalculation']=True;old['budgetPass']=False;old['fixture']='Historical budget invalidated by exact Hoshino source correction; recalculate on current V5 target geometry before any measured GI acceptance.';(O/'surface-gi/budget.json').write_text(json.dumps(old,indent=2))
print('V4b/V5 exact Hoshino',oldSha,'->',sh(new),'native removals ONLY',ids,'no placement changes, all other models and all North/props manifests preserved.')
