# Kitahashi V5 — continuous Aki and northern quarter source

This file separates actual optical input/geometry evidence from browser and
public release evidence. A passing source check is not an Afterlight visual
parity or physical-device certification.

## Frozen geometry and materials

Raw canonical optical lock:
`d6790c7c93ab813eab35fd451609b7d9fd41ad26e5eb58d8bc46903d1a5c9b4f`.
128 independently source-adapted static model types, 633 placements, 292,285
removed original native triangles. 2,461,694 mixed input faces, including
2,347,000 expanded imported faces and 114,694 retained native faces. 871
surface materials and 976 sampled maps. All 16 contextual action regions
statically reachable; 46 actual ordinary route-planner legs independently
checked, with a conservative expanded player capsule. No claim of actual
movement from this static flood fill.

The new Hoshino donor uses one physical glazed layer in the storefront with its
real entrance open: 368 single-pane + 48 structure rays across the windows,
zero holes/double panes; 28/28 real doorway rays open. Five period cameras,
seven photographed or separately modelled workroom assets (42 placements),
a rigged photographer, genuine CRT and correctly oriented NEC keyboard.
Four new Northern buildings fit the existing walkable route and interactions,
with 296/296 architectural source checks; all 238 northern entrance rays
remain open after the seven individual tree fits. In two northern instances
the original source tree geometry is unchanged, not re-sculpted. In two
Aki instances the adaptation removes actual selected connected boughs and
associated source leaf cards, then freshly computes local visibility.
The five-trunk clearance and north tree audits are exact geometric checks.
New copper pier materials are derived from the actual donor material and
physical relief; macro plates and window/door geometry remain.

## Current measured optical input

Input digest
`9bd6f9a6779d82fd70e8db4cbe8633662688674b7b884a0a0c4021f3b86c9dd8`.
160 actual angular HDR sites, 64×32×64 paths per site, **20,971,520** total
primary paths and four bounces. Native trace 159.64s, SH vs exact integrated
radiance P95 absolute 0.01898 (median 0.00597), all values finite in FP16.
19 explicit probes were checked by actual triangle BVH and retained at exact
positions; 12 new north interiors (Moriyama, Komatsu, Weaver, Tada), one for
the physically fitted Hoshino, four courtyard, one phone and one merchant.
Eleven ordinary street sites were relocated by physical BVH. No arbitrary
light fill is used: measured inner Komatsu up-irradiance RGB is
0.0779/0.0735/0.0685 versus open outer stall 1.1048/1.1426/1.4008;
Moriyama workroom under lantern 0.7416/0.7268/0.7990; Weaver loom
0.0129/0.0114/0.0109; Tada kitchen 0.0444/0.0349/0.0265 versus veranda
0.5839/0.5806/0.6787. These are physical irradiance values, not apparent
screenshot brightness or an adjustment to make interiors pretty.
The exact source measured asphalt/utility patch shader and five 1024px texture
maps enter both native and runtime optical lock; independent cross-language
contract tested 240 positions, max RGB error 0.00040835, normal error
0.00026238, roughness error 0.00037201. No previously failed surface-vertex
field is installed; fresh physical SH/GGX, legacy and direct solar are
verified separately. See [native captures](kitahashi-v5/capture-report.json).

The retained original native surface field now uses 177,251 exact receivers,
8,508,048 actual mixed-scene primary paths at 48 spp. 67,141 front, 3,010 back
and 1,020 atlas triangle groups. Four-bounce trace finished in 70.14s. For
2,472 measured shared-edge pairs, relative discontinuities above 25% fell
from 54 to zero, including street 26→0 and repair shop 1→0. Source triangle
addressing is unchanged. See [receiver-seam audit](kitahashi-v5/receiver-seam-audit.json).
All legacy sharp/rough/moving-train captures preserve their original coordinate and chainage ABI: 91×128×64×24, 17,891,328 fresh mixed primary paths, 32 sharp, 255 rough, 240 train layers. 100,243 actual train-space solar samples ×16 finite disk rays. Native capture 98.35s, convolution 13.23s. Output SHA verified for all five files. See [compatibility report](kitahashi-v5/compat-report.json).

## Runtime model and texture cooking

