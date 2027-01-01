#!/bin/bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1
P=r22-bake-tools
python -u "$P/src/authoring/kitahashi/native/pack_mixed_direct.py" r22-south r22-bake/direct-day --site-root r22-south --legacy-mask r22-south/kosen-static-mask.json --edge-profile r22-south/lighting-profile.json --edge-profile r22-south/evening/lighting-profile.json > r22-bake/direct-pack.log 2>&1
python "$P/clone_evening.py" r22-south r22-bake/direct-day r22-bake/direct-evening > r22-bake/direct-clone.log 2>&1
for m in day evening; do
 cap="r22-bake/direct-$m"; start=$(date +%s)
 "$P/mixed-ground" "$cap" "$cap/mixed-ground.raw" 640 1536 32 4 "$cap/moving-native-triangles.txt" > "$cap/counters.log" 2>&1
 elapsed=$(($(date +%s)-start));base="r21-curb"; [[ "$m" = evening ]] && base="$base/evening"
 python "$P/finish_direct.py" "$cap" "$base" --seconds "$elapsed" --threads 4 > "$cap/finish.log"
done
