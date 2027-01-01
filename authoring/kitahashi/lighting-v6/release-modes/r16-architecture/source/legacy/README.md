# R16 Kosen railway-court retained native construction

## Scope and guidance
User rejected block-like buildings. This subset concerns **three genuinely retained baked buildings**:
- Morita timber-family house and joinery annex (south of tracks, west)
- Kosen stepped sheet-metal repair workshop (east)
- Kosen rear two-storey veranda apartments

Existing R15 front window framing, stairs, interiors and passages already had physical geometry. The actual baseline Morita front revealed overly mustard-saturated joinery and its side was a blank wall. The R16 edit retains those working, detailed constructions but builds actual depth elsewhere. The distant-loop building at z -73..-80 no longer exists in the retained native scene; the replacement is the other team's imported Kyoto north parcel. No duplicate building added there.

Research before construction:
- Kyoto City, [Kyomachiya repair guidance](https://kyomachiya.city.kyoto.lg.jp/repair/) and [historical architectural heritage](https://kyoto-bunkaisan.city.kyoto.lg.jp/kyotoisan/nintei-theme/kyoumachiya.html): preserve deep traditional eaves and wooden joinery while accommodating later repairs.
- MLIT, [wood-house details](https://www.mlit.go.jp/common/000029413.pdf#page=42) and [regional wood construction](https://www.mlit.go.jp/common/000029413.pdf#page=46): historic cedar planks, mortar/stucco, fired clay roofs and period-appropriate sheet cladding.
- Existing historical railway-court architectural source (2006 Koshigoe rail environment and 2006/07 Yanaka context as reference only); see the author's exact provenance section in `sources/rail-court.json.gz`.

No reference photos embedded. Uses already bundled CC0 Poly Haven photo maps in R15 `imports/facade-model-maps/` (base, roughness/ORM, normal): exact SHA verified; no new licensing terms. 2004-era wall service meter / analogue fan compressor, no people.

## Actual geometry
15 selected wall boxes: both broad faces are precisely replaced, exact existing wall edge interfaces retained. 19 true window apertures, revealed jambs in measured wall depth, sash channels, separate panes, folded interior screens. Rebuild preserves the real wall envelope and existing physics. 1206 individually contoured fired-clay tiles across six existing measured pitched panels; old roof deck is deliberately the substrate. Distinct gutters and bent downpipes with brackets, rear barge/rafter elements, repair workshop folded seam ribs/louvres and apartment heat-pump compressor assemblies.

964 existing visible frontal triangles (joinery, facade panels, balcony, repair house details) switched to physically sourced textured PBR on exact geometry; 144 authored triangle candidates were not exactly present/unique in the release and intentionally skipped. Do not remove the unmatched geometry. The native bake array indices and bytes are never changed. A separate integrity-pinned ID set excludes 1024 old triangles (60 broad wall face triangles + 964 material replacement triangles) from draw packets. 28 obsolete covered-wall occluder rectangles excluded; replacement face geometry enters normal imported shadow/occlusion. Native original baked indirect maps remain valid for unchanged receivers. Altered faces use imported probe diffuse/specular and actual runtime geometry shadows. No full physical re-trace claimed.

## Reproduce and apply
Inputs: R15 exact playable commit 8a9887e98a7cef9c9badb17d25dbf8846ff9232e in `r16-base`; `rail-court.json.gz` retrieved byte-for-byte from main `sources/rail-court.json.gz`. Place/symlink `r16-base` beside script and rail-court source alongside script. Install Python dependencies numpy, Shapely 2.1.2 (in `deps/`, or environment); run `python rebuild.py`; `python audit.py`. Official validator uses relative PBR files from release `imports/architecture/`.

`python integrate.py <candidate_copy>`: verifies native scene and occluder bytes in all three modes, appends one model + one instance to each placements table (keeps all previous indices), copies the shared model under root, adds integrity-pinned mask helper, modifies chunks/render across all modes. Do not apply to original R15. Parent rebuilds manifest and loader cache keys and tests complete integrated candidate.

Final GZIP SHA256 df878bf1d11711e6c1b7c62499ef72cffa86e0cb65ca189579c21ef47e975d14. 40,523 triangles. 0 degenerate geometry/UV; independently tested 20,079 coplanar candidates versus 9,118 retained native triangles and new faces, 0 remaining positive-area overlaps. Official Khronos validator 0 errors / 0 warnings. Baseline actual Start/W and two captures obtained; concurrent software-browser target crashed before baseline full coverage, so candidate visual and gameplay verification delegated to sequential parent test.
