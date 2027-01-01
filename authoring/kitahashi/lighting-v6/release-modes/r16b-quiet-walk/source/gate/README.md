# Follow-up reconstruction: Timber arcade residence, right-hand Kitahashi entrance

## Exact actual visual diagnosis

The target is not the kiosk, arch-timber, or an unrelated distant house. Ordinary R16 day and evening screenshots (r16-root/ordinary-final/day.png and evening.png) show the right-hand charcoal facade at the approach. The default camera is x10.60,z23.95, yaw1.5685, fov66 vertical. Day test walked 4.251639 m. Approximate screenshot ray projection with source camera coordinates and current actual scene geometry reproduced hits of arch-kyoto-gate (world placement 17.395,0,23.74), local z~3.73–4.85, x~1.2–2.7, on primitives 2 Measured boards, 5 Measured aged, 6 Measured cedar, 17 Measured plaster-s, 7 Recess glass. See ordinary-right-ray.json and ray_ordinary.py. In game the house looked like a rudimentary dark box, despite a broad multi-building group and genuinely detailed interior genkan.

The actual collision parcel labeled “Kyoto adapted parcel: Timber arcade residence” occupies center x18.14,z31.83, x width5.315, z depth7.777. It is a residential/timber street building, not reclassified as a commercial chain; no invented branded signage or people.

## Online reference review before changes

- Kyoto City, 1913 Nakamura residence, broad hon-nikai shop-house and actual mixed materials, lattice, plaster: https://kyoto-irodoru.city.kyoto.lg.jp/shimogyo/nakamurake.html
- Kyoto City, 1933 actual machiya with ground sliding door and timber-framed upper glazing: https://kyoto-irodoru.city.kyoto.lg.jp/closeup/closeup201408.html
- Kyoto City's early Showa Ishikawa two-story wide facade, actual pipe grilles, window openings and reed blinds: https://kyoto-irodoru.city.kyoto.lg.jp/nakagyo/kyuisikawake.html
- Kyoto's official preservation/repair examples: actual skirt boards, exposed rafters, rake-beam joinery, maintenance of historic plaster/timber: https://kyomachiya.city.kyoto.lg.jp/repair/%E8%A3%9C%E5%8A%A9%E9%87%91%E3%82%92%E6%B4%BB%E7%94%A8%E3%81%97%E3%81%9F%E6%94%B9%E4%BF%AE%E4%BA%8B%E4%BE%8B/
- Official architecture handbook example shows deep useful eaves, glass/wood frames, uchikomi mud-plaster wall and real gutters: https://kyomachiya.city.kyoto.lg.jp/wp-content/uploads/2021/11/shinmachiya05.pdf
- Kyoto City construction guidance on wooden rain shutters and rails (modern regulation not historical, used only for underlying physical door/rail layout): https://www.city.kyoto.lg.jp/tokei/page/0000291405.html

No reference images copied. New materials reuse existing R15/R16 CC0 Poly Haven scans (old_planks_02, japanese_cedar_planks, painted_plaster_wall, white_plaster_02, grey_roof_tiles, metal_plate_02, rough_linen) verified by external image content address and license https://polyhaven.com/license. New geometry created specifically for this project.

## Structural change
The entire south/right building shell is reconstructed inside the original parcel and source envelope, not overlay painted onto broad planes. Measured northern block, exact existing 48 thin clear-glass sheets including 28 south/right sheets, actual ground genkan and source foundation remain. New 4-sided structural wall cells cut real apertures via exact pane rectangle segmentation. Actual reveal depth, window casings, individual timber rails/stiles, projected de-goshi lattice, pleated cloth, genuine sliding wooden genkan door with shoji/lattice, distinctive timber skirting made from individual boards, period lime plaster and exposed posts/girts. Gable contains a physically cut vent and louver. Curved and physically distinct tile courses, ridge caps, fascia, lower ceramic canopy, actual rafter tails, gutter shell/drainpipe; upper floor, ceiling, partition and low residential furnishings give genuine depth.

Strict coplanar audit initially caught internal repeated wall-cell cap/reveal surfaces and small adjacent sash-stile overlaps. Source cleanup subtracts redundant coplanar positive area geometrically using a priority-preserving triangle union and interpolates original positions/normals/UV/tangents on all residual strips. No epsilon displacement concealment or broad deletion. Final zero new overlap within recorded gate.

## Reproduction workflow
All commands run from gate-r17 with neighboring R16 exact source and commerce-r16 folder. Source files rebuild_gate.py (geometry generation, uses prior Model tools), ray_ordinary.py (actual ordinary source raycast), elevation.py/elevation_new.py (CPU mesh elevations in material-ID debug colors, not game screenshots), audit_gate.py (exact geometric batch audit), remove_coplanars.py (geometry cleanup), legalize_tints.py (valid glTF factor bounds), validate_gate.js (Khronos validator with hash-resolved external fallback data), exact_acceptance.py.

Run rebuild_gate.py, map receipt.json into receipts.json as {"gate": receipt}, audit_gate.py, remove_coplanars.py, audit_gate.py; legalize_tints.py, then validate_gate.js and exact_acceptance.py. Source R16 mesh hash should match the preserved input. No public release changed locally.

## Final acceptance receipts
- out/kyoto-gate.glb.gz exact cooked raw hash 774905bf8a344d91a4276bb99692b83ebed8a77e73d89f488ad025a2cc9e33e2; compressed hash/bytes in out/receipt.json.
- 85,026 final model triangles; 21,704 actual newly emitted triangles checked for topology/UV errors; 0 new geometric/UV degenerates; 0 positive-area coplanar same-facing overlap >1mm² in 0.15mm plane tolerance (new vs retained+new inside this model). Not a proof of cross-world/other owner geometry.
- Exactly preserved 48 original thin sheet descriptors, original material metadata and full original arrays/indices. 41,770 northern triangles + attributes byte-exact. 700 ray samples 25 per each of 28 right/south panes crossed no new opaque plaster shell. Source bounds fully contained, original collision unchanged.
- Khronos Validator: zero errors, 7 inherited legacy warnings (generated tangent space). Old packed image fallback groups and actual individual image SHA matched for validation.
- Actual gameplay ordinary screenshot used for baseline diagnosis; final changed model not yet rendered in the exact combined latest game. Runtime direct-light/contact map must be regenerated/verified for this new source SHA where previous maps depended on old geometry. Root performs combined cross-owner seam, full actual Start and D3D11 checks. No full Afterlight parity claim.

