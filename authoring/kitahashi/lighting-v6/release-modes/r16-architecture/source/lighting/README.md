# Mixed direct-solar receiver rebake for R16

This output updates ONLY the two existing mixed direct-sun receiver layers (SUN6 layers 4 and 5) for the exact frozen R16 geometry. It does not alter the four original native-ground layers, the radiance/IBL, contact atlas, other native indoor/legacy GI, or their earlier proofs. The old R15 receiver map is retained as the comparison and legacy-layer source. No browser is used.

## Source lineage
The original authoritative source files from user project main are under
src/authoring/kitahashi/native/ and src/native/; the original ray kernel
mixed_ground.cpp and C++ dependencies mixed_bsdf.inc, road_material.inc and
transport.cpp are unchanged. The original 3.5 million-face limit and 1536MiB
memory estimate guard are unchanged. The direct-only Python packer is a
targeted derivative of pack_mixed.py, adapting local URL query handling, verifying
actual distributed sourceSha256 and byte lengths, reading verified fallback
payload offsets and exact shared external raster hashes, adding explicit
legacy-native mask verification, and preserving only texture alpha samples
needed by the actual direct visibility calculation. The direct-only kernel
does not sample BRDF color/roughness/normal textures. Existing road-BRDF
contract was not silently validated: changed palette shader hashes and original
contract are both recorded, and declared irrelevant to the direct ray test.

Exact source geometry: 3,356,517 triangles of which 23,372 are selected original
edge-scene opaque casters; 140 static model sources, 634 instance transforms,
1,454 material records, 42 deduplicated sampled alpha images. Source mask
1,024 original legacy face IDs is validated against the decoded native scene
SHA and world source SHA. Previously documented 72 moving pump source IDs
are separately remapped and excluded by original C++ logic. No dynamic train
or moving NPCs are introduced.

The measured edge mesh SHA is a70e8079cf9ddf1adab0c1e7b5cc63fe8053dd85911e957f6c9dd519fe9307da.
Of 327,651 edge triangles, retain only potential cast geometry after exact
source opaque prefix and depth shader discard semantics (native tile 1 and
upward tile 7 not casting; foliage tiles 8/10/23 source texture alpha cutoff .5;
separate clear-glass suffix does not enter the source edge depth pass).
Potential intersection uses conservative continuous solar disk projection bounds for
each AABB over all receiver altitudes [-.30,.8], both receiver regions, both
physical profiles, 15mm margin. Day 105 candidate triangles, evening 23,351;
union 23,372. Nonselected 291,799 eligible opaque faces cannot reach either
receiver rectangle for the supplied solar disk and height bounds. No fake
shadow simplification or geometry omission in the reachable set.

Day and evening share immutable geometry capture only after independently
verifying all 140 decoded model hashes and byte lengths, legacy source SHA,
ordered instance transforms, all 48 legacy map hashes, 62 exact alpha source
payload hashes, native mask, edge source. Separate measured angular sky
and solar profile wires are preserved. The evening physically low sun is
recomputed independently over the complete grids, not copied from day.

## Reproduction (from workspace root)
Requires Python/NumPy/Pillow/SciPy and c++17.

```sh
c++ -O3 -std=c++17 -pthread r16-mixed/src/authoring/kitahashi/native/mixed_ground.cpp -o r16-mixed/mixed-ground
OPENBLAS_NUM_THREADS=1 python r16-mixed/src/authoring/kitahashi/native/pack_mixed_direct.py r16-final r16-mixed/final-day --site-root r16-final --legacy-mask r16-final/kosen-static-mask.json --edge-profile r16-final/lighting-profile.json --edge-profile r16-final/evening/lighting-profile.json
OPENBLAS_NUM_THREADS=1 python r16-mixed/clone_evening.py r16-final r16-mixed/final-day r16-mixed/final-evening
r16-mixed/mixed-ground r16-mixed/final-day r16-mixed/final-day/mixed-ground.raw 640 1536 32 6 r16-mixed/final-day/moving-native-triangles.txt > r16-mixed/final-day/counters.log
r16-mixed/mixed-ground r16-mixed/final-evening r16-mixed/final-evening/mixed-ground.raw 640 1536 32 4 r16-mixed/final-evening/moving-native-triangles.txt > r16-mixed/final-evening/counters.log
python r16-mixed/finish.py r16-mixed/final-day r16-base --seconds <measured-seconds> --threads 6
python r16-mixed/finish.py r16-mixed/final-evening r16-base/evening --seconds <measured-seconds> --threads 4
```

Install **ground-receivers.bin.gz** (SUN6 combined runtime atlas) plus
mixed-ground-report.json for each relevant profile, updating the deployment file
manifest. Do NOT install the standalone mixed-ground.bin.gz (YSM1 proof artifact).
Night mode has zero direct solar and remains untouched. Exact SHA and raw
prefix verification are in the per-mode reports.
