#!/bin/bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1
for m in evening night; do
 ( cd "surface-r29/local-$m"; python -u surface-r29/render-local.py 4 "$m" > trace.log 2>&1 ) &
done
wait
