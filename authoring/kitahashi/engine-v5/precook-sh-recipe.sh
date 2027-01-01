#!/usr/bin/env bash
# Lead GO only, after exact main V5 HDR output ready. One-core (nice10)
# external cache reuse; full legacy/compat/sun/dynamic pending.
set -euo pipefail
if [[ $# != 5 ]];then echo 'usage: precook-sh-recipe.sh AUTHORED BAKE_ROOT NEW_PARTIAL EXTERNAL_CACHE EXISTING_BLOCK_CACHE' >&2;exit 2;fi
S=$(cd "$(dirname "$0")/.."&&pwd);D=$(realpath "$1");B=$(realpath "$2");T=$(realpath -m "$3");C=$(realpath -m "$4");BLOCK=$(realpath "$5");CPU=${COOK_CPU:-8}
[[ -d "$D" && ! -e "$T" && "$D" != "$T" && "$C/" != "$T/"* && -d "$BLOCK" ]]||{ echo 'Need exact authored scene + new private partial + external cache' >&2;exit 2; }
N="$S/native";F="$S/engine-next"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
if [[ -n "${YOMI_VENDOR_DIR:-}" && -d "$YOMI_VENDOR_DIR" ]];then export PYTHONPATH="$YOMI_VENDOR_DIR${PYTHONPATH:+:$PYTHONPATH}";fi
python - <<'PY'
import etcpak,numpy,PIL,importlib.metadata
assert importlib.metadata.version('etcpak')=='0.9.15'
print('deps',importlib.metadata.version('etcpak'),numpy.__version__,PIL.__version__)
PY
python "$S/hydrate_assets.py"
mkdir -p "$C"
python "$F/cook-preflight.py" "$D" "$S/assets" "$BLOCK" | tee "$C/preflight.json"
python "$N/geometry_lock.py" "$D" --check "$B/main/optical-lock.json"
python - "$D" "$B/main/optical-lock.json" <<'PYROAD'
from pathlib import Path
import json,sys
D=Path(sys.argv[1]);j=json.load(open(sys.argv[2]));assert 'measuredRoad'in j['components']and(D/'materials/road/NATIVE-CONTRACT.json').is_file()
q=json.loads((D/'imports/placements.json').read_text());assert 'surfaceGI' not in q and not(D/'imports/surface-gi.json').exists()and not(D/'imports/surface-gi.bin.gz').exists()
PYROAD
python "$N/install_fields.py" "$D" "$B/main" --check-only
node "$S/engine-v4/check-metric-transforms.mjs" "$D" > "$C/normal-matrix-before.json"
taskset -c "$CPU" true
if [[ ! -e "$C/texture-cook" ]];then ln -s "$BLOCK" "$C/texture-cook";fi
[[ "$(realpath "$C/texture-cook")" == "$BLOCK" ]]
avail=$(awk '/MemAvailable/{print $2}' /proc/meminfo)
[[ "$avail" -ge 2097152 ]]||{ echo 'Low system RAM; defer private cook.' >&2;exit 74; }
cp -a "$D" "$T"
# Do NOT install ground or dynamic scripts in this partial. Only main mixed
# HDR/GGX, base renderer/stable targets/texture density cook/gzip geometry.
setsid taskset -c "$CPU" nice -n 10 python -u "$S/engine/seal_engine.py" "$T" --assets-dir "$S/assets" --lighting "$B/main" --cache "$C" > "$C/cook.log" 2>&1 &
pid=$!;echo "V5 partial cooked process group $pid single CPU $CPU"
while kill -0 "$pid" 2>/dev/null;do
 avail=$(awk '/MemAvailable/{print $2}' /proc/meminfo)
 printf '%s %s KiB available\n' "$(date -u +%H:%M:%S)" "$avail" >> "$C/memory.log"
 if (( avail < 2097152 ));then echo "RAM guard: $avail KiB; terminating only own cook" >&2;kill -TERM -- "-$pid" 2>/dev/null||true;wait "$pid"||true;exit 74;fi
 sleep 3
done
wait "$pid";cat "$C/cook.log"
taskset -c "$CPU" nice -n 10 python "$N/verify_cook.py" "$D" "$T" "$B/main/optical-lock.json" "$C/verify-cook.json"
node "$S/engine-v4/check-metric-transforms.mjs" "$T" > "$C/normal-matrix-after.json"
# Physical road bytes must survive texture/engine sealing unchanged.
python - "$D" "$T" <<'PYROAD'
from pathlib import Path
import sys,hashlib,json
D,T=map(Path,sys.argv[1:]);files=['day-road.mjs','materials/road/NATIVE-CONTRACT.json',*['materials/road/'+v for v in ['civil-field.webp','surface0-color.webp','surface1-color.webp','surface0-nrough.webp','surface1-nrough.webp']]]
for f in files:assert hashlib.sha256((D/f).read_bytes()).digest()==hashlib.sha256((T/f).read_bytes()).digest(),f
p=json.loads((T/'imports/placements.json').read_text());assert 'surfaceGI'not in p
print('V5 exact measured road bytes preserved; partial remains SH-only, no field marker.')
PYROAD
echo 'V5 PARTIAL ONLY; all other physical/dynamic/touch/cascade/external visibility stages pending. No browser/publish.'
echo "Finalize only after all native receipts: V5_PARTIAL=$T finalize-sh-recipe.sh ..."
