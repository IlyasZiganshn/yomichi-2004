#!/usr/bin/env bash
# Root GO only, after fresh current-profile native core. Compatible with
# passed or rejected imported chart field. Preserve the coarse fallback.
set -euo pipefail
[[ $# == 3 ]] || { echo 'usage: bake_fine_walls.sh SOURCE_ROOT FROZEN_AUTHORED NATIVE_ROOT' >&2;exit 2; }
S=$(realpath "$1");D=$(realpath "$2");B=$(realpath "$3")
K="$S/authoring/kitahashi";N="$K/native";C="$K/contact-atlas";F="$K/lighting-v6";THREADS=${THREADS:-4}
[[ "$THREADS" -ge 1 && "$THREADS" -le 4 && ! -e "$B/fine-walls" ]]
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
[[ $(awk '/MemAvailable/{print $2}' /proc/meminfo) -ge 3000000 ]]||{ echo 'Need >=3GiB available RAM' >&2;exit 3; }
python "$N/geometry_lock.py" "$D" --check "$B/main/optical-lock.json"
python "$F/refine_native_walls.py" preflight "$D" "$B/fine-wall-preflight.json"
mkdir -p "$B/fine-receiver-source"
cp "$N/legacy_receiver.cpp" "$B/fine-receiver-source/legacy_receiver.cpp"
python "$F/make_legacy_fine_receiver.py" "$B/fine-receiver-source/legacy_receiver.cpp" "$B/fine-receiver-source/fine_receiver.cpp"
# Include resolution uses exact authoritative source, not a private modified copy.
c++ -O3 -std=c++17 -pthread -I "$N" "$B/fine-receiver-source/fine_receiver.cpp" -o "$B/fine-legacy-receiver"
c++ -O3 -std=c++17 -pthread "$C/chart_samples.cpp" -o "$B/fine-chart-visibility"
python -u "$F/refine_native_walls.py" trace "$D" "$B/main" "$B/legacy" "$B/fine-legacy-receiver" "$B/fine-chart-visibility" "$B/fine-walls" --spp 96 --threads "$THREADS" |& tee "$B/fine-walls.log"
python "$F/verify_native_walls.py" "$D" "$B/main" "$B/legacy" "$B/fine-walls" --receipt "$B/fine-walls/independent-receipt.json"
python "$N/install_fields.py" "$D" "$B/main" --legacy "$B/fine-walls/shipping-legacy" --ground "$B/legacy-sun" --check-only
echo 'Fine retained source wall field passed; use shipping-legacy only after verified runtime YFS3 gate.'
