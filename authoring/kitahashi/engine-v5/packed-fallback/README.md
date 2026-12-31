# Packed local fallback — isolated runtime transport optimization

The ordinary ETC2/EAC GPU path uses already cooked block textures, not embedded
PNG/JPEG/WebP fallback images. This change moves the *identical* fallback bytes
to deterministic, content-addressed, <=4 MiB groups (unless one image itself
exceeds 4 MiB). No raw model, geometry/accessor, UV, source material, source
image, animation, shader parameter or licence is altered. Only the GLB cooked
fallback storage representation changes.

Run on a new complete cooked stage (never the frozen public or raw candidate):

    python pack.py NEW_STAGE
    python audit.py UNTOUCHED_COOKED_REFERENCE NEW_STAGE
    node test.mjs

The runtime imports-gltf image loader must call verifiedFallbackImage(url, meta)
from the included module for each packed fallback. Each group is fetched
lazily, same-origin, and verified by full SHA256 + length exactly once; each
image is independently verified after slicing its range. A failed fetch or
digest is not silently replaced. All ranges are nonoverlapping and cover the
group without gaps.

Actual exact V4 cooked stage private proof: 115 GLBs, 816 image refs, 580 unique
exact images, 2064 unchanged non-image bufferViews. Six data files plus index
replace 580 independent fallback files. Normal compressed-GLB transfer before:
58,813,689 B; after: 30,112,065 B; savings 28,701,624 B. Total packed fallback
23,002,196 B. See proof-v4-cooked.json, independent-proof.json. This is exact
transport byte savings, not FPS or device startup-time evidence.
 
Required before shipping: actual normal ETC2 ordinary Start/W/P (zero fallback
group requests) and forced non-ETC ordinary Start/W/P (groups actually fetched,
all content verified); matched fixed views compared separately to embedded
reference in both paths; exact final manifest, no missing HTTP/JS/WebGL requests
and same canonical publishing gates. If the evidence is incomplete keep the
embedded stage. The optional optimization does not change native baked optics.
