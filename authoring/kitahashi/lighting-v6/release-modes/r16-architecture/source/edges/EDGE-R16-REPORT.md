# R16 outer district dwellings: production handoff

## Reference and licensed photo sources

The architecture was reauthored from a survey of actual pre-2004 Japanese construction, not imported as a photo billboard: Kyoto City's [京町家のいろは](https://kyomachiya.city.kyoto.lg.jp/wp-content/uploads/2022/01/iroha.pdf), [MLIT regional wood construction survey](https://www.mlit.go.jp/common/000029413.pdf), [Kyoto historic-house register](https://kyoto-irodoru.city.kyoto.lg.jp/higashiyama/niwake.html), and [Yanaka 2005 street photograph](https://commons.wikimedia.org/wiki/File:Yanaka_ginza_street.jpg) (reference only). Photo surfaces use eight existing R15 CC0 Poly Haven texture sets; adapted 512px base colour/normal/roughness variants have full source and output SHA-256 receipts in edge-materials/materials.json. No outside copyrighted photo is used as a game texture.

## Exact mesh and architecture contract

- Baseline exact public R15 8a9887e98a7cef9c9badb17d25dbf8846ff9232e.
- 23 original lot positions, original footprint and foundation base heights remain. No physics, route, collision, original baked optical evidence, interior assets or people changed.
- 19,564 old simplified house triangles replaced with 296,493 new opaque triangles and 1,120 single-sheet glass triangles. 30,038 old non-house triangles remain exactly bit-identical (prefix + suffix). Total 327,651 tris.
- All 23 individual model recipes have actual wall cutouts, cladded jambs, recessed reveals, full four-side opening plans, separate frames/sash/door/rails/shutters, physical eaves/fascia/soffits/rafter ends/gutters/downspouts, real pitched roofs including hip, gable, kawara, slate and standing-seam profiles, and fixture meshes (AC grille and fan, vents, meters, mailboxes, planter). Relevant balconies, covered entries and two small shopfronts have geometry/depth. Glazing is one optically transparent dielectric sheet over physical backing curtains/room details.
- Roof macro relief is explicit per tile, including curved butt and ridge shapes. Real surface maps serve microtexture, not macro fake roof seams. No blanket fog mask, distance LOD or NPC.
- Native YED2 unindexed vertex format: 16-byte little-endian header then count x 16 float32 attributes, opaqueCount split; all old non-house geometry remains exact. AABB clip planes cull each house independently. New glass drawn in depth-tested alpha pass sorted per house. Static 1024 depth shadow atlas with all opaque geometry, excludes original road/ground as before and excludes glass. Existing HDR sky used for glass Fresnel reflection. New arrays are sequentially loaded RGBA8 512x512x8, mipmaps. Approx 62.9MB GPU vertex + 22.4MB mipmapped textures; 5.8MB compressed geometry and 2.7MB packed images on disk. No measured hardware FPS.
- Refined mesh differs from initial browser-tested R16 only at thin horizontal timber trim end joins: 876 tris in 7 houses, max position displacement 4.005mm, adjusted UV, identical normals and all other attributes. Same counts/module exact. New binary SHA-256 a70e8079cf9ddf1adab0c1e7b5cc63fe8053dd85911e957f6c9dd519fe9307da.

## Reproduction

Place exact R15 gh-pages checkout at sibling ../r16-base; this directory is an isolated authoring directory. Python 3 with Pillow and NumPy. Run:
```
python build_edge_materials.py
python reconstruct_edge_homes.py
python build_edge_renderer.py
python audit_edge_facing.py
python install_edge_r16.py /path/to/integration-candidate
```
The installer writes only shared edge binary, module, JSON/texture receipts, material maps, entry imports in day/eve/night render.js, diagnostics. Root must rebuild release/version manifests and verify exact deployment. Never publish this source directory directly.

## Verification

