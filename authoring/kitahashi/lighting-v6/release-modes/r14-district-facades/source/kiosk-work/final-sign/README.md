# Hoshikawa newspaper kiosk — Yomichi 2004
A complete replacement of the blurry old roughly 42,000-triangle iPhone-scanned tobacco booth, not an upscale or cosmetic filter. The visible original scan had missing spokes/jagged roof, smeared products and a compressed atlas. New mesh is original and sourced from period architectural observation, not copied photographs.

## Design
The Museum of Tobacco & Salt's [historical shop exhibition](https://www.tabashio.jp/exhibition/2024/2402feb/) documents street-service counters and show windows, their signage and retail displays; [its 2004 exhibition note](https://www.tabashio.jp/news/blog/2014/04/index.html) describes the 1978-style reconstructed tobacco shop. [2006 Japanese newsstand photographs](https://commons.wikimedia.org/wiki/Category:Newspaper_stands_in_Japan) were studied for folded newspapers and visible magazine arrangements. [Kyoto's documented machiya](https://kyoto-irodoru.city.kyoto.lg.jp/nakagyo/fujiike.html) informed timber/glazed frames and modest plaster/cladding. These are research sources only; no photo pixels were embedded.

The z+ street face is an asymmetrical street service counter with an actual open middle aperture, two separate single-surface glazing panels, shallow interior shelving and a visible cashier drawer, original 2004 fictional newspaper bundles and magazine covers, physical cedar boards, aged timber frame, formed-metal corrugated roof, underside rafters, fascia and brackets, metal edges, a red period postal box, and original Japanese shop sign (星川売店). No characters or people.

## Exact integration
- Keep model id `ky-shop`, URL `district/shop.glb.gz`; replace bytes in each mode. Keep placement [31.45,0.025,20.08], yaw=0, scale=1; keep existing collider. Geometry bounds x [-1.534,1.46], z [-1.205,1.23], y [0,2.684] remain inside its old envelope.
- Set `sourceSha256`, `adaptedSourceSha256`, `decodedBytes`, `transferBytes` to values in receipt.json. Old packed texture-fallback attribute is stale: remove `embeddedFallbackSourceSha256` from only this placement model. The new GLB has embedded independent JPEGs and does not alter shared R13 texture pages. There were no contact-atlas rows for ky-shop. Runtime visibility precalc is keyed by source hash and therefore rejects the old mesh's entry automatically. Existing district irradiance remains an approximation: imported geometry sunlight and shadow atlas use actual new model, but district indirect radiance was not re-baked.
- GLB has 4,448 triangles and 20 active primitives, 21 images. Vertices/normals and explicit handed tangent frames, metric UV and artwork UV. Audit 0 degenerate geometry/UV triangles and 0 same-facing coplanar triangle overlaps above 1 square mm; Khronos validator 0 errors / 0 warnings (9 informational unused UV/NPOT notices).
- No external runtime URLs, no renderer/shader code modification.

## Material provenance and reproduction
15 source maps recorded in sources.json with exact URLs, original dimensions, license, author and SHA256. All assets are publicly released Poly Haven CC0 assets; explicitly excludes vaulted/Patreon-only materials. Original 2K maps reduced to at most 1024px in model, OpenGL normals with explicit tangent and ARM channels (AO/Roughness/Metallic). The 6 original print maps are raster-authored from scratch (fictional August 2004 Japanese titles, hours, magazines, postal lettering). Font Noto Sans CJK used for rasterization only; no font files redistributed.

Rebuild: python build_kiosk.py --scans path/to/downloaded/source-scans --out final
The 15 downloaded JPEGs must be named as in sources.json. Dependencies Python, NumPy, Pillow, installed Noto Sans CJK regular and bold fonts.
