#!/usr/bin/env bash
# Run only after final V5 authored lock and all SH-only physical receipts.
# Creates an entirely new staging deployment. Does not publish.
set -euo pipefail
if [[ $# != 7 ]];then echo 'usage: finalize-sh-recipe.sh AUTHORED BAKE_ROOT SKY_DIR NEW_DIST CACHE BLOCK_CACHE keep-embedded|packed-fallback' >&2;exit 2;fi
S=$(cd "$(dirname "$0")/.."&&pwd);D=$(realpath "$1");B=$(realpath "$2");SKY=$(realpath "$3");T=$(realpath -m "$4");C=$(realpath -m "$5");BLOCK=$(realpath "$6");MODE=$7
[[ ! -e "$T" && "$D" != "$T" && "$C/" != "$T/"* && -d "$BLOCK" && ( "$MODE" == 'keep-embedded' || "$MODE" == 'packed-fallback' ) ]]||{ echo 'Need new stage, external cache, explicit fallback mode' >&2;exit 2; }
N="$S/native";E="$S/engine";F="$S/engine-next";V="$S/engine-v4";P="$S/people-machines";G="$S/surface-gi";V5="$S/engine-v5"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH="$N:$G:$S/infra${PYTHONPATH:+:$PYTHONPATH}"
if [[ -n "${YOMI_VENDOR_DIR:-}" && -d "$YOMI_VENDOR_DIR" ]];then export PYTHONPATH="$YOMI_VENDOR_DIR:$PYTHONPATH";fi
python - <<'PY'
import etcpak,numpy,PIL,scipy,importlib.metadata
assert importlib.metadata.version('etcpak')=='0.9.15'
print('dependencies',importlib.metadata.version('etcpak'),numpy.__version__,PIL.__version__,scipy.__version__)
PY
# Hydrate authoritative source archive if clean checkout: verifies source SHA,
# refuses overwrite of edited raw model. Frozen authored input itself unchanged.
python "$S/hydrate_assets.py"
python "$F/cook-preflight.py" "$D" "$S/assets" "$BLOCK"
python "$N/geometry_lock.py" "$D" --check "$B/main/optical-lock.json"
node "$V/check-metric-transforms.mjs" "$D"
python "$N/install_fields.py" "$D" "$B/main" --legacy "$B/legacy" --ground "$B/legacy-sun" --check-only
python "$N/install_compat.py" "$D" "$B/main" "$B/compat" --check-only
test -f "$B/mixed-sun/mixed-ground-report.json"
python "$V5/check-sh-mode.py" "$D" "$B"
mkdir -p "$C";if [[ ! -e "$C/texture-cook" ]];then ln -s "$BLOCK" "$C/texture-cook";fi
[[ "$(realpath "$C/texture-cook")" == "$BLOCK" ]]
# Optional pre-cooked isolated stage created while sequential native jobs ran.
# Reuse only after exact authored↔cooked proof and matching main HDR capture.
if [[ -n "${V5_PARTIAL:-}" ]]; then
 Q=$(realpath "$V5_PARTIAL");[[ "$Q" != "$D" && "$Q" != "$T" && -d "$Q" ]]
 python "$N/verify_cook.py" "$D" "$Q" "$B/main/optical-lock.json" "$C/verified-partial.json"
 python - "$Q/imports/irradiance.json" "$B/main/capture-report.json" <<'PYV'
import json,sys
j=json.load(open(sys.argv[1]));r=json.load(open(sys.argv[2]))
assert j['inputDigest']==r['geometryDigest'] and j['radiance']['sourceSha256']==r['sha256']['reflections.bin.gz']
print('Exact pre-cooked V5 HDR matches final native capture')
PYV
 cp -a "$Q" "$T"
else
 cp -a "$D" "$T"
 python -u "$E/seal_engine.py" "$T" --assets-dir "$S/assets" --lighting "$B/main" --ground "$B/legacy-sun" --cache "$C"
fi
# All physical receipt installation happens BEFORE dynamic source partitioning
# or display sky/fallback file transport variants. Existing GGX reused.
python "$N/install_fields.py" "$T" "$B/main" --legacy "$B/legacy" --ground "$B/legacy-sun" --authored-dist "$D" --check-only
python "$N/install_fields.py" "$T" "$B/main" --legacy "$B/legacy" --ground "$B/legacy-sun" --authored-dist "$D"
python "$N/install_compat.py" "$T" "$B/main" "$B/compat" --authored-dist "$D" --check-only
python "$N/install_compat.py" "$T" "$B/main" "$B/compat" --authored-dist "$D"
# Verify measured road source bytes and explicit absence of experimental field.
python "$V5/check-sh-mode.py" "$T" "$B" --authored "$D"
python "$P/resident/integrate.py" "$T"
python "$P/machines/integrate.py" "$T"
python "$F/install.py" "$T"
python "$F/install-cascade.py" "$T" --check-only
python "$F/install-cascade.py" "$T"
python "$F/install-mixed-sun.py" "$T" "$B/mixed-sun/mixed-ground.bin.gz" --check-only
python "$F/install-mixed-sun.py" "$T" "$B/mixed-sun/mixed-ground.bin.gz"
python "$F/install-sky-display.py" "$T" "$SKY"
# New actor and rail wrapper: proper texture slots, current view culling,
# dynamic cascade, separate shadows. Verified source anchor rehearsal.
python "$P/runtime-v4/install.py" "$T"
python "$V5/install-probe-side.py" "$T"
# Same exact Shader SH fallback behavior as the rendered V4 diagnostic. No
# measured vertex data, empty 1×1 texture/negative offsets; reporting explicit.
python "$V/install-vertex-gi.py" "$T"
node "$V/test-vertex-gi.mjs"
# Preserve actual portrait HUD fix after every installer with main.js anchors.
python "$S/runtime/touch-hud/apply.py" "$T"
node "$S/runtime/touch-hud/test.mjs"
if [[ "$MODE" == 'packed-fallback' ]];then
 # Keep exact same staged embedded counterpart for matched ETC/no-ETC A/B.
 BACKUP="${T}.embedded-proof";[[ ! -e "$BACKUP" ]];cp -a "$T" "$BACKUP"
 python "$V5/packed-fallback/pack.py" "$T"
 python "$V5/packed-fallback/audit.py" "$BACKUP" "$T"
 python "$V5/packed-fallback/install-runtime.py" "$T"
 node "$V5/packed-fallback/test.mjs"
 # The reference still needs only QA-only forceFallback switch, without
 # external image transport changes. Both paths require trusted real Start/W/P.
 python - "$BACKUP" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])/'gpu-surfaces.mjs';s=p.read_text();a="const etc=g.getExtension('WEBGL_compressed_texture_etc'),";assert s.count(a)==1;s=s.replace(a,"const diagnostic=new URL(location.href).searchParams,forceFallback=diagnostic.has('qa')&&diagnostic.has('forceFallback');const etc=forceFallback?null:g.getExtension('WEBGL_compressed_texture_etc'),")
