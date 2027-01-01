# R16 10 independently reconstructed architectural types

Total 141,072 triangles; gzip 2,939,579 bytes. 10 original local model envelopes preserved (no enlarged collisions), all placements unchanged. Source build.py from exact R15 baseline. All 10 models have zero contact-atlas rows; no existing source contact charts or runtime shaders edited. The baked district ambient field remains R15; newly rebuilt geometry has real runtime shadows and sources but **does not represent new path-traced district calibration**.

## Actual replacements
- arch-house1: narrow two-storey plaster house with front-facing gable, independent side service and privacy windows, lattice genkan, sliding shoji, living room layers, real roof relief and soffits, meter and AC (15,024 triangles).
- arch-house2: hip-roof Showa family home, projecting timber/metal genkan porch, second-floor working balcony and drying bar, aluminum sash windows, side utility/AC, different rear service apertures (9,022 triangles).
- arch-house3: modern 1990s concrete/glass studio, asymmetric piers and recessed glazed wall, actual workbenches and books, flat roof parapet, aluminum balcony, rear and side service openings (9,616 triangles).
- arch-apartments: six rented flats on two floors, functional street gallery, individual door/window units, real slab and rail, exterior side stair, multiple utility meters and AC, hipped roof, furnished units and rear sash windows (13,300 triangles).
- arch-inn: one-storey traditional ryokan terminating east street: three-bay timber front, recessed lattice genkan and shoji, hanging noren, ceramic gabled roof, tatami rooms and low tables, side privacy and rear doors (13,484 triangles).
- arch-kyodojo: neighborhood dojo tall single-storey hardwood practice hall rather than same house skeleton, three-bay clerestory, high paper-screen window rhythm, timber frame, deep central gabled entry canopy, mats and shoe shelf, long pitched tiled roof (23,602 triangles).
- arch-kyomanga: early-Heisei manga and internet cafe, 2004-style pricing and lettering, broad glass and recessed entry, actual bookshelves and CRT desk stations behind windows, side/rear windows, flat parapet, sheet canopy and utilities (11,350 triangles).
- arch-kyorest: two-storey family restaurant: wide show window with real ceramic sample bowls, centered timber door under noren, external tiled eave, dining tables and stools, back kitchen and service access, individualized shoji floor (24,696 triangles).
- arch-flowers: Showa-inspired green kanban florist with molded cornices, actual ground window/entry, visible physical pots and individually shaped flower stems and petals, stock room and worktable, second-level sash windows, rear stock door and flat parapet (12,050 triangles).
- arch-heiwa: single-level old arcade prepared-food stand, actual serving counter, awning and cloth noren, serving bowls and back kitchenette, clear aperture, side frosted and rear service openings, shallow formed metal roof (8,928 triangles).

## Research consulted first
- Kyoto City conservation and reconstruction guides: https://kyomachiya.city.kyoto.lg.jp/wp-content/uploads/2022/01/iroha.pdf and https://kyomachiya.city.kyoto.lg.jp/wp-content/uploads/2021/11/saiseiplan.pdf
- Kyoto City Fujiike 1933 machiya: https://kyoto-irodoru.city.kyoto.lg.jp/nakagyo/fujiike.html
- Edo-Tokyo Open Air Architectural Museum, actual historic buildings/shops/inn/florist: https://www.tatemonoen.jp/restore/intro/east.php and https://www.tatemonoen.jp/about/images/pdf/leaflet_30th.pdf
- Manga cafe period evidence, Japan Forum June 2004: https://www.tjf.or.jp/newsletter/pdf_en/NL33_JCN.pdf; ITmedia August 2004: https://www.itmedia.co.jp/pcupdate/articles/0408/24/news003_2.html and February 2002 https://www.itmedia.co.jp/news/0202/13/chikouraku.html

No visual copying: sources inform architecture and typology, original authored signs use Noto CJK fonts. Real photographs are existing shared Poly Haven CC0 scan textures, every file SHA verified and listed in sources.json. Color, normal, and ARM maps physically mapped per metric UV. Gable/hip/flat roofs, depths, opening reveals, glass and interior objects use actual mesh.

## Integration
Copy architecture/*.glb.gz into imports/architecture; update sourceSha256, adaptedSourceSha256, decodedBytes and transferBytes in all three placements.json from receipts.json. Remove exactly the 17 old material-specific facade rules in removed-facade-rules.json. No dummy material names. No new shared maps, no emission override target for these 10 IDs. Rebuild manifests on combined release.

## QA
Khronos glTF Validator on all 10 raw GLBs: zero errors or warnings; URI informational notices for shared maps only. validator.json full output. Actual graphics and overlap audit findings are separately reported.

Audit all 141,072 triangles, actual float32 output: 0 geometric degenerates, 0 collapsed textured UV triangles, 0 normal/tangent unit/orthogonality failures, 0 same-facing coplanar overlaps > 1e−6 m² (within each rebuilt GLB; not full map world placement). Roof gutters were physically lowered 28 mm on two hip-roof types; florist downspout cap lifted 30 mm, eliminating all detected overlap. See audit-all-overlap.json.

Browser: R15 baseline regular Start succeeded and one house1 actual frame was captured; render crashed on second pose. R16 10-type overlay reaches ordinary ready menu successfully; current render attempt stopped after startup because integrated serial root test is needed to avoid concurrent SwiftShader pressure, so independent after screenshot not verified. Parent runs integrated QA.
