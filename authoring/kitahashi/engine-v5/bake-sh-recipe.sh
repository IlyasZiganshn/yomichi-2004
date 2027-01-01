#!/usr/bin/env bash
# V5 production core: exact measured mixed geometry/material/sky, physically
# integrated district SH + full GGX/legacy/solar. No experimental vertex field.
set -euo pipefail
if [[ $# != 2 ]];then echo 'usage: bake-sh-recipe.sh FROZEN_AUTHORED NEW_NATIVE_ROOT' >&2;exit 2;fi
S=$(cd "$(dirname "$0")/.."&&pwd);D=$(realpath "$1");B=$(realpath -m "$2")
[[ ! -e "$B" && -d "$D" ]]||{ echo 'Need a new native output and exact frozen authoring' >&2;exit 2; }
N="$S/native";G="$S/surface-gi"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONPATH="$N:$G:$S/infra${PYTHONPATH:+:$PYTHONPATH}"
THREADS=${THREADS:-4}
mkdir -p "$B"
python "$N/geometry_lock.py" "$D" "$B/optical-lock.json"
python - "$D" "$B/optical-lock.json" <<'PYROAD'
from pathlib import Path
import json,sys
D=Path(sys.argv[1]); j=json.load(open(sys.argv[2])); assert 'measuredRoad' in j['components'] and (D/'materials/road/NATIVE-CONTRACT.json').is_file(), 'V5 must stage exact physical road before baking'
p=json.loads((D/'imports/placements.json').read_text());assert 'surfaceGI' not in p and not (D/'imports/surface-gi.json').exists() and not (D/'imports/surface-gi.bin.gz').exists()
PYROAD
YOMI_THREADS="$THREADS" YOMI_PROBE_SIZE=64x32 YOMI_PROBE_SPP=64 python -u "$N/bake_district.py" "$D" "$B/main" |& tee "$B/main.log"
python "$N/geometry_lock.py" "$D" --check "$B/main/optical-lock.json"
YOMI_THREADS="$THREADS" YOMI_LEGACY_SPP=48 python -u "$N/bake_legacy.py" "$D" "$B/main" "$B/legacy" |& tee "$B/legacy.log"
python "$N/verify_receivers.py" "$D" "$B/legacy" |& tee "$B/seams.log"
python -u "$N/compat_lighting.py" "$D" "$B/main" "$B/compat" --threads "$THREADS" --spp 24 --ggx 128 --cosine 256 --solar 16 |& tee "$B/compat.log"
YOMI_THREADS="$THREADS" YOMI_SUN_SPP=20 python -u "$N/bake_ground.py" "$D" "$B/main" "$B/legacy-sun" |& tee "$B/legacy-sun.log"
python -u "$N/bake_mixed_ground.py" "$D" "$B/main" "$B/mixed-sun" --width 640 --height 1536 --solar 32 --threads "$THREADS" |& tee "$B/mixed-sun.log"
python "$N/geometry_lock.py" "$D" --check "$B/main/optical-lock.json"
python "$N/install_fields.py" "$D" "$B/main" --legacy "$B/legacy" --ground "$B/legacy-sun" --check-only
python "$N/install_compat.py" "$D" "$B/main" "$B/compat" --check-only
# A positive production ABI receipt is explicit: no rejected/stale per-vertex
# data, only current source matched native captures and district SH/GGX.
python - "$D" "$B" <<'PYMODE'
from pathlib import Path
import json,sys
D,B=map(Path,sys.argv[1:]);lock=json.loads((B/'main/optical-lock.json').read_text());capture=json.loads((B/'main/capture-report.json').read_text());doc=json.loads((D/'imports/placements.json').read_text())
assert 'measuredRoad' in lock['components'] and (D/'materials/road/NATIVE-CONTRACT.json').is_file(),'V5 requires matching physical scan material lock'
assert 'surfaceGI' not in doc and not (D/'imports/surface-gi.json').exists() and not (D/'imports/surface-gi.bin.gz').exists(),'Stale experimental field forbidden'
(B/'surface-mode.json').write_text(json.dumps({'mode':'district-sh-only','experimentalVertexField':False,'canonicalGeometry':lock['canonicalGeometry'],'inputDigest':capture['geometryDigest'],'method':'Current measured mixed-scene HDR SH/GGX, four-bounce indirect, full legacy and solar fields. No per-vertex surface irradiance claimed.'},indent=1)+'\n')
print('V5 production SH-only physical core validated, no vertex-field claim')
PYMODE
echo 'Native V5 physical outputs validated. No publish; run finalize after lead GO.'
