# Aki northern neighborhood: four source-fitted occupied buildings

Isolated, reproducible geometry/appearance revision. Does not edit or publish a frozen game or private version. Source-oriented orthographic evidence is not an engine screenshot, physical-device test, or claim of Afterlight visual parity.

| Property | What changed | Protected |
|---|---|---|
| Komatsu greengrocer | Actual Japanese greengrocer interior, open shutter and canvas mechanism, four genuine daylight clerestories, stockroom/sink, refrigerator, mechanical produce scale, wrapping-paper counter. Original metal sign housing with five newly typeset 4-mm relief glyphs: 小松青果店. | Existing stock platform, shelf, imported peaches/pears/goya, reclaimed crates, price cards, trader and interaction. No digital POS or duplicate produce. |
| Weaver household | Distinct measured 1907 Kyoto compound, irregular gables, clipped kawara, weathered engawa, genuine open summer screens and pierced ranma. Two interior regions from the actual Ichinoe Nanushi Yashiki scan, with its 2006 replacement roof excluded. A real, externally modelled traditional wooden loom and cloth replace four primitives; original museum display removed. | Private entry recess, threshold, room and covered gallery. Loom is an adapted reconstruction, not a claim about a specific Japanese museum artifact. |
| Tada household | Separate verified 1979 Kyoto roof, complete punched Japanese domestic returns and real kitchen sash, 843 mm steel guard, actual 2.10 m shikibuton hanging on the balcony rail by its developed length. A bowl set, tambour clock and kettle sit on existing shelves and counter. | Lower and upper rooms remain separate; open porch before a closed family door. |
| Moriyama cycle works | Industrial envelope of folded corrugated sheets, real raised-shutter drum/guides/bolts, steel jambs, window sash, wrench board and original roof parts physically cut around live daylight lantern. | Real pump and action, folding entrance, workbench/vise, trueing jig, bicycle, family sign, floor and all existing wired skylight panes/upstands. |

Pack: four GLBs, 220,270 triangles, 28,393,364 bytes. The two aki-north placement/removal manifests name four metre-scale placements and exactly 110 replaced rendered objects. No changes to any collider, actor, walkable region, story action or pre-existing instance. Provenance maps individual ranges of triangles to third-party source components or declared local graphic adaptation.

## Integration

    python stage_source.py --input /current/authoring/kitahashi --out /new/north-overlay

Input is never written. Merge only over an isolated candidate. Repeat native rebake and ordinary navigation/visual/HTTP checks before publication. Do not merge stale optical/visibility fields with new topology.

## Clean rebuild, locks and licenses

Requires Python 3 (NumPy, SciPy, Pillow), GEOS 3.10+ C library with constrained Delaunay triangulation, Node and previously recreated arch-work's modelio, openhouse, PLATEAU reader and matching Draco decoder. The five derived licensed sign outlines are included; no font or fontTools dependency for regular build. Optionally rederive using authoring/sign/lettering.py and its exact parent Noto font hash.

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python rebuild.py --baseline-work /rebuilt/arch-work --work /new/proof --cache /optional/upstream-cache --tile-cache /optional/untouched-b3dm-cache --base /native/expanded-game --semantic /native/semantic-maps --mounted /current/authoring/kitahashi

Without optional caches, fetches from each recorded public author or authorized distribution URL. Checks original size/SHA, subject GML and construction year from source B3DMs, normalized meshes, then final hashes. Game inputs additionally enable original native + already mounted fruit and crates in first-hit tests. The contemporary survey is not evidence of exactly how an actual property looked or who occupied it in 2004.

- metadata: author/source/licenses and original opening measurements. survey-meshes: only historical isolated buildings without neighbors or survey images. pack/AKI-NORTH-CREDITS.txt credits Kyoto City/MLIT, seirogan, eeelabvisual, licensed Japanese CC0 model kits, separately scanned surfaces and the modified OFL lettering. pack/NORTH-SIGN-OFL.txt stores its complete license.
- verification/final-geometry.json: 296/296 door, approach and open roof/side-light probes. First-hit spot checks additionally cover produce/scale, old timber room and newly fitted loom, kitchen/clock/bedding, pump and workbench. Visibility sample counts are not visual acceptance grades.
- verification/orthographic: matched geometry-only before/after inspection with V4 fruit mounted on both sides, omitting clear glass equally. Not native HDR or whole-district in-game evidence.
- reference-hashes.json locks 11 files including four GLBs, both bindings and component provenance. verification/independent.log: clean reassembly evidence.
