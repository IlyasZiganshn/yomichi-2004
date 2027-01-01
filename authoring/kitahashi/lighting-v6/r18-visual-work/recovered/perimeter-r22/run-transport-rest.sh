#!/bin/bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1
P=r22-bake-tools
# Day trace started separately on exact captured geometry. Wait for its
# validated install manifest; do not run contact if probe generation failed.
for i in $(seq 1 120); do [[ -s r22-bake/day/probe-install-manifest.json ]] && break; sleep 10; done
test -s r22-bake/day/probe-install-manifest.json
for m in day evening night; do
 if [[ "$m" != day ]]; then
  python -u "$P/production.py" r22-south "$m" "r22-bake/$m" --threads 4 --points-reference r22-bake/day/points-receipt.json > "r22-bake/$m-trace.log" 2>&1
 fi
 python -u "$P/contact_rebake.py" r22-south "$m" "r22-bake/$m" "r22-bake/contact-$m" --threads 3 --spp 128 > "r22-bake/$m-contact.log" 2>&1
 python "$P/install_manifest.py" r22-south "$m" "r22-bake/$m" "r22-bake/contact-$m" "r22-bake/$m-install.json" > "r22-bake/$m-install.log" 2>&1
done
