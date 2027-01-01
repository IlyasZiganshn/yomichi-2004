# August district / Nature V6 source overlay (R2 proof)
The package replaces 37 existing plant placements from the exact `v6-r2-geometry` source. It adds nine actual licensed authored model variants, not procedural crowns. The large trained pine is one only; the young sparse beech is one only; the detailed terracotta pot is one only. Four distinct fern scans and two actual shrub geometries are used where real ground supports them. Four marginal requests were rejected and retained the old rows rather than planting on unproved substrate. It is **not** a whole-district photorealism or real-player acceptance claim; see root's exact later full-game visual and walk QA.

* Source geometry independent fit: `QA/independent-r2.json`, exact source placement/world/native SHA, 37/37 actual roots, simultaneous full model/context finite triangle intersection zero (even opaque worst-case alpha cards), exact low-height mesh clearance to real reachable route centerlines >=0.443071 m. No changed walk or action fields. Three prominent plants have ≥44 actual source target rays from existing public walking lines. Reconstructed wood/ceramic collisions cover 100% exact clipped projected vertices, measured conservative maximum projected extra area distance ≤0.086 m; minimum R=.21-expanded collider clearance from main path ≥2.94 m. Existing plant branch above walking height does not block a public path.
* Geometry increment 294,968 faces net (37,402 old →332,370 new), one detailed pine, one pot. Pine source exact stacked bark faces and zero-area remnants removed, unique visible actual branch geometry retained; source needle sheets unchanged. Pot source 53,930 earth triangles kept because reduced topology caused measurable visual surface deviations. No source-derived billboards or synthetic meshes substitute for original silhouette.
* Official Khronos glTF validation exact 0 errors/0 warnings all nine authored and nine canopy-cooked meshes. Actual Blender MikkTSpace with source UV/normal and no face-corner geometry change. All original image/attribute/index bytes remain unchanged through indirect visibility bake; only std glTF ambient occlusion LUT and UV1 added. PBR roughness, normal, diffuse and authored alpha come from licensed source. `QA/optical-equivalence.json` demonstrates exact GLB byte lineage for native and GPU path.
* `QA/source-comparison.jpg` is the same CPU-diagnostic isolated asset raster, not a game screenshot. `QA/v5-street-reference.jpg` contains actual prior V5 view. `REFERENCES.md` lists consulted historical/official Japan and technical references. Historical photos were not used as game textures. `SOURCE-CREDITS.json` and `SOURCE-LOCK.json` pin 23 downloaded official licensed files with exact direct links and SHA-256.

## Integration, strict source registration
Copy current R2 source to a new raw stage; do not modify the R2 or another frozen release.
```
python nature-v6/apply.py /path/to/new-raw-stage
```
Every existing old/new placement and exact old collider is checked before any replacements, source/cooked hashes checked, duplicate IDs forbidden. The installer preserves all unrelated model, world, route and interaction fields, merges credits and the existing local-visibility optical source lock instead of replacing them, updates model/placement counts. All changed files are first staged then atomically replaced (safe with hardlinks). Reapplication is a no-op. For reproducible future source builds:
```
python nature-v6/stage_source.py /path/to/new-source-tree
```
Then explicitly add `run(K/'nature-v6/apply.py',D)` within `prepare_v6.py` **after prior authored geometry/tree overlays, before native geometry and optical lock**. A root-authored optical native mirror must capture these same current raw GLBs. The source staging script doesn't automatically alter root's prepare wrapper.

## Repeat independent geometry check against later actual merged geometry
Always perform after nearby new architecture and static prop fixes, using a new **uninstalled** merged raw source staging copy. Do not run fit again or change placements silently; reproduce proof with accepted R2 rows, and if a new collision appears refit or reject specific rows in new pack.
```
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 YOMI_VERIFY_OUT=/tmp/nature-merged-proof.json python nature-v6/authoring/verify_final.py --raw /path/to/uninstalled-merged-raw --kit /path/to/source/authoring/kitahashi --out nature-v6/QA/fit-r2-exact.json
```
Exact R2 proof is not evidence for later new workshop shells; Kosen tree outside existing workplace can still require new post-merge triangle contact check.

## Regenerate from downloaded sources (optional but pinned)
Requires Python+numpy/scipy/Pillow, Blender 4.3.2, g++ with OpenMP, and official Khronos glTF Validator Node package. Files in `source/` are the exact validated authored metrics before local indirect visibility, `pack/nature/` exact final physical source used in the game. They are included with all source authoring and source locks; big upstream blobs themselves can be refetched byte-identically with `python authoring/acquire.py`, which rejects SHA mismatch. If source package is nested in another tree independent source geometry tools resolve `--kit` explicitly. The reusable historical glTF writer is vendored unmodified in `authoring/glbutil.py`.
```
python authoring/acquire.py
python authoring/adapt.py
blender -b -t 1 --python authoring/tangents_mikk.py
CANOPY_THREADS=1 python authoring/bake_local.py
python authoring/check_optics.py
# Use absolute node validator package path if necessary:
GLTF_VALIDATOR=/path/to/node_modules/gltf-validator node authoring/khronos.cjs source QA/khronos-raw.json
GLTF_VALIDATOR=/path/to/node_modules/gltf-validator node authoring/khronos.cjs pack/nature QA/khronos-final.json
```
Compare exact SHA locks, then run `authoring/delta_build.py` against fresh independent proof to regenerate `delta.json`. Blender version and source files matter to bit-exact reproducibility; don't silently change runtime/source hash when tool differs. Historic source inspection and rejected pot decimation QA are included for audit, but not part of shipping geometry.