The initial unrefined exact candidate ran through ordinary menu Start in headless Chromium software SwiftShader at 480x300. 69.97s startup during concurrent software pressure, W moved 3.465m from actual spawn, 12 matched actual game captures (4 on public walk street, 8 diagnostic camera poses outside route for model inspection), zero JS/GL/context-loss errors. Actual matched images and before/after reports in sibling r16-edge. Some diagnostic views are obstructed by legacy base buildings (H00); not evidence of full model inspection or whole-world photoreal parity. H18 front/side/rear visibly improves depth and roof profile, H05/H12 improve sash, material and façade. Legacy base dark wall masses visible beyond edge models are outside this isolated package. 
The same camera frustum math yielded 3,8,5,6 visible houses on four street views: 70,993 / 129,052 / 88,097 / 103,962 submitted edge triangles, old unchanged 30,038 included. Diagnostic H12 last actual state confirmed 19 houses / 272,607 submitted. No all-23 actual image run or physical Windows test by this worker. Daytime only, other lighting profiles require integrated testing.
New refined mesh offline checks: finite geometry, 0 exact duplicate triangles, 0 3D degenerates, 0 UV degenerates, min area 6.5963e-5m², min UV area 5.5738e-5, max normal norm error 5.96e-8. Separate near-coplanar projected triangle clipping audit at 0.5mm threshold, 0 same-facing positive-area overlaps >2mm² after trim fix. 4,826 opposite-facing concealed solid join/attachment contacts remain; audit reports all per lot. No guarantee of entire legacy world zero overlaps. All 23 new lot AABBs mutually disjoint; padded bounds within previous lot bounds to ~4cm (3cm cull padding). Actual refined variant requires integrated ordinary-run verification.

## Per-lot detail
| ID | Japanese type | Era | Roof | Siding | Front | Porch | Openings F/L/R/R | Opaque/glass tris | Same-facing overlap |
|---|---|---:|---|---|---|---|---|---:|---:|
| edge-H00 | 昭和後期・角住居 | 1978 | hip | fiber | sash | balcony | 3/3/4/3 | 17117/46 | 0 |
| edge-H01 | 木造平屋・雨戸 | 1963 | hip | wood | shutter | none | 2/2/2/2 | 20053/26 | 0 |
| edge-H02 | 昭和住宅・改修 | 1984 | gable | fiber | sash | balcony | 4/4/4/4 | 15807/58 | 0 |
| edge-H03 | 仕舞屋・格子 | 1928 | gable | traditional | lattice | canopy | 4/3/4/3 | 16945/70 | 0 |
| edge-H04 | 小規模住居・増改築 | 1992 | standing | fiber | sash | balcony | 4/4/4/4 | 7869/58 | 0 |
| edge-H05 | 平成和風住宅 | 1998 | hip | fiber | bay | balcony | 4/3/4/3 | 17491/50 | 0 |
| edge-H06 | 厨子二階・旧町家 | 1932 | gable | traditional | mushiko | canopy | 3/4/4/4 | 14817/68 | 0 |
| edge-H07 | 昭和モダン住宅 | 1972 | slate | fiber | shutter | balcony | 3/4/4/4 | 10735/54 | 0 |
| edge-H08 | 町家・小商い | 1917 | gable | traditional | shop | canopy | 4/3/4/3 | 13583/68 | 0 |
| edge-H09 | 昭和金属屋根住宅 | 1988 | standing | metal | sash | balcony | 4/3/4/3 | 6097/50 | 0 |
| edge-H10 | 旧街道・木格子 | 1935 | gable | traditional | mushiko | canopy | 3/3/4/3 | 13927/60 | 0 |
| edge-H11 | 板張り改修住宅 | 1969 | hip | wood | shutter | canopy | 4/3/4/3 | 18619/50 | 0 |
| edge-H12 | 旧織屋住居 | 1938 | gable | traditional | lattice | canopy | 4/4/4/4 | 16585/78 | 0 |
| edge-H13 | 平屋・引違い戸 | 1978 | hip | fiber | shutter | none | 2/2/2/2 | 16109/26 | 0 |
| edge-H14 | 表屋・町家 | 1908 | gable | traditional | mushiko | canopy | 3/4/4/4 | 17813/68 | 0 |
| edge-H15 | 昭和平屋小住宅 | 1962 | standing | wood | sash | none | 2/2/2/2 | 4481/26 | 0 |
| edge-H16 | 平成近郊住宅 | 1996 | hip | fiber | bay | balcony | 4/4/4/4 | 22003/58 | 0 |
| edge-H17 | 昭和末期二階住居 | 1989 | slate | fiber | sash | balcony | 4/3/4/3 | 9899/50 | 0 |
| edge-H18 | 昭和路地・小店 | 1956 | gable | traditional | shop | canopy | 2/2/2/2 | 7171/28 | 0 |
| edge-H19 | 路地平屋・木製建具 | 1960 | gable | wood | shutter | none | 2/1/2/1 | 6945/18 | 0 |
| edge-H20 | 細間口・平成改築 | 1992 | slate | fiber | sash | balcony | 3/2/4/2 | 6765/38 | 0 |
| edge-H21 | 東端小住宅 | 1998 | slate | fiber | bay | none | 2/2/2/2 | 5347/26 | 0 |
| edge-H22 | 昭和二階建て | 1970 | gable | metal | shutter | balcony | 3/3/4/3 | 10315/46 | 0 |
