#!/usr/bin/env bash
# Reproducible v3 source-to-sealed runtime. WAIT for root's GO; this is a heavy
# cook after all native jobs finish. Do not run on live public or authored tree.
set -euo pipefail
if [[ $# != 6 ]]; then
 echo "usage: $0 AUTHORED NATIVE_BAKE_ROOT MEASURED_SKY_DIR NEW_DIST EXTERNAL_CACHE EXISTING_BLOCK_CACHE" >&2;exit 2
fi
S=$(cd "$(dirname "$0")/.." && pwd)
D=$(realpath "$1"); B=$(realpath "$2"); SKY=$(realpath "$3"); T=$(realpath -m "$4"); C=$(realpath -m "$5"); BLOCK=$(realpath "$6")
[[ "$T" != "$D" && ! -e "$T" && -d "$D" && -d "$BLOCK" ]] || { echo 'Require a brand-new staging destination and external cache' >&2;exit 2; }
[[ "$C" != "$T" && "$C/" != "$T/"* ]] || { echo 'Cache may not live beneath build' >&2;exit 2; }
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
# Executor-specific installed vendor path; otherwise install build dependencies
# etcpak==0.9.15, numpy, Pillow in your own virtual environment first.
if [[ -n "${YOMI_VENDOR_DIR:-}" && -d "$YOMI_VENDOR_DIR" ]]; then export PYTHONPATH="$YOMI_VENDOR_DIR${PYTHONPATH:+:$PYTHONPATH}"; fi
python - <<'PY'
import etcpak, numpy, PIL, importlib.metadata
assert importlib.metadata.version('etcpak')=='0.9.15'
print('cook dependencies:',importlib.metadata.version('etcpak'),numpy.__version__,PIL.__version__)
PY
N="$S/native"; E="$S/engine"; F="$S/engine-next"; P="$S/people-machines"
python "$F/cook-preflight.py" "$D" "$S/assets" "$BLOCK"
python "$N/install_fields.py" "$D" "$B/main" --legacy "$B/legacy" --ground "$B/legacy-sun" --check-only
python "$N/install_compat.py" "$D" "$B/main" "$B/compat" --check-only
test -f "$B/mixed-sun/mixed-ground-report.json"
test -f "$B/mixed-sun/mixed-ground.bin.gz"
mkdir -p "$C"
if [[ ! -e "$C/texture-cook" ]]; then ln -s "$BLOCK" "$C/texture-cook"; fi
[[ "$(realpath "$C/texture-cook")" == "$BLOCK" ]] || { echo 'Unexpected texture cache location' >&2;exit 2; }
cp -a "$D" "$T"
# This stage cooks PBR resources, creates ETC2/EAC density pages, preserves
# canonical decoded GLB/source mapping and filters GGX only once.
python -u "$E/seal_engine.py" "$T" --assets-dir "$S/assets" --lighting "$B/main" --ground "$B/legacy-sun" --cache "$C"
# Native input verification accepts only the proved authored/cooked equivalence.
python "$N/install_fields.py" "$T" "$B/main" --legacy "$B/legacy" --ground "$B/legacy-sun" --authored-dist "$D" --check-only
python "$N/install_fields.py" "$T" "$B/main" --legacy "$B/legacy" --ground "$B/legacy-sun" --authored-dist "$D"
python "$N/install_compat.py" "$T" "$B/main" "$B/compat" --authored-dist "$D" --check-only
python "$N/install_compat.py" "$T" "$B/main" "$B/compat" --authored-dist "$D"
# Dynamic runtime only; the actual rigged capsule source was already in the
# locked v3 authoring bank. These hooks verify cooked lineage before use.
python "$P/resident/integrate.py" "$T"
python "$P/machines/integrate.py" "$T"
python "$F/install.py" "$T"
node "$F/pack-visibility.mjs" "$T"
python "$F/install-cascade.py" "$T" --check-only
python "$F/install-cascade.py" "$T"
python "$F/install-mixed-sun.py" "$T" "$B/mixed-sun/mixed-ground.bin.gz" --check-only
python "$F/install-mixed-sun.py" "$T" "$B/mixed-sun/mixed-ground.bin.gz"
python "$F/install-sky-display.py" "$T" "$SKY"
node "$F/test-abi.mjs" "$T"
node "$F/test-conservative.mjs"
node --input-type=module --check < "$T/main.js"
node --input-type=module --check < "$T/render.js"
node --check "$T/imports-render.mjs"
echo "SEALED private runtime: $T"
echo "Not published. Run root's final manifest, dependency gate, physical gameplay and 600s/HTTPS QA."
