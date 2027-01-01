#!/usr/bin/env bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
BASE=yomichi/v4-raw-preflight/imports
P=yomichi/transport-next
OUT="$P/refined-v4"
for X in 'aki-hinata .50 .10 .16 25000 10000' 'aki-hoshino .55 .14 .18 120000 17000' 'aki-kikuya .55 .14 .18 95000 15000' 'arch-chuo .60 .16 .20 210000 12000' 'arch-kyoto-gate .65 .18 .20 200000 16000'; do
 read -r model edge area alt faces verts <<< "$X"
 url=$(python -c 'import json,sys;d=json.load(open(sys.argv[1]));print(next(m["url"]for m in d["models"]if m["id"]==sys.argv[2]))' "$BASE/placements.json" "$model")
 mkdir -p "$OUT/$(dirname "$url")"
 echo "BEGIN $model $url" >&2
 python -u "$P/refine_coarse.py" "$BASE/$url" "$OUT/$url" --exclude "$P/targets-v4-provisional.json" --model "$model" --target-edge "$edge" --min-area "$area" --min-altitude "$alt" --max-faces "$faces" --max-add-verts "$verts" > "$OUT/$model.log"
 python -c 'import sys,json; q=json.load(open(sys.argv[1]));print(q["id"],q["modelTriangleCountBefore"],"→",q["modelTriangleCountAfter"],"new verts",q["newVertexCount"],"RSS",q["peakProcessMiB"],"MiB");assert q["peakProcessMiB"]<450' "$OUT/${url%.glb}.refinement.json"
done