Exact pre-cooked V5 validation: 128 GLBs/633 placements, 2,460 unchanged non-image buffer views, 975 source image SHA digests, 1,094 GPU texture references, 105 referenced texture pages. Original GLTF geometry, indices, skin and UVs are not replaced by mip maps. Measured road contract SHA is byte-identical from raw authoring to cooked stage. PBR ETC2/EAC compressed textures retain a separate real fallback. The software tier, constrained hardware tier and full tier use distinct measured upload/transfer accounting; these are storage/transfer figures, not asserted device frame rates.
Legacy direct solar receiver restoration: 3,711,163 invalidated physical pavement receivers restored with 20 finite solar disk rays each; 220,993 previously valid RG receiver bytes remain exactly unchanged. Four cells had no actual remaining pavement. No invalid paved receiver remains. Native wall 41.42s. This is distinct from the final all-mixed geometry solar atlas.
The final two-region mixed static-geometry solar atlas is RG8, 640×1536×2:
1,952,025 real ground receivers ×32 finite solar disk rays = 62,464,800
rays; 115,103 samples had physically partial transmission. Dynamic train
and moving props are excluded exactly and handled separately at runtime.
Atlas SHA-256 `eeea1ea08936cc7b5e2f9fe243c5dd1ef8d12150753f15671964c73ed13beb49`,
87.25s. All raw/legacy/compat installers' check-only gates passed the exact
same optical lock. [Solar report](kitahashi-v5/mixed-ground-report.json),
[SH-only receipt](kitahashi-v5/surface-mode.json).

## Exact V5 packed fallback and actual visual gates

The packed candidate contains 621 distinct previously cooked fallback bitmaps,
975 image references, 2,520 identical non-image buffer views: six verified local
groups total 23,998,842 B, no overlaps or gaps, every extracted pixel byte and
GLTF semantic JSON identical to embedded proof. Normal compressed model
transfer 67,883,900→36,017,030 B (−31,866,870 B); the actual four-browser
A/B (ordinary trusted Start/W/P in each, ETC and forced terminal non-ETC) observed
68,432,168→36,565,298 B model HTTP response bytes, with zero fallback requests
on either ordinary ETC route and exactly six verified data groups on packed
terminal non-ETC. 12/12 corresponding fixed 416×234 images were pixel-identical
(max channel delta 0). 1,240 HTTP responses, no JS/WebGL/context/HTTP/nonlocal
failures. Local software single-run ready time 5.99→3.51s; not a hardware
certification. [Packed A/B receipt](kitahashi-v5/packed-ab-report.json).

Exact source-matched V5 high-res diagnostic: actual no-query ordinary
Start/held-W/P moved 0.366m, saved 672×378 PNG; 19 fixed diagnostic views,
632 HTTP responses, zero JS/WebGL/context/network failures. An initial test
held W for a fixed 2s and released before the movement threshold was observed
under software frame pacing; this timed out without errors. Retest held the
actual trusted key until observed movement threshold (bounded), passed, same
runtime bytes. This does not imply any owner hardware FPS.

[Actual normal game start](kitahashi-v5/ordinary-start.png);
[19 fixed-camera views](kitahashi-v5/diagnostic-contact-sheet.png).
The former black ceiling checker is removed, real light battens and sourced
equipment visible in Hoshino workroom; front now has one physical pane and
visible real CRT/shelves, though the glass remains noticeably gray/milky.
Copper microdots are reduced (same-camera dark minima right221→193,
left79→44, lower18→9), not eliminated. The big flat rectangular patch on Aki
asphalt has been replaced with physical scanned repaired texture. The new
Hinata entrance/sign are no longer blocked by the trunk, Imai residential
front is visible, north fruit shop and machinery room have physically fitted
source geometry. The comparison remains visibly game-like: broad dark indoor
light gradients, some blank beige distant facades, plain roads and gray glass.
[Hoshino](kitahashi-v5/hoshino-workroom.png),
[photo facade](kitahashi-v5/hoshino-front.png),
[north](kitahashi-v5/north.png),
[Moriyama](kitahashi-v5/moriyama-works.png).
No Afterlight visual parity claimed.

Sealed candidate manifest
`adc9e1f08ba98fb993cb82aba94f09c9a8b8758c9549cd1b9d49650548d92f55`,
490 runtime files including manifest; local portable ZIP
278,497,759 B, SHA-256
`2bc0f0ca6884163fba6de4e4c974261c0fbea1135b8ed3f222c9725c8d72a84a`.
Exact file-by-file ZIP parity, compressed block pages and all image binding
ranges, and independent packed group/geometry audit passed. The oversized
ZIP is not duplicated in Git; the one-click web helper reconstructs it
from verified runtime and launcher bytes.
