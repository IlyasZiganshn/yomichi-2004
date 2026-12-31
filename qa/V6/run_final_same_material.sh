#!/usr/bin/env bash
# Actual meaningful same-material residual, including all previously significant
# owner/material identities; not hidden/identical/micro-contact blanket.
set -euo pipefail
[[ $# -eq 3 ]] || { echo 'usage: runtime geometryAudit outputDir'; exit 2; }
Q="$(cd "$(dirname "$0")" && pwd)";D="$(realpath "$1")";A="$(realpath "$2")";O="$(realpath -m "$3")";mkdir -p "$O"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python - "$Q" "$A" "$O" <<'PY'
import json,sys
from pathlib import Path
Q,A,O=map(Path,sys.argv[1:]);q=json.load(open(A/'overlap-detailed.json'));old=json.load(open(Q/'same-material-audit/substantial-direct.json'))['groupSummary']
name=lambda x:x.get('model',x['label'])
base=lambda m:m.split(' | proven paired physical side')[0].split(' | actual paired physical side')[0].split(' | paired physical side')[0]
known={tuple(sorted((x['a'],x['b'])))+(base(x['mat']),) for x in old}
g=[]
for x in q:
 if x['category']!=0 or x['differentMaterial']:continue
 k=tuple(sorted((name(x['sourceA']),name(x['sourceB']))))+(base(x['materialA']['label']),)
 if x['maxExactAreaM2']>.01 or x['maxExactAreaM2']>.0005 and k in known:g.append(x)
with open(O/'keys.tsv','w')as f:
 for x in g:f.write(' '.join(str(x[k])for k in ['ownerA','ownerB','matA','matB','category'])+'\n')
print('meaningful same-material exact groups incl all prior substantial witnesses',len(g),'pairs',sum(x['pairs']for x in g))
PY
LAST=$(python -c "import json;print(max(i for i,q in enumerate(json.load(open('$A/extraction.json'))['owners'])if q.get('kind')=='legacy'))")
nice -n 12 "$Q/pair-dump" "$A/world-triangles.bin" "$O/pairs.bin" "$O/keys.tsv" >"$O/pair.log" 2>&1
nice -n 12 python "$Q/same_material_compare.py" "$D" "$A" "$O/pairs.bin" "$O" >"$O/appearance.log" 2>&1
nice -n 12 "$Q/same-material-visibility" "$A/world-triangles.bin" "$O/visibility.tsv" "$A/walk-eyes.bin" "$O/appearance-targets.tsv" "$LAST" >"$O/visibility.log" 2>&1
python "$Q/report_same_material.py" "$O" --angular-threshold .00015
