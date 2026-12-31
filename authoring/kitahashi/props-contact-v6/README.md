# V6 R3 – independent exact non-architecture contact repair

Scope: exact R2 static exposed/non-continuously-proven contact groups assigned by the release owner. No renderer, shader, depth bias, source color change, camera or interaction hacks.

## Source methodology
Read the official [Khronos glTF 2.0 specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html) for primitive topology, position/normal/UV attributes, index accessors, buffer alignment and material binding. Read the official [Blender Boolean intersection/difference guide](https://docs.blender.org/manual/en/latest/modeling/meshes/editing/face/intersect_boolean.html) for removal of interior faces / exact surface ownership. This pack implements an equivalent exact planar geometric operation directly in the original licensed-source GLB; not a Blender renderer approximation, polygon offset, or hiding a duplicate via depth bias.

Exact sources are the raw R2 assets and placements, as measured by QA. Original model credit/license remains applicable; textures/materials/images/samplers unchanged. Original binary bytes retained as prefix and source identities verified. Edited primitives retain their original number/material assignment. Newly clipped triangle fragments use barycentric interpolation of the actual original position/normal/UV attributes (normal unit normalization, no external images or synthetic material). The source originals remain for rollback.

## Geometry decisions
- Municipal pole: real below-ground concrete foundation footprint is a 0.43m radius 16-gon, area 0.566065m². Shaft lower cap exactly shares ground plane. Physically remove internal shaft bottom and clip foundation's top to annulus by the actual shaft footprint area 0.128658m². The visible concrete collar material and original pole placement are preserved. Cut duplicate footway support polygons under three actual collars by 0.423674, 0.315027 and 0.289371m². The other pole has different ground elevation and no exact contact cut. Retained road outside actual cut and UV mapping exactly preserved.
- Green phone booth: retain real original floor/door/marker; floor exactly flush with footway y0.085. Clip 0.142366m² of redundant footway underneath the booth floor. Trim only gully-covered lower flange fragments (0.007200016m², y0.084). No booth translation, rescale or interaction edits.
- Actual planter formerly intersected the pole (including shaft/collar). Move only the existing low trough by 0.602536m to [37.725,0.085,26.555] with same yaw/scale and model geometry. The 5mm grid minimum feasible move has physical entire visual footprint at least 25.0276mm away from the foundation; actual supporting base samples are inside retained concrete footway. New conservative actual pot collider is included. An ordinary street-side longitudinal capsule route x36.5–40.2,z25.3 has measured minimum free clearance 0.3805m, greater than player radius 0.21m; existing capsule machine interaction and every action unchanged. Original model is reused unchanged at other placements; a distinct supported-contact variant removes only the underside.
- Trading alley hosta pot: only that instance uses separate contact variant, removing 30 downward internal bottom cap faces; other source placements unaffected.
- Hoshino CRT and film cameras: exactly hidden underside contact triangles removed, without moving the original support, camera source, original materials, props or interaction. CRT 26, Asahi 27, Olympus 21 source triangles. All ten archive cartons: 42 near-planar downward contact triangles removed in source model, shelf surfaces/placement intact.
- Showa shop: 5 redundant ground scan triangles at exact measured footway overlap removed, 0.00121413m². Merchant shell/interior and actual footway otherwise untouched.
- Bamboo screen: physically extend true posts down 85mm and lower bamboo slat ends 20mm in local Y to embed against the measured terrain, not move screens/colliders. Exact original XZ, material and topology. Actual R2 terrain under all 2880 lower-end samples confirms minimum 3.26849mm embed, no floating/end contact. This final extension supersedes the earlier 14mm provisional slat draft.

## Proof
- R2 target groups: 16 previously exposed + 11 previously finite-sampled unresolved = 27. The actual independent QA C++ overlap gate used identical categories/thresholds and exact original baseline pair counts for every group. Target subset 168447→168010 triangles, 37 owners, all 30 altered placed owners and 4 near-planter neighbours. All 27 resolved to 0 exact pairs, no new exact group involving altered owners in the subset. The original R2 geometry SHA and placement SHA matched QA report.
- 11/11 Khronos GLB validator zero errors, no warning-count regression vs actual source; runtime-generated tangent-space warnings pre-existed in source. Existing unrelated source UV/quantized-normal warning counts are not misrepresented as newly repaired. No new degenerate geometry, zero UV or non-unit normal count; original material/image/texture references and primitive count retained.
- Installer rehearsal: 11 exact source/output files, 2 precisely matched placement records, +2 model variants, +1 physical collider only, unchanged original actions and source. Full merged whole-world audit and real browser still release-owner responsibility.
- See contact-proof.json, verification/result.json, verification/bamboo-support.json, verification/khronos.json, verification/asset-integrity.json and verification/install-result.json. These are actual geometry proofs, no claimed browser visual acceptance.

## Install after R2/R3 source assembly, before native bake and cook

    python props-contact-v6/install_contacts.py <fresh-authored-runtime> --check
    python props-contact-v6/install_contacts.py <fresh-authored-runtime>

All target source SHA256 values and exact target placement records must match; unrelated architecture/nature edits are retained. The installer refuses frozen original directories. For source publication include this README, mesh_doc.py, build_contacts.py, placement_probe.py, verify_contacts.py, verify_support.py, asset_integrity.py, install_contacts.py, contact-proof.json, export/ and JSON proofs only. Do NOT publish verification bin/tsv/log or rehearsal clones. Production artifacts need regenerated native optical fields, cook, final manifest/full-world audit.

Recreate from exact raw R2 as needed:

    cd props-contact-v6
    OPENBLAS_NUM_THREADS=1 python build_contacts.py ../v6-r2-geometry export
    OPENBLAS_NUM_THREADS=1 python verify_contacts.py
    OPENBLAS_NUM_THREADS=1 python verify_support.py
    OPENBLAS_NUM_THREADS=1 python asset_integrity.py

The proof uses repository QA's actual world-triangle dump and overlap executable; they are not runtime dependencies.
