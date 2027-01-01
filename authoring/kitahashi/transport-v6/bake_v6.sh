#!/usr/bin/env bash
# Exact current profile/geometry. Usage: bake_v6.sh SOURCE_ROOT FROZEN_AUTHORED NEW_NATIVE_OUTPUT [CHART_SOURCE]
set -euo pipefail
[[ $# == 3 || $# == 4 ]] || { echo 'usage: bake_v6.sh SOURCE_ROOT FROZEN_AUTHORED NEW_NATIVE_OUTPUT [CHART_SOURCE]' >&2;exit 2; }
S=$(realpath "$1");D=$(realpath "$2");B=$(realpath -m "$3");[[ ! -e "$B" && -d "$D" ]]||exit 2
N="$S/authoring/kitahashi/native";C="$S/authoring/kitahashi/contact-atlas";H=$(cd "$(dirname "$0")"&&pwd)
THREADS=${THREADS:-4};[[ "$THREADS" -ge 1 && "$THREADS" -le 4 ]]
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONPATH="$N:$S/authoring/kitahashi/surface-gi:$S/authoring/kitahashi/infra${PYTHONPATH:+:$PYTHONPATH}"
avail(){ local a; a=$(awk '/MemAvailable/{print $2}' /proc/meminfo); [[ "$a" -ge 3000000 ]] || { echo 'Native phase needs >=3GiB available RAM before launch' >&2;exit 3; }; }
python - "$D" "$N" <<'PYGUARD'
from pathlib import Path
import json,sys
d,n=map(Path,sys.argv[1:]);p=json.loads((d/'lighting-profile.json').read_text())
assert not p.get('emissiveOverrides') or (n/'emitter_nee.inc').is_file(),'Nonempty lamp override profile requires separately validated native NEE source overlay'
PYGUARD
avail;mkdir -p "$B"
python "$N/preflight_v6.py" "$D" --out "$B/preflight.json"
python "$N/geometry_lock.py" "$D" "$B/optical-lock.json"
YOMI_THREADS="$THREADS" YOMI_PROBE_SIZE=64x32 YOMI_PROBE_SPP=64 python -u "$N/bake_district.py" "$D" "$B/main" |& tee "$B/main.log"
python "$N/geometry_lock.py" "$D" --check "$B/main/optical-lock.json"
python "$H/verify_capture_profile.py" "$D" "$B/main" --seal
avail
YOMI_THREADS="$THREADS" YOMI_LEGACY_SPP=48 python -u "$N/bake_legacy.py" "$D" "$B/main" "$B/legacy" |& tee "$B/legacy.log"
python "$N/verify_receivers.py" "$D" "$B/legacy" |& tee "$B/seams.log"
avail;python "$H/verify_capture_profile.py" "$D" "$B/main"
python -u "$N/compat_lighting.py" "$D" "$B/main" "$B/compat" --threads "$THREADS" --spp 24 --ggx 128 --cosine 256 --solar 16 |& tee "$B/compat.log"
avail;python "$H/verify_capture_profile.py" "$D" "$B/main"
YOMI_THREADS="$THREADS" YOMI_SUN_SPP=20 python -u "$N/bake_ground.py" "$D" "$B/main" "$B/legacy-sun" |& tee "$B/legacy-sun.log"
avail;python "$H/verify_capture_profile.py" "$D" "$B/main"
python -u "$N/bake_mixed_ground.py" "$D" "$B/main" "$B/mixed-sun" --width 640 --height 1536 --solar 32 --threads "$THREADS" |& tee "$B/mixed-sun.log"
python "$N/geometry_lock.py" "$D" --check "$B/main/optical-lock.json"
python "$N/install_fields.py" "$D" "$B/main" --legacy "$B/legacy" --ground "$B/legacy-sun" --check-only
python "$N/install_compat.py" "$D" "$B/main" "$B/compat" --check-only
python - "$S" "$B" <<'PYSOLVER'
from pathlib import Path
import json,hashlib,sys
S,B=map(Path,sys.argv[1:]);N=S/'authoring/kitahashi/native'
files=[N/'mixed_bsdf.inc',N/'district_probes.cpp',N/'legacy_receiver.cpp',N/'compat_sun.cpp',N/'mixed_ground.cpp',N/'rebuild_ground.cpp',N/'lighting_profile.py',N/'pack_mixed.py',S/'native/transport.cpp',S/'native/photo.inc',S/'native/ground.inc',N/'road_material.inc']
if (N/'emitter_nee.inc').is_file():files.append(N/'emitter_nee.inc')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
# A mode-source clone contains authoring plus the unchanged common transport root.
q={'status':'PASS','source':{p.relative_to(S).as_posix():sha(p) for p in files},'executables':{p.relative_to(B).as_posix():sha(p) for p in B.rglob('*') if p.is_file() and p.stat().st_mode&0o111 and p.read_bytes()[:4]==b'\x7fELF'}}
assert 'main/district-probes' in q['executables']
(B/'native-solver-report.json').write_text(json.dumps(q,indent=2)+'\n')
PYSOLVER
echo 'Current-profile complete native core PASS'
if [[ $# == 4 ]];then
 avail;python "$H/verify_capture_profile.py" "$D" "$B/main";python -u "$C/chart_bake.py" "$D" "$B/main" "$(realpath "$4")" "$B/contact" --spp 64 --threads "$THREADS" |& tee "$B/contact.log"
 echo 'Actual contact atlas passed native mask; independent installer and browser acceptance remain required.'
fi
