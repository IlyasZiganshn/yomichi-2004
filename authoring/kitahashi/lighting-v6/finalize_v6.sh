#!/usr/bin/env bash
# Cook and integrate one exact V6 optical profile; no publication.
# PREPARED is output of transport-v6/prepare_v6.py. BAKED is bake_v6.sh output.
set -euo pipefail
[[ $# == 6 ]]||{ echo 'usage: finalize_v6.sh PREPARED BAKED PROFILE NEW_RUNTIME CACHE BLOCK_CACHE';exit 2; }
S=$(cd "$(dirname "$0")/.."&&pwd);Q=$(realpath "$1");D="$Q/authored";A="$Q/optical-assets";B=$(realpath "$2");P=$(realpath "$3");T=$(realpath -m "$4");C=$(realpath -m "$5");BLOCK=$(realpath -m "$6")
[[ ! -e "$T" && -d "$D" && -d "$A" && -d "$B" && "$T" != "$D" ]];mkdir -p "$C" "$BLOCK"
N="$S/native";E="$S/engine";F="$S/engine-next";V="$S/engine-v4";V5="$S/engine-v5";V6="$S/lighting-v6";M="$S/people-machines"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONPATH="$N:$S/surface-gi:$S/infra${PYTHONPATH:+:$PYTHONPATH}"
if [[ -n "${YOMI_VENDOR_DIR:-}" ]];then export PYTHONPATH="$YOMI_VENDOR_DIR:$PYTHONPATH";fi
python - <<'PY'
import importlib.metadata
assert importlib.metadata.version('etcpak')=='0.9.15'
PY
python "$N/geometry_lock.py" "$D" --check "$B/main/optical-lock.json"
python "$F/cook-preflight.py" "$D" "$A" "$BLOCK"
node "$V/check-metric-transforms.mjs" "$D"
if [[ ! -e "$C/texture-cook" ]];then ln -s "$BLOCK" "$C/texture-cook";fi
[[ "$(realpath "$C/texture-cook")" == "$(realpath "$BLOCK")" ]]
# Independent pre-cook may be reused only against exact same freshly measured HDR.
if [[ -n "${V6_PARTIAL:-}" ]];then
  X=$(realpath "$V6_PARTIAL");python "$N/verify_cook.py" "$D" "$X" "$B/main/optical-lock.json" "$C/verified-partial.json"
  python - "$X/imports/irradiance.json" "$B/main/capture-report.json" <<'PY'
import json,sys
x=json.load(open(sys.argv[1]));r=json.load(open(sys.argv[2]));assert x['inputDigest']==r['geometryDigest'] and x['radiance']['sourceSha256']==r['sha256']['reflections.bin.gz']
PY
  cp -a "$X" "$T"
else
  cp -a "$D" "$T";python "$E/seal_engine.py" "$T" --assets-dir "$A" --lighting "$B/main" --ground "$B/legacy-sun" --cache "$C"
fi
LEGACY="$B/legacy"; FINE_ARGS=()
if [[ -f "$B/fine-walls/independent-receipt.json" && -d "$B/fine-walls/shipping-legacy" ]];then
 python "$V6/verify_native_walls.py" "$D" "$B/main" "$B/legacy" "$B/fine-walls"
 LEGACY="$B/fine-walls/shipping-legacy"; FINE_ARGS=(--fine-walls "$B/fine-walls")
fi
python "$N/install_fields.py" "$T" "$B/main" --legacy "$LEGACY" --ground "$B/legacy-sun" --authored-dist "$D" --check-only
python "$N/install_fields.py" "$T" "$B/main" --legacy "$LEGACY" --ground "$B/legacy-sun" --authored-dist "$D"
python "$N/install_compat.py" "$T" "$B/main" "$B/compat" --authored-dist "$D" --check-only
python "$N/install_compat.py" "$T" "$B/main" "$B/compat" --authored-dist "$D"
# Optional contact atlas can only ship with current physical independent receipt.
CONTACT_ARGS=()
if [[ -d "$B/contact" && -f "$B/contact/contact-atlas.json" ]];then
 python "$S/contact-atlas/install_contact.py" "$D" "$B/main" "$Q/charts" "$B/contact" "$T"
 python "$S/contact-atlas/install_contact.py" "$D" "$B/main" "$Q/charts" "$B/contact" "$T" --install
 CONTACT_ARGS=(--contact "$B/contact")
fi
# Keep V5 tested machine/train/repair runtime ABI. Temporary people bootstrap
# is removed before delivery, preserving exact shader hooks for phase migration.
python "$M/resident/integrate.py" "$T"
python "$M/machines/integrate.py" "$T"
python "$F/install.py" "$T"
python "$F/install-cascade.py" "$T"
# Profile-aware SUN6 check (zero-sun night allowed only by exact physical receipt).
SUN6="$C/install-mixed-sun-v6.py"
rm -f "$SUN6"; python "$V6/patch_mixed_sun_profile.py" "$F/install-mixed-sun.py" "$SUN6"
cp -a "$F/mixed-sun.mjs" "$C/mixed-sun.mjs"
python "$SUN6" "$T" "$B/mixed-sun/mixed-ground.bin.gz" --check-only
python "$SUN6" "$T" "$B/mixed-sun/mixed-ground.bin.gz"
python "$F/install-sky-display.py" "$T" "$P"
python "$M/runtime-v4/install.py" "$T"
python "$V5/install-probe-side.py" "$T"
python "$V/install-vertex-gi.py" "$T"
python "$S/runtime/touch-hud/apply.py" "$T"
# Pack transport only after actual contact source/cooked proof, before V6 shader
# hooks. Preserve embedded stage for independently verified fallback A/B.
BACKUP="${T}.embedded-proof";[[ ! -e "$BACKUP" ]];cp -a "$T" "$BACKUP"
python "$V5/packed-fallback/pack.py" "$T"
python "$V5/packed-fallback/audit.py" "$BACKUP" "$T"
python "$V5/packed-fallback/install-runtime.py" "$T"
python - "$BACKUP" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])/'gpu-surfaces.mjs';s=p.read_text();a="const etc=g.getExtension('WEBGL_compressed_texture_etc'),";assert s.count(a)==1
p.write_text(s.replace(a,"const diagnostic=new URL(location.href).searchParams,forceFallback=diagnostic.has('qa')&&diagnostic.has('forceFallback');const etc=forceFallback?null:g.getExtension('WEBGL_compressed_texture_etc'),"))
PY
for D0 in "$T" "$BACKUP";do
  # Exact complete current profile receipt; production cannot reuse old sky.
  R0="$C/physical-profile-receipt-$(basename "$D0").json"
  python "$V6/seal_profile_receipt.py" "$D0" "$D" "$B" "$R0" --native-dir "$N" "${CONTACT_ARGS[@]}" "${FINE_ARGS[@]}"
  python "$V6/apply_runtime.py" "$D0" "$P" --native-receipt "$R0"
  SKYFIX="$C/sky-seam-$(basename "$D0").mjs"
  python "$V6/patch_sky_seam.py" "$D0/optical-module.js" "$SKYFIX"
  cp "$SKYFIX" "$D0/optical-module.js"
  if [[ "${#FINE_ARGS[@]}" -gt 0 ]];then python "$V6/apply_native_wall_atlas.py" "$D0";fi
  python "$S/ui-v6/install_ui.py" "$D0"
  python "$S/walk-v6/install_walk.py" "$D0"
  if [[ -f "$S/ui-v6/install_lighting_ui.py" ]];then python "$S/ui-v6/install_lighting_ui.py" "$D0";fi
  python "$S/audio-v6/install_soundscape.py" "$D0"
  AAFIX="$C/screen-aa-$(basename "$D0").mjs"
  python "$V6/patch_screen_aa.py" "$D0/render.js" "$AAFIX"
  cp "$AAFIX" "$D0/render.js"
  cp "$V6/SKY-SOURCES.md" "$D0/SKY-SOURCES.md"
  printf "\nPhysical sky provenance, catalogue and attribution: SKY-SOURCES.md\n" >> "$D0/CREDITS.txt"
  node "$F/pack-visibility.mjs" "$D0"
  node "$F/test-conservative.mjs"
  node "$V/check-metric-transforms.mjs" "$D0"
  for f in main.js render.js crossing-render.js;do node --input-type=module --check < "$D0/$f";done
  for f in imports-gltf.mjs imports-render.mjs contact-atlas.mjs thin-dielectric.mjs walk-motion.mjs pocket-player.mjs;do node --check "$D0/$f";done
done
echo "V6 candidate $T; exact packed↔embedded proof, actual whole map/texture gate, trusted desktop+touch and sustained gameplay REQUIRE verification before release."
