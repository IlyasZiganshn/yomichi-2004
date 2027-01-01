# Isolated V4 renderer lab (not installed on V3)

No V4 native bake/browser run has occurred in this engine lab while the lead's
independent V3 endurance uses the sole GPU slot. Actual V4 native source,
refinement, and job generation belong to transport. Lead owns final new
authored lock and all release actions. Never apply these scripts to frozen V2/V3.

## True per-instance surface diffuse irradiance

Final target list/proof comes from transport. Current proposed five targets:
aki-hinata, aki-hoshino, aki-kikuya and arch-chuo (merchant receiving room),
arch-kyoto-gate (entry/service counter); roof and explicitly named glazed
small-item materials excluded where transport target receipt says so. Raw
provisional five-target refinement has 49,814 exact planar added triangles,
31,238 vertices, 525,012 welded unique receiver sides / 323,997 mapped vertices,
~5.18 MB raw RGBA16F and ~25.20M primary paths at 48spp. Exact final authored
lock must be rechecked if placement/model additions continue. Old source V3
GI/GLBs may not be reused for these target vertices.

Native solver integrates physically incoming hemisphere radiance cosine/pi
at actual transformed static vertex position and smooth normal, with actual
geometry/material/transmission. Direct disk is separate; unlike a second AO map
this is measured indirect diffuse with modeled contact. Front/back receiver
sides are independently sampled. Weld shared position and smooth normal across
UV/material boundaries for zero seams, retain different facing sides. Near
long planar triangles are subdivided with actual interpolated attributes to
provide physical spatial samples and held-out centroid audit; no geometry
impostors or decorative shadow filters.

ABI agreed with transport:
* physical metadata: imports/surface-gi.json, version1,
  encoding='rgba16f-linear-irradiance-valid', texelsPerVertex=2,
  width,height,bin='surface-gi.bin.gz', compressed SHA, decoded raw SHA,
  inputDigest, canonicalGeometry, entries with instanceIndex, modelId,
  nodeIndex, meshIndex, primitiveIndex, adaptedSourceSha256, vertexCount,
  baseTexel. doc.surfaceGI={url,sha256}. Transport's install_surface_gi.py
  is authoritative and checks exact authored/cooked native lineage, independent
  actual centroid interpolation and seam audit.
* runtime loadVertexGI verifies metadata/data hashes, geometry digest, per-model
  adapted source SHA, range bounds/overlaps, index/vertex count and every mapped
  row. Missing optional descriptor yields no network request, zero texture
  and exact previous SH fallback.
* explicit free instance attribute14 bakedBase, stride120 (previous116).
  Vertex-only texture slot16 (WebGL2 combined>=32, vertex support), texelFetch
  at base+2*gl_VertexID front and +1 back. Indexed/multi-draw contiguous spans
  preserve original index IDs. Depth shader remains original and doesn't
  fetch GI. Front/back varyings interpolate perspective-correctly; fragment
  chooses gl_FrontFacing in same convention as existing Ng. Valid baked
  diffuse replaces only SH E, NO direct/sun/spec/dynamic shadows changed.
  Invalid/missing side fallback previous SH. Avoid multiplying measured
  diffuse by duplicate macro AO; retain authored AO on probe specular and
  unmeasured rows. Normal maps still perturb direct/specular; phase1 exact
  smooth-normal irradiance is scalar RGB; directional moment phase separate.
* install-vertex-gi.py changes only new V4 JS/module, syntax tested on copied
  actual V3 renderer and actual provisional V4 runtime anchors. test-vertex-gi.mjs
  fake-GL tests positive front/back half texels, metadata digest/address, wrong
  geometry/source, duplicate, absent-field fallback. Actual shader linking/
  visual/ordinary/endurance gate remains mandatory only after genuine bake.

Do not stage an independently synthetic field. The transport install_surface_gi.py
validates original lock/cooked GPU lineage and actual heldout interpolation.
Install data BEFORE dynamic capsule split or high-display/external fallback
transport edits that alter final file hashes; doc.surfaceGI marker survives.

