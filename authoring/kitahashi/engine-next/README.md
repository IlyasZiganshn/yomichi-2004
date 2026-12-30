# Kitahashi renderer optimization / measured daylight extension

Private isolated working tree. Do not publish `fixture` or `sun-test` as source assets; the latter deliberately contains **synthetic** test bytes. Never patch the frozen `candidate-v2-play` or `v2stage`. Build a fresh stage from the canonical assembly + cooked ETC2/EAC + authorized physical fields, then apply the scripts below.

## Exact geometry/render optimization
```sh
python engine-next/install.py NEW_DIST
node engine-next/test-conservative.mjs
node engine-next/audit-visibility.mjs NEW_DIST
node engine-next/audit-mirrors.mjs NEW_DIST
```
Applies after dynamic resident and machine installation (the machine's rotating grip is deliberately excluded from CPU static occlusion). Does not touch geometry bytes, model placements, surfaces, sky, transport, collisions, clock or gameplay. Only eight JS/modules and the existing main script are affected.

* Exact CPU rigid opaque geometry occlusion: actual triangles/coplanar joined quads, never alpha-masked or blended; conservative full-cell coverage & strictly farther AABB, clip, mirror, front-face, and numerical guards. Missing occluder or depth never rejects.
* Dense rigid primitives retain strictly original vertex/index order, split into contiguous spans with padded box. Subdraw only spans that cannot be proven outside/occluded; single-placement opaque primitives, no reordered coplanar ties. Reusable source buffers and VAOs, multi-draw when supported, fallback coalescing.
* Actual window UV bounds scissor planar captures: same camera, projection, texture size, update thresholds, lighting, and cache lifetime. Scissor is padded for projected neighboring matching panes + interpolation. Use narrowed culling matrix only, not modified raster camera.
* Distinct main opaque shader without discard, eligible for early depth. Exact same material/BRDF/source formula. Active mixed capture shader explicitly excludes old reflection/rough functions (only active district GGX path remains). Shared per-view uniforms cached and static shadow reuse preserved. Legacy fallback remains for older physical datasets.
* Frame pacing and adaptive resolution: animation/input RAF remains independent. Adapt resolution using actual completed render-frame latency, not RAF polling frequency. Fixed-size backing allocation, original .62..1 bounds, hysteresis, no QA-mode adaptation. Optional `?engineProfile=1` provides nonblocking elapsed-query diagnostics shadow/mirrors/main/post where supported, CPU and fence latency when unsupported.
* `?exactBaseline=1` bypasses occlusion/spans/scissor/early-depth/actual-frame resolution adaptation and retains original pre-specialization shader for matched v2 comparison. Only after this comparison is exact should changes enter a release. Mixed solar v3 retains required physically active shader specialization in both modes.

CPU proofs (not GPU render certification): 15,000 random AABBs, 129,684 sampled geometric ray assertions, zero false rejection; on original v2 1120 sampled cameras /1262 native mirror captures, 429,784 potentially sampled glass UVs contained by guards, 94.17% of mirror pixel area skipped. First CPU visibility estimate over 56 views ~20.17% fewer imported triangles, ~12.24% fewer draw batches; repeat on actual final scene. No guarantee of hardware FPS. Actual browser matched A/B/ordinary live test required; `ab.py DIST OUT original|baseline|optimized` reads real canvas and trusted ordinary input. Never parallelize software browsers on this host.

## Optional offline visibility index
After install.py and final GLB cook (before manifest sealing), run:
```sh
node engine-next/pack-visibility.mjs NEW_DIST
```
Produces `imports/visibility-index.json.gz` and adds its SHA to placements metadata. Keeps exact original index spans and only current real opaque candidate polygons; omitted candidates can never cause false rejection. Loader checks gzip SHA, decoded model SHA and span integrity. If unsupported or stale it computes from actual loaded geometry instead. This precomputes triangle preparation once at packaging rather than at every Start. Omit until CPU/IO slot permits; runtime does not request the file when absent.

## V3 measured sky (optional)
Apply only after transport bake/install using exactly that low sky. Copy generated physical source provenance into release docs.
```sh
python engine-next/install-sky-display.py NEW_DIST daylight-v3/sky-hi
```
Validation checks exact low `sky-angular.bin.gz`, high SHA, shape & format. The measured high HDR sky is used by atmosphere only; surfaces continue the matched 96x48 directional radiance, direct sun/calibrated disk/position unchanged. Preserves baseline build if no display source provided.

## V3 mixed static solar disk (optional)
Transport independently traces two 640x1536 physical receiver regions with all real static geometry and glTF material opacity/transmission. Layer definitions (texel centers):
* 0: u=(Z-4)/32; v=(X-8)/60. Entire Kitahashi route.
* 1: u=(X+23)/38; v=(Z+74)/39. Residential/courtyard.
* GZIP decoded header le u32: 0x314d5359,640,1536,2. Then layers [layer,row,column,2] RG8. Red=round(255*transmitted disk fraction); green=0 invalid, else 1+round(254*(height+.30)/1.10), height in [-.30,.80].
* Static only: dynamic crossing/train/resident shadows remain independently sampled on every affected receiver.

Apply after exact staged v3 physics, old ground cache and engine optimization:
```sh
python engine-next/install-mixed-sun.py NEW_DIST mixed-ground.bin.gz --check-only
python engine-next/install-mixed-sun.py NEW_DIST mixed-ground.bin.gz
```
Preserves all four existing 640×1536 old-only layer bytes intact, appends two layers, bumps SUN5→SUN6. One existing GL RG8 texture object and one sampler per native/import pass; no extra texture. Native uses existing unit10, active imported shader freed unit11; no old rough branch in that pass. Individual bilinear receiver taps validate physical vertical position, confidence fades into previous old×import static PCF on missing, height-mismatched, non-ground, foliage or blend; mip filter only when heights match. A measured fraction replaces old×import visibility rather than multiplying the same shadows twice. Dynamic shadow factors remain after this selection. Never apply synthetic ABI bytes from sun-test. Require physical compiler/bake validation and actual browser QA.

## V3 wide-horizon static façade shadows
```sh
python engine-next/install-cascade.py NEW_DIST --check-only
python engine-next/install-cascade.py NEW_DIST
```
Use on the enlarged district before final QA (not for v2 matched A/B). One depth-comparison atlas 2048x3072, near 2048 square covering the whole walkable region and conservative receiver margin; far 1024 square keeps actual horizon casters and silhouettes. Four thin opal bands use near projection. WebGL2 minimum 2048² packs 1536 near, 512 far and four 512 bands in the same texture. Adds about 4 MiB compared to old atlas. Every potentially relevant far caster is retained by conservative light-space projected bounds, not camera distance; cascade fades only in guard perimeter beyond the walkable bounds. No new sampler, no camera-dependent atlas captures. Receiver-plane adjusted PCF and inset tile sampling prevent atlas cross-talk. Real GPU and visual matched validation mandatory.

## Reproducible v3 complete seal (do not run ahead of native GO)
```sh
bash source-next/authoring/kitahashi/engine-next/seal-v3-recipe.sh \
  v3-authored v3-bake daylight-v3/sky-hi NEW_DIST EXTERNAL_CACHE engine-work/cache/cook-cache
```
Paths above are relative to the Yomichi workspace directory. Script refuses an existing destination and never mutates authored or public v2. Validated preflight 101/101 authored GLBs match source, 569 placements, 503 unique PBR raster-role keys, 384 valid cache hits (129,826,192 block bytes) and 119 new encodes, 0 bad relevant blocks. The measured ETC/EAC cache is outside any deploy. Build deps verified etcpak 0.9.15, NumPy 2.3.5 and Pillow 13.0.0. Runtime-only rehearsal on actual v3 source passed all anchors (day road, stable targets, pacing, resident, crank, optimized engine, cascade and high sky) without hard GPU/physics work. Full mixed solar installation requires real matching transport receipt, not a rehearsal.

## Publication
Commit the source modules/scripts and documentation (not fixture/sun-test, GPU caches or test image dumps); build from clean assets/placements with new physical field receipts. Existing native + imported packed deployments remain separate. The user canonical URL is owned by lead/integration agent only.
