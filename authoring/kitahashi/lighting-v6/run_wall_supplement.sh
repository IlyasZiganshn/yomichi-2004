#!/usr/bin/env bash
# Usage: run_wall_supplement.sh RAW CURRENT_NATIVE_BAKE NEW_WORK [PRIMARY_SPP] [PHASE_OFFSET] [OLD_TRI_SETS]
# Only exact existing verified day fine receiver binary is allowed. Fresh source lock required.
set -euo pipefail
[[ $# -ge 3 && $# -le 6 ]]
R=$(realpath "$1");B=$(realpath "$2");W=$(realpath -m "$3");P=${4:-512};SEED=${5:-0};TRIS=${6:-'13700,13701;13754,13755;13690,13691'};D=$(cd "$(dirname "$0")" && pwd);F="$B/fine-walls";EXE="$B/fine-legacy-receiver";CPU=${YOMI_WALL_CPUS:-7,8};THREADS=${YOMI_WALL_THREADS:-2};[[ ! -e "$W"&& -x "$EXE" ]]
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python "$D/supplement_native_walls.py" prepare "$R" "$B/main" "$B/legacy" "$F" "$W" --old-triangle-groups "$TRIS" --primary-spp "$P" --phase-offset "$SEED"
python - "$W/jobs.json" "$EXE" <<'PY'
import sys,json,hashlib
from pathlib import Path
j=json.load(open(sys.argv[1]));assert hashlib.sha256(Path(sys.argv[2]).read_bytes()).hexdigest()==j['nativeBinarySHA256']
PY
# Clear release-specific memory budget; never mark a killed trace as passing.
while read -r gid ps hs pp hp;do
 for case in primary holdout;do
  if [[ "$case" == primary ]];then spp=$ps;phase=$pp;else spp=$hs;phase=$hp;fi
  avail=$(awk '/MemAvailable/{print $2}' /proc/meminfo);[[ $avail -ge 4000000 ]] || { echo 'Insufficient RAM before physical wall trace; not accepted';exit 3; }
  setsid taskset -c "$CPU" nice -n 12 "$EXE" "$B/main" "$W/group-$gid/$case.jobs" "$W/group-$gid/$case.raw" "$spp" "$THREADS" "$phase" & pid=$!
  while kill -0 "$pid" 2>/dev/null;do
   if [[ $(awk '/MemAvailable/{print $2}' /proc/meminfo) -lt 3145728 ]];then kill -TERM -- -"$pid" 2>/dev/null || true;wait "$pid"||true;echo 'RAM guard aborted, not accepted';exit 3;fi;sleep 3
  done;wait "$pid"
 done
done < <(python - "$W/jobs.json" <<'PY'
import json,sys
for j in json.load(open(sys.argv[1]))['groups']:print(j['group'],j['primarySPP'],j['holdoutSPP'],j['primaryPhase'],j['holdoutPhase'])
PY
)
python "$D/supplement_native_walls.py" pack "$R" "$B/main" "$B/legacy" "$F" "$W"
python "$D/supplement_native_walls.py" verify "$R" "$B/main" "$B/legacy" "$F" "$W"
sha256sum "$W/supplement-report.json"
