#!/bin/bash
set -euo pipefail
for i in $(seq 1 360); do
 if [ -f surface-r29/local-evening/surface-r29/production-evening/new-front-atlas.json ] && [ -f surface-r29/local-night/surface-r29/production-night/new-front-atlas.json ]; then break; fi
 if grep -q 'Traceback' surface-r29/local-evening/trace.log surface-r29/local-night/trace.log; then exit 2; fi
 sleep 5
done
[ -f surface-r29/local-evening/surface-r29/production-evening/new-front-atlas.json ]
[ -f surface-r29/local-night/surface-r29/production-night/new-front-atlas.json ]
python -u material-r30/run-visual.py > material-r30/visual-after-traces.log 2>&1
