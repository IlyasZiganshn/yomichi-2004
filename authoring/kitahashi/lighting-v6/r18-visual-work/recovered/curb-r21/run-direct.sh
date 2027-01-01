#!/bin/bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1
P=glass-r20/bake
python -u "$P/src/authoring/kitahashi/native/pack_mixed_direct.py" r21-curb r21-bake/direct-day --site-root r21-curb --legacy-mask r21-curb/kosen-static-mask.json --edge-profile r21-curb/lighting-profile.json --edge-profile r21-curb/evening/lighting-profile.json > r21-bake/direct-pack.log 2>&1
python "$P/clone_evening.py" r21-curb r21-bake/direct-day r21-bake/direct-evening > r21-bake/direct-clone.log 2>&1
for m in day evening; do
 cap="r21-bake/direct-$m"
 start=$(date +%s)
 "$P/mixed-ground" "$cap" "$cap/mixed-ground.raw" 640 1536 32 4 "$cap/moving-native-triangles.txt" > "$cap/counters.log" 2>&1
 elapsed=$(($(date +%s)-start))
 base="r20-visual"
 [[ "$m" = evening ]] && base="$base/evening"
 python curb-r21/finish_direct.py "$cap" "$base" --seconds "$elapsed" --threads 4 > "$cap/finish.log"
done
