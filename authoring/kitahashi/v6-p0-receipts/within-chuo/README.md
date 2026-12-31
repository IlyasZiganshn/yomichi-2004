# Arch-chuo exact physical overlap repair

Input: original `v6-authored/imports/architecture/chuo-open.glb` SHA256
`e429964cc2d3f364745a732f0c81505924b50483c68e54148e45551e888416c8`, exact original instance at [57.16,.075,20.95], identity node and 1:1 metric translation. It must be restored to that path in an isolated reproduction; never run on the finalized runtime or repeat on already-derived assets.

The nine independent QA-visible owner/material pairs came from
`qa-v6/final-within-visibility/visibility-detailed.json` and
`qa-v6/within-source-repair/pairs.bin`. Physical material rules in
`policy.json` assign actual exposed timber, lattice, iron fitting,
tile, and washitsu trim to the coincident face while removing only the
actual clipping patch of its substrate. Opposite-facing physical planes
are single-sided only on the actual ±0.15mm overlap. All non-targeted
surfaces and original texture/material/image/source vertex bytes are
preserved. No offset, blanket culling, UV remap, or tint.
 
The first candidate used original world-f32 pair data; the final direct-source
precise pass enumerates every positive-area source-local pair in those exact
nine groups with double plane math, 1e-10m² absolute threshold, same source
geometry and metric axes. The final successor also resolves exact two
independent QA significant same-material timber witnesses (true opposite
plane pair and true same-faced triple patch), and removes the bounded
numerically zero-world-area and generated UV-zero slivers. The original
source and intermediate packs are unchanged.
 
## Reproduce from yomichi root
```bash
D=transport-v6/chuo-repair
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python "$D/make_local_source.py"
g++ -O2 -std=c++17 "$D/local_pair_dump.cpp" -o "$D/local-pair-dump"
"$D/local-pair-dump" "$D/local-source/world-triangles.bin" \
  "$D/local-source/pairs.bin" "$D/selected-keys.tsv"
python "$D/repair_chuo.py" v6-authored "$D/local-source" "$D/local-source/pairs.bin" \
  "$D/policy.json" "$D/pack-precise" --side-band .00015 --same-band .002
# Intermediate SHA ecb943221b89e36acaa05089ea3c85aff896a2fc1b4980e877ee21ce946d3e01
python "$D/final_same_material.py"
# Final SHA de03663eb2b138da38d5f6babee144fe1bac8b5277830c970df6a7b49315bee7
python "$D/local_audit.py" v6-authored/imports/architecture/chuo-open.glb \
  "$D/pack-final/architecture/chuo-open.glb" "$D/proof-final" qa-v6/pair-dump
python "$D/witness_rays.py" "$D/proof-final"
python "$D/same_material_witness.py" "$D/proof-final"
```
 
Intermediate exact alpha and normal semantics retained; materials cloned only
to represent true single-sided physical surface on geometric paired side. The
last pass adds no material or texture and preserves the precise predecessor
BIN prefix. Actual merged root whole-scene QA is separate from this isolated
source owner proof.
 
Final result: 147,609 triangles, 9/9 original cross-material and 2/2 actual
same-material independent witnesses each one physical hit. Khronos zero
errors, no generated UV-degenerate surfaces, no world-f32 degenerate
triangles, no non-unit normals; one original local near-zero geometric
triangle with positive world metric area remains unchanged. Remaining
cross-material offending selected-pair residual total 5.979192e-5m²,
max patch 3.711531e-5m² (attic).
