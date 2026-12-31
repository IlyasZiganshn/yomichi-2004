# V5 renderer and physical build (production SH-only)

V5 intentionally uses freshly integrated mixed-scene district spherical harmonics, prefiltered GGX/depth captures, legacy diffuse/glossy/rail fields and complete measured solar receiver layers. The experimental V4 vertex irradiance field is NOT shipped or claimed. Its original broad interpolation failed independent heldouts; the separate guarded subset is scientific research, not a shortcut for new geometry. `surface-mode.json` is an explicit positive physical-core receipt, and all production installers reject any stale per-vertex marker/data. The renderer's absent-marker fallback is the same actually tested SH path.

## Build from exact frozen authored scene

The high-level `build_kitahashi.py` prepares the authored stage, including `prepare_v5.py` and the mandatory source-exact measured real asphalt shader/maps/native contract. Or use independent recipes:

```
THREADS=4 bash engine-v5/bake-sh-recipe.sh AUTHORED NEW_NATIVE_ROOT
bash engine-v5/finalize-sh-recipe.sh AUTHORED NEW_NATIVE_ROOT SKY_DIR NEW_DIST CACHE BLOCK_CACHE keep-embedded
```

While the sequential native pipeline runs, after the main HDR capture receipt is complete, optional one-core exact texture pre-cook (`COOK_CPU` selects a permitted core, use a shared content hash block cache):

```
bash engine-v5/precook-sh-recipe.sh AUTHORED NEW_NATIVE_ROOT NEW_PARTIAL EXTERNAL_CACHE BLOCK_CACHE
V5_PARTIAL=NEW_PARTIAL bash engine-v5/finalize-sh-recipe.sh AUTHORED NEW_NATIVE_ROOT SKY_DIR NEW_DIST CACHE BLOCK_CACHE keep-embedded
```

If etcpak dependencies are installed in an explicit separate directory, set `YOMI_VENDOR_DIR`. No paths assumed for actual computers or browser installations. Native artifacts must match exact raw geometry, measured road shader and five source scan/field maps, sky, textures and transform lock. Full source/cooked verification happens before dynamic geometry partition. Final road contract and scan bytes checked again after runtime patching. Static visibility SHA built only after all shipped model bytes final.

## Physically correct room selection and road patch

`native/rough-ibl.mjs` uses `yRoughLightSide(P,N,G,V,...)`: `P+G*.012` only for axis-aligned room membership, where G is the actual original view-oriented geometric normal. Reflection direction still uses original shading normal N; angular coordinates, continuous probe blend, Fresnel, source captures and geometry remain unchanged. This removes roundoff switching from indoor/outdoor captures on the exactly 3.15m native ceiling plane. CPU two-sided jitter proof and actual previous-scene A/B receipt are included. `install-probe-side.py` supports older exact bases already containing the legacy GLSL hook; `check-probe-side.mjs` rejects stale source.

The utility cut uses actual independently translated source scan color, normals and roughness at exact 4m/3m metric UVs, same authored signed-distance mask, local age and 12% lower diffuse response. Narrow bitumen seam remains; no uniform replacement/tone filter. The same shader/maps are part of the native optical receipt. The offline ray footprint uses the same .012m physical seam floor, not a camera derivative; full source map and CPU/native numerical contract are recorded by transport.

## Optional packed fallback (not selected blindly)

`packed-fallback/pack.py` removes only exact already-cooked fallback image bytes from the original GLBs, groups the deduplicated byte strings into small content-addressed local data files and writes verified image ranges. This is internal game transport requiring the included verified range loader; original authored GLTF assets remain normal standalone source. Do not claim generic GLTF readers can decode the packed group URI directly. `audit.py` independently compares all restored JSON semantics, original nonimage view bytes, exact image ranges and group integrity. ETC2/EAC path downloads zero fallback groups. Terminal path must verify group digest/size/origin/range and each actual image digest before decoding. No external asset service or CDN.

Choose `packed-fallback` as the last finalize argument only for a new independent stage. It makes a separate `.embedded-proof` stage before rewriting model bytes and regenerates both exact visibility indexes. The default is `keep-embedded`, a complete independent usable branch. Optional packing must pass actual final V5 `packed-fallback/ab.py EMBEDDED_PROOF PACKED_DIST OUT --browser CHROMIUM_EXECUTABLE`: normal ETC + forced terminal fallback both directions, actual trusted W/P, corresponding fixed views RGB-identical, expected local-only group network behavior, no JS/GL/context errors. The prior V4 result is evidence for the mechanism, not acceptance of new geometry. After exact final A/B the chosen stage needs ordinary visual/gameplay and independent 600-second stability plus public HTTPS manifest validation. No browser/hardware FPS promise.

`visual-check.py DIST OUT --browser CHROMIUM_EXECUTABLE [--views names] [--reference DIST]` checks ordinary no-query Start/W/P and source-exact matched 672×378 views, including new north shop/repair/loom/veranda and Hoshino workroom/actor/gate/road/court/rail. It explicitly requires no active per-vertex field. `prior-engine-proof.json` is a sanitized prior-scene acceptance receipt (not V5 gameplay).
