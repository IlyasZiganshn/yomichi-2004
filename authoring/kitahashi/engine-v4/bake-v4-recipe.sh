#!/usr/bin/env bash
# Run ONLY on the lead-approved final raw V4 geometry lock, after V3 QA.
# No writes to authored source or public build; native outputs isolated.
set -euo pipefail
if [[ $# != 3 ]];then echo 'usage: bake-v4-recipe.sh FROZEN_AUTHORED NEW_NATIVE_ROOT TARGET_JSON' >&2;exit 2;fi
S=$(cd "$(dirname "$0")/.."&&pwd);D=$(realpath "$1");B=$(realpath -m "$2");TARGET=$(realpath "$3")
[[ ! -e "$B" && -d "$D" && -f "$TARGET" ]]||{ echo 'Need a new native output and exact frozen authoring' >&2;exit 2; }
N="$S/native";G="$S/surface-gi"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONPATH="$N:$G:$S/infra${PYTHONPATH:+:$PYTHONPATH}"
THREADS=${THREADS:-4};SSPP=${SURFACE_SPP:-64}
[[ "$SSPP" -ge 48 ]] || { echo 'Measured surface field requires >=48 rays' >&2;exit 2; }
mkdir -p "$B"
python "$N/geometry_lock.py" "$D" "$B/optical-lock.json"
YOMI_THREADS="$THREADS" YOMI_PROBE_SIZE=64x32 YOMI_PROBE_SPP=64 python -u "$N/bake_district.py" "$D" "$B/main" |& tee "$B/main.log"
python "$N/geometry_lock.py" "$D" --check "$B/main/optical-lock.json"
YOMI_THREADS="$THREADS" YOMI_LEGACY_SPP=48 python -u "$N/bake_legacy.py" "$D" "$B/main" "$B/legacy" |& tee "$B/legacy.log"
python "$N/verify_receivers.py" "$D" "$B/legacy" |& tee "$B/seams.log"
python -u "$N/compat_lighting.py" "$D" "$B/main" "$B/compat" --threads "$THREADS" --spp 24 --ggx 128 --cosine 256 --solar 16 |& tee "$B/compat.log"
YOMI_THREADS="$THREADS" YOMI_SUN_SPP=20 python -u "$N/bake_ground.py" "$D" "$B/main" "$B/legacy-sun" |& tee "$B/legacy-sun.log"
python -u "$N/bake_mixed_ground.py" "$D" "$B/main" "$B/mixed-sun" --width 640 --height 1536 --solar 32 --threads "$THREADS" |& tee "$B/mixed-sun.log"
# Exact per-surface targets from transport, authored refined geometry. Sibling
# surface-gi source uses native mixed_bsdf include via -I native.
python -u "$G/surface_receivers.py" "$D" "$B/main" "$TARGET" "$B/surface-gi" --samples "$SSPP" --threads "$THREADS" |& tee "$B/surface-gi.log"
python "$N/geometry_lock.py" "$D" --check "$B/main/optical-lock.json"
python "$N/install_fields.py" "$D" "$B/main" --legacy "$B/legacy" --ground "$B/legacy-sun" --check-only
python "$N/install_compat.py" "$D" "$B/main" "$B/compat" --check-only
# Surface field installer expects the staged native inputDigest; run after cook
# on the new shipping stage. Require real independent heldout gate; no synthetic.
python - "$B/surface-gi/surface-gi.json" <<'PY'
import json,sys
j=json.load(open(sys.argv[1]));q=j['heldoutQA']
assert q['samples']>0 and q['relativeLumaErrorMedian']<=.18 and q['relativeLumaErrorP90']<=.45
assert j['maxSharedSeamHalfFloatError']==0 and j['duplicateEdgeMaxInterpolationError']==0
print('Measured V4 field heldout gate:',q)
PY
echo 'Native V4 physical outputs validated. No publish; run finalize after lead GO.'
