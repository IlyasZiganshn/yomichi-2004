#!/usr/bin/env bash
# One CPU sequential exact read-only static audit for a sealed raw or cooked
# Yomichi build. Usage: run_full_static.sh runtime source garden.json outputDir
set -euo pipefail
if [[ $# -ne 4 ]]; then echo 'usage: runtime source garden.json outputDir'; exit 2; fi
Q="$(cd "$(dirname "$0")" && pwd)"
D="$(realpath "$1")";S="$(realpath "$2")";G="$(realpath "$3")";O="$(realpath -m "$4")"
mkdir -p "$O"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
nice -n 12 python "$Q/geometry_extract.py" "$D" "$S" "$O" >"$O/extract.log" 2>&1
nice -n 12 "$Q/overlap-bvh" "$O/world-triangles.bin" "$O/overlap-groups.tsv" >"$O/overlap.log" 2>&1
python "$Q/report_overlap.py" "$O" >"$O/summary.log"
python "$Q/walk_eyes.py" "$D/world.json" "$O/walk-eyes.bin"
python - "$O" <<'PY'
import json,sys
from pathlib import Path
p=Path(sys.argv[1]);q=json.load(open(p/'overlap-detailed.json'));g=[x for x in q if x['category']==0 and x['differentMaterial']and x['maxExactAreaM2']>.0001]
with (p/'all-direct-keys.tsv').open('w')as f:
 for x in g:f.write(' '.join(str(x[k])for k in ['ownerA','ownerB','matA','matB','category'])+'\n')
print('exact P0 all different material cross/within',len(g),'pair count',sum(x['pairs']for x in g),'cross',sum(x['crossOwner']for x in g),'within',sum(not x['crossOwner']for x in g),'threshold max projected exact area >.0001m²')
PY
LAST=$(python -c "import json; print(max(i for i,q in enumerate(json.load(open('$O/extraction.json'))['owners']) if q.get('kind')=='legacy'))")
nice -n 12 "$Q/overlap-visibility" "$O/world-triangles.bin" "$O/visibility.tsv" "$O/walk-eyes.bin" "$O/walk-eyes.solids.bin" "$LAST" "$O/all-direct-keys.tsv" >"$O/visibility.log" 2>&1
python "$Q/report_visibility.py" "$O" "$O" --world "$D/world.json" --selected-only
nice -n 12 python "$Q/map_route.py" "$D/world.json" "$G" "$O/full-map-route.json"
# glTF result is authoritative for normative validation, including quantized
# formats. Capture a nonzero exit without dropping geometry/route evidence.
set +e
nice -n 12 node "$Q/khronos_validate.cjs" "$D" "$O/khronos-full.json" >"$O/khronos.log" 2>&1
K=$?
set -e
python - "$O" "$D" "$K" <<'PY'
import json,hashlib,sys,collections
from pathlib import Path
p=Path(sys.argv[1]);d=Path(sys.argv[2]);q=json.load(open(p/'extraction.json'));v=json.load(open(p/'visibility-detailed.json'));r=json.load(open(p/'full-map-route.json'));k=json.load(open(p/'khronos-full.json'))if (p/'khronos-full.json').exists()else{}
g=v['classificationCounts'];hard=q['hard'];out={'scope':'Exact raw or runtime static artifact, all imported static geometry + retained native triangles and exact P0 opaque material overlaps cross/within owner. UV review and finite visibility are not universal visual acceptance; actual browser and manually observed camera photos required.','worldSha256':hashlib.sha256((d/'world.json').read_bytes()).hexdigest(),'sceneSha256':hashlib.sha256((d/'scene.bin.gz').read_bytes()).hexdigest(),'placementsSha256':hashlib.sha256((d/'imports/placements.json').read_bytes()).hexdigest(),'staticTriangles':q['triangleCount'],'uniqueDecodedImages':q['uniqueDecodedImages'],'hardExtractionIssues':hard,'khronosExit':int(sys.argv[3]),'khronosErrorModels':k.get('errorModels'),'khronosWarningsModels':k.get('warningModels'),'allP0Classification':g,'rayStats':v['globalRayStats'],'publicRouteGoalCount':len(r['route']),'blockedPublicGoals':r['blockedGoals'],'actionsReachable':sum(x['reachable']for x in r['actionReachability']),'actionCount':len(r['actionReachability']),'actualPlanningMeters':r['plannedRouteMeters'],'privateNonpublicDiagnosticRooms':r['nonpublicDiagnosticRooms'],'directKnownClear':g.get('EXPOSED',0)==0,'allContinuousProven':sum(v for name,v in g.items()if name not in ('CONTINUOUS_BOX_OR_CULL_PROOF',))==0,'requiresActualLiveVisualReview':True,'sameMaterialExactPairsNotAutomaticallyEquivalentOrDefect':True}
out['staticHardPass']=not hard and int(sys.argv[3])==0 and not r['blockedGoals'] and out['actionsReachable']==out['actionCount'] and out['directKnownClear']
(p/'full-static-receipt.json').write_text(json.dumps(out,ensure_ascii=False,indent=2));print(out)
PY
