# R16 commercial buildings — R15-based candidate overlay

Scope: ten placed retail/crafts buildings on walking routes. Preserve instance transforms, collision/route geometry, actions, original base world and lightmaps. Not a claim of Afterlight parity.

## Research before modeling
- Kyoto City architectural design: https://kyomachiya.city.kyoto.lg.jp/wp-content/uploads/2022/03/zyouhousasshi.pdf (deep useful street eaves, lattice varies by trade, actual roof/joinery).
- Kyoto City preservation/reconstruction plan: https://kyomachiya.city.kyoto.lg.jp/wp-content/uploads/2021/11/saiseiplan.pdf (kawara roof, large lattice doors/projected lattice, plaster, actual openings).
- Kyoto documentary on shop reuse: https://kyomachiya.city.kyoto.lg.jp/utilize/vol02-hamayasan/ (large glazing/timber framework, misenoma separated from domestic rooms).
- Kyoto textile tradition: https://kyo-tsunagu.city.kyoto.lg.jp/kimono/waza_hito_dogu/ (weaving dwellings higher ground floor, regional light-admitting lattice).
- Kyoto Kamigyo commercial history: https://www.city.kyoto.lg.jp/kamigyo/page/0000029807.html (old retail fronts, early Showa signboard architecture).
- MLIT traditional townscapes: https://www.mlit.go.jp/common/001038753.pdf#page=32 (deep eaves/actual street-side lattice). Used construction references only; no reference images copied.

## Licensing
New photographic surfaces reused unchanged from R15, publicly released CC0 Poly Haven assets, content-addressed and independently hash-verified:
https://polyhaven.com/a/old_planks_02
https://polyhaven.com/a/japanese_cedar_planks
https://polyhaven.com/a/metal_plate_02
https://polyhaven.com/a/grey_roof_tiles
https://polyhaven.com/a/rough_linen
https://polyhaven.com/license
New geometry, aperture construction, original mesh editing, louvres and tile modeling authored for Yomichi. No external signs/textures or people added. Existing model license chain remains in R15 imports/credits.

## Model-specific work
1. arch-store (Komorebi cafe): three actual through-wall openings cut in external and internal surfaces, frames with sill/head drip, separate sash track/glass/physical folds, real upper room furnishings. Previously 16-triangle roof gains individually curved tile courses retaining bearing deck. Front flat lace replaced by real pleats. Original storefront/awning/menu/counter/door/chairs remain.
2. arch-timber: opaque emissive yellow material separated from actual window panes (small sign box retained). Upper recess gets real pleated textile, rod/runner/pull. True open gutter, brackets, bends/downpipe matched to existing eaves. All 51k original tri positions retained.
3. arch-takeout: synthetic shiny blue material on 13k individually modeled ceramic roof tile triangles replaced with narrow neutral photo-ceramic rules. Actual open trough/downpipe outside service opening. Closed physical display-case pane per interface alpha=.047, source 12 faces remain.
4. arch-village: preserve 112k surveyed timber workshop, add true open deep-eave trough, drainpipe, practical service enclosure/louvre/conduit on confirmed wall.
5. aki-komatsu: flat roof with raised parapet gains genuine folded standing seams and low-profile vent inside original bounds. Correct ceramic scan to flat metal. 12 closed clear glazing panes calibrated per interface. Contact primitives exact.
6. aki-weaver: real 1907 weave house, veranda, gutters, ceramic, shoji, loom retained. Downpipe connects existing actual gutter end to measured post. Frosted door intentionally untouched.
7. aki-kikuya: real canopy, barrel tiles, sash, noren, interior kept; upper ventilation cowl and individual louvers on verified exterior wall. 19 closed clear panes calibrated per interface.
8. arch-chuo: real merchant timber joinery, washitsu and ceramic retained. Separate actual broad pane faces from original shared dark glass/frame material, retain detailed frame geometry. Period receipt/ledger tray on measured tabletop away from tea cups.
9. arch-kyoto-gate: original 74k tris and 48 verified thin dielectric sheets remain. Discrete closed service enclosure/access cover/screws/conduit physically anchored on measured plaster flank.
10. aki-hoshino: original 174k measured copper kanban-kenchiku structure genuinely complex; do not add blind duplicate facade geometry. Untagged closed clear upper glass calibrated, special single thin display and transom unchanged. Pixelated text from legacy world maps/14-c.webp and maps/15-c.webp, not GLB, integration lead restoring raster lettering separately.

## Verification and integration
- out/receipts.json: exact raw/cooked transfer SHA256, original and new tri count, source edits.
- out/aperture-audit.json: 3 cafe apertures x25 independent ray samples; every original ray hit both wall layers and every candidate ray hits zero old wall layers in new opening.
- out/geometry-audit.json: new geometry/UV/normals; new opaque vs retained+new opaque same-facing coplanar triangles, 0.15mm plane and >1mm² positive-area gate. Zero new geometry/UV degenerates, zero positive-area pairs. Opposite-facing intended assembly contacts excluded; not an all-world old geometry overlap audit. All 12 contact-bound primitive descriptors and original ordered POSITION/NORMAL/TEXCOORD_0/_YOMI_LIGHT_UV arrays exact (Hoshino 3, Komatsu 6, Weaver 3).
- out/gltf-validation.json: Khronos official validator zero errors across all 10. Legacy warnings retained (e.g. missing authored tangent space). External fallback packed .bin source data resolved for validator only via hash-verified group bytes, offsets and per-image SHA; no output asset rewriting.
- baseline/hoshino.png, baseline/kikuya.png: actual ordinary R15 Start and two eye-level QA pose captures, software SwiftShader. Third capture crashed under concurrent software GPU load; these are baseline evidence, not a verified new R16 gameplay result. Exact integrated candidate needs ordinary Start, W navigation, visual before/after and D3D11 checks.
- Old lightmaps/contact coefficients unchanged. Runtime direct shadow/IBL/probes illuminate new components; new parts not independently physically rebaked. No claim exact offline indirect illumination on them.
- out/integration.json maps IDs, new cooked SHA/size and canonical relative path. out/rules.json narrow additions and one replacement. Preserve adaptedSourceSha256 provenance of original chart-bearing geometry (same original rows), update cooked sourceSha256. Contact metadata remains valid for retained original rows. integration.py example private working copy application; root responsible for final manifest/merged release. New images reference verified existing shared root maps. Original material names/emission definitions required by lighting preserved.
