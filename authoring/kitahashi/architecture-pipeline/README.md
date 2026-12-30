# Yomichi — Kitahashi architectural source cook

The complete offline model pack adapts 17 separately licensed upstream models and 22 surveyed pre-2004 Kyoto buildings. Nine small neighbourhood groups share their facade atlases. The resulting 25 distinct GLBs use 537,107 triangles and 45,114,080 bytes **before** the runtime's optional GPU texture compression. Source licenses, direct model/tile URLs, authors and exact content checksums are in `upstream.lock.json`. Original licenses remain attached; `CREDITS.txt` and the generated `ARCHITECTURE-provenance.json` are attribution, not endorsements. Poly Haven material URLs and rights are in `ARCHITECTURE-materials.json`. No images or geometry from Afterlight are included.

The surveyed Kyoto houses date to 1870–2001 according to MLIT metadata. Their source surfaces were measured in 2025. This is a fictional 2004 district, not an assertion that a measured building looked exactly the same in 2004.

## Rebuild

Requires Node ≥18 and Python 3.12. Dependency and model locks are provided here. The original production assets (uncompressed, before the deployment cook) have been independently rebuilt in a clean directory: **25/25 GLB SHA-256 match** (`verification/rebuild-verify.json`). A compatible original source checkout provides the CC0 PBR scans under `sources/scans` and the original semantic street under `sources/r21-scene.json.gz`. No live GitHub credentials or website access are required for cached builds.

    python -m pip install -r requirements.txt
    python rebuild.py --project <yomichi-source-repository> --work <empty-local-directory>

For offline input reuse add `--cache <raw-source-directory>` (raw GLBs at its root, original B3DM tiles in `plateau/`); `--dependencies <preinstalled-node_modules>` also avoids npm. Fetches are limited to the locked assets, with SHA-256 checks. The raw source cache and node_modules are never part of the shipped game. Results under `uncompressed-release/` include models, placement, removed legacy objects and colliders, room interaction, attribution and model validation. Do not overwrite public runtime data directly; feed these files through the main district assembly/bake/deployment pipeline.

## What is real

The merchant doorway is actually clipped through the shell. The independent LiDAR tatami room and its beams are fitted inside it. The occupied room uses front halves, real side/back wall colliders, two extra traversal circles and a reachable alcove action. The oblique cafe uses a stepped collision footprint rather than sealing the diagonal walk-up with its axis-aligned bounding box. Surveyed facades and their model IDs are retained; reconstructed roofs and party walls use metrically tiled, measured material maps. No screenshot billboards are used.

The seven diagnostic camera poses in `verification/` are from an isolated assembled district at 480×270 in software Chromium. They are **not** proof of performance on real hardware. The 12-cm static flood fill found all 14 actions reachable in candidate-v2, with an unobstructed merchant doorway; it models the train crossing while open, not live moving traffic. Ordinary browser entry, interaction and longer-route tests remain independent checks.
