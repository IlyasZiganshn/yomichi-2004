#!/bin/bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1
P=glass-r20/bake
m=$1
python -u "$P/production.py" r21-curb "$m" "r21-bake/$m" --threads 4 --points-reference r20-bake/day/points-receipt.json > "r21-bake/$m-trace.log" 2>&1
python -u "$P/contact_rebake.py" r21-curb "$m" "r21-bake/$m" "r21-bake/contact-$m" --threads 3 --spp 128 > "r21-bake/$m-contact.log" 2>&1
python "$P/install_manifest.py" r21-curb "$m" "r21-bake/$m" "r21-bake/contact-$m" "r21-bake/$m-install.json" > "r21-bake/$m-install.log" 2>&1