## Optional exact local fallback GLB payload externalization

Current V3 estimate on 101 cooked GLBs: 564 fallback refs, 440 unique baked
fallback images, removable embedded bytes 24,767,804, unique fallback bytes
19,475,410, original gzip model transport47,061,736 B. Cooked arch-chuo one
actual model test (temporary buffers only): 3,326,195→1,999,349B gzip,
saved1,326,846 (39.9%), exact all76 non-image bufferViews and28 image payloads,
normalized glTF metadata identical. No model/texture creation, no CDN, no
image quality change. ETC2 capable clients skip these fallback files; unsupported
clients fetch verified content-addressed exact existing fallback image bytes.
Destination total also avoids duplicate ~5.3MB fallback image copies.
Full actual V4 transfer saving should be measured after new cook.

externalize-fallback.py estimates or applies only on a new private V4 cooked
scene. Preserves all bufferView numeric IDs and binary geometry; image views
are no longer referenced by images, stay valid four-byte filler, and exact
cooked original images move to local relative texture-fallback SHA+MIME paths.
Index receipt records old/new cooked hashes and exact source lineage. Rebuilds
and proves complete normalized glTF semantics and non-image bytes *before*
private staged writes. No fallback textures removed from deliverable: include
every file in final HTTPS manifest.

patch-external-fallback.py adds verified-fallback.mjs to existing lazy imageBlob
loader only, verifies local origin, byte length and SHA before image decode.
ETC block path returns before fallback request. Optional QA-only
?qa=1&forceFallback=1 allows actual terminal non-ETC path testing in a separate
browser. Optional source verifier extension restores normalized original image
reference while proving fallback path/hash and externalization receipt. Synthetic
structure/URI/geometry and fetch integrity tests passed. Correct fallback image
decoding and exact pixel-equivalence on both real ETC and forced no-ETC browser
remain mandatory; do not publish this optimization without those tests.

Use after native and vertex-GI physical receipts and dynamic capsule source
split; BEFORE pack-visibility (it checks final decoded model SHA). Transport
source authoring GLBs untouched. Runtime patch may be applied after accepted
engine-next install; native verifier extension on isolated V4 source only.
No need to alter spectral/physical bake, since source texels, geometry and
materials unaffected.

## Combined V4 runtime order

1. Fresh authored V4 frozen, native/compat/old/mixed sun and true vertex field
   on that physical lock; texture pack/cook, exact raw↔GPU verification.
2. Authoritative install_fields, install_compat, transport install_surface_gi
   while cooked geometry still matches authored verification exactly.
3. Resident, machines (actual capsule 402 grip), accepted engine-next install.
4. Optional external fallback ONLY if lead approves and actual fallback A/B
   planned; patch loader/verifier, regenerate optional visibility metadata.
   Otherwise pack-visibility on exact final cooked GLBs as usual.
5. Cascade, measured SUN6, display sky matching physical source receipts.
6. Props runtime-v4/install.py wrapper after cascade/mixed/visibility (runs
   photographer and actual moving rail; fixes Hoshino normal texture unit4
   vs old unit3 native GI, correct moving rail cascade binding). Latest
   wrapper rehearsed against copied sealed V3 JS with actual V4 static markers,
   correct shadow timing of both actors and exact source anchors, syntax PASS.
7. install-vertex-gi.py runtime module, final manifest/assets proof, actual
   shader compile and visual/gameplay/600s tests. Keep V3 rollback intact.

## Future thin clear pane optics

Separate v4-glass-design.md at engine-next root, scalar physical two-interface
calibration 489,648 numeric cases PASS, two HDR blend passes avoid extra texture.
Not implemented on V3 or combined V4 field by default; changes physical
transmittance require its own native authored lock/bakes, and actual pane
classification. After initial surface GI task if lead chooses.
