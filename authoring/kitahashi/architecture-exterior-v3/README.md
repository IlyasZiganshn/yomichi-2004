# Historic gate frontage and urban fringe

Isolated additive/remaster package. This package does not modify the frozen v2 build, the August map of the existing street, or its walkable/nav bounds.

### Integration
* Before the native mixed lighting bake, replace only the original imported `architecture/kyoto-gate.glb` by the file in `pack/architecture/`. Keep the original model ID `arch-kyoto-gate`, instance origin (17.395, 0, 23.74), both colliders and navigation untouched. Bake again against the new opaque/glass/open geometry and recook compressed textures. Do not blindly reuse v2 lighting.
* Copy the four `higashi-*.glb` files to imports/architecture. Append `pack/horizon-placements.json` models and instances, not entire placements metadata. No new collisions, player spawns, props, actions, camera settings, exposure controls or walker routes.
* Append the asset and licensing records (GATE/HORIZON and materials) and `pack/EXTERIOR-CREDITS.txt` to the release/source attribution. These records refer to original/adapted geometry, not the byte-different GPU-cooked web files.
* Post-merge checks: ordinary Start/W, orientation at the Kitahashi entrance/return, lower + upstairs glazing, near-side windows and both court approaches, horizon from the west and behind the market, and current room/interaction regression. This pack does not repair the separate merchant tatami interior.

### Source and verification
`authoring/gate.py` first fits actual surveyed shells to precisely the previous parcels, cuts measured-size bays, and installs true CC BY door/window/hardware meshes and two different scanned small interiors (OpenGL PBR material textures where appropriate). The northern glazing retracts in front of a period Showa stall; the southern window looks into an old Japanese entrance/genkan. No photograph is pasted outside a wall as a fake window. Glass and backing are distinct; the old flat wood material behind the source's windows is explicitly removed. True metric UVs on original exterior masonry, timber, framing, roof and plinth receive albedo/normal/roughness maps. There is no global orange tint. Construction dates and historical interior exhibits do not certify the exact appearance of a real building in 2004.

61 additional unique nonwalkable homes remain at their relative surveyed street positions, transformed as four original urban sections. All were built by 2004 according to their PLATEAU GML attributes. Roads use original MLIT city road polygons, not an arbitrary grid. Geometry and sampled road heights are fitted to the accepted existing native relief. They are not an expansion of the playable map; distant lower-detail LOD has limitations when inspected up close.

Build the baseline first using its authoring/arch-work README; its working directory must contain source meshes and selected survey geometry. The new build needs Python 3, the same pinned baseline numpy/scipy/Pillow/gltfpack/draco3d versions, and the Yomichi project source scans. Existing validated raw model/tile cache may be provided for offline work:
```
python rebuild.py --project /path/to/yomichi-main --baseline-work /tmp/architectural-baseline --work /tmp/architectural-exterior [--cache /path/to/checked-raw]
```
Downloads are limited to the known CC BY/CC0 geometry identified in `data/source.lock.json` and `data/road-lock.json`; hashes and record construction year/ID are verified before use. Default road polygons are a compact, attributed derivation of the locked MVT files. `--redownload-roads` re-derives them with GDAL and checks against the shipped bytes. The shipping pipeline never writes to the baseline/accepted game directories and never fetches assets at runtime. The five original adapted GLB hashes are in `reference-hashes.json`.