p.write_text(s)
PY
 node "$F/pack-visibility.mjs" "$BACKUP"
 echo "Matched unexternalized reference: $BACKUP (not part of release)"
fi
# All actual decoded model bytes now final, so visibility metadata hash correct.
node "$F/pack-visibility.mjs" "$T"
node "$F/test-abi.mjs" "$T"
node "$V/check-metric-transforms.mjs" "$T"
node "$F/test-conservative.mjs"
for f in main.js render.js crossing-render.js;do node --input-type=module --check < "$T/$f";done
for f in imports-gltf.mjs imports-render.mjs photographer-render.mjs vertex-gi.mjs;do node --check "$T/$f";done
node "$V5/check-probe-side.mjs" "$T"
python "$V5/check-sh-mode.py" "$T" "$B" --authored "$D" --runtime
echo "Private V5 SH-only runtime ready: $T (not published)."
if [[ "$MODE" == packed-fallback ]];then
 echo 'REQUIRED: matched normal ETC path (zero fallback requests) and forced no-ETC path ?qa=1&forceFallback=1 (verified local packed group requests + terminal fallback GPU type), actual Start/W/P and bit-identical fixed views vs embedded-proof. Complete HTTPS manifest including every local fallback file. Do not publish before both pass.'
fi
echo 'REQUIRED: actual V5 new room/photographer/rail/garden ordinary smoke, independent 600s stability, source checks and same canonical HTTPS release QA.'
