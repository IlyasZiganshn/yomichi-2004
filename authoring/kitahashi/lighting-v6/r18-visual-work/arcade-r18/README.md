# Kitahashi arcade refinement
Three isolated source models only; no changes to public release.

## Research before changes
Kyoto City historic commercial arcades: https://www.city.kyoto.lg.jp/kamigyo/page/0000029807.html
Fushimi 1971 arcade: https://www.city.kyoto.lg.jp/fushimi/page/0000013450.html
MLIT 1957 Sakaemachi historic arched gate: https://www.mlit.go.jp/tagengo-db/R5-00686.html
MLIT arcade structures: https://www.mlit.go.jp/road/ir-council/ppp/kenkyu/pdf04/2_2.pdf
Google Filament PBR: https://google.github.io/filament/main/filament.html and https://google.github.io/filament/main/materials.html
Gallina 4mm opal LT 50%: https://gallinausa.com/complete-product-listing/ (optical analog, not exact manufacturer).
CC0 real clay scan by Rob Tuytel, https://polyhaven.com/a/red_brick_03, license https://polyhaven.com/license; official direct 2K maps retained in scans:
https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/red_brick_03/red_brick_03_diff_2k.jpg SHA c37ef11bb94a533d1c758c5c7d7199264e90f19b23946766c7c59aa189c11ff6
https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/red_brick_03/red_brick_03_nor_gl_2k.jpg SHA 3bcb8714c450369915a9608a9e5318433a5e5df932184519bdbfd993dec16a9f
https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/red_brick_03/red_brick_03_arm_2k.jpg SHA 8866779a31fdda349433ed749b299bf0b4bb7c56b1ca12637ca3d17642a07982
Existing licensed CC0 https://polyhaven.com/a/metal_plate_02 from R16 shared source; input SHA in source script. Original fictional sign from r16-mixed/src/authoring/kitahashi/infra/models.py, Noto Sans CJK JP Bold (OFL).

## Actual changes
Gate: 600 beveled running-bond actual ceramic slips replace flat brick print, 16 original photographed clay samples randomized deterministic and padded texture atlas. 5.5mm head joints, 5.84mm vertical bed joints after scale; recessed mortar 7.6mm. Original granite caps, arch, clock, fixtures and placement retained. Open tile backs enter bedding by 0.2mm with no coplanar faces.
All three: enamel painted materials get restrained actual scanned microstructure, maintained original color factors/UV1 AO; physically dielectric roughness ~.56, normal strength .17. Unchanged bare structural metal, supports and geometry. No broad fictional rust or joint-wear decals.
Gate: exact original fictional sign recreated at native 1240x330 resolution, no artificial sharpening. Runtime fallback should allow 1024px image Original Kitahashi gate lettering 1240px and ideally clay atlas 1024px.
Both roofs: source opal polymer panel closed manifold 232 tris, each edge incidence 2, physical 4mm curved shell unchanged. Nominal straight-through two-layer alpha T .36 to .533 with .27 alpha; roughness .35 to .47. Matches analog range, not actual participating-media scattering. Retained original framing and roof panels; did not invent unverified new gutters. Integrated actual lighting visual acceptance required.

## Reproduction
From this directory run python refine_arcade.py, python audit.py, node validate.js, python compare_elevation.py. Uses earlier shared authoring helper ../commerce-r16, validator ../aki-r16/node_modules and exact input ../r17-light. Copy three gzip GLBs and 8 out/maps JPEGs to isolated candidate canonical dirs. New output raw gate SHA ea3148bcb57dafdfc2cfa7d0993a6fd58498e440d1a8542f9303513f75314e5c; entry 0510d1ffc200d24647f38bc9fbfb6f6d13dd9d350bd0332c66c6f6b68433fb97; span d0c5426136ce895741a5c1e462ebac7f360a43251d3538e15af5ddef5b9d6d46.

Retained all preexisting primitive descriptors, indices and ordered attributes (except replaced p7), same original material definitions for luminaires. New primitive p11 mortar. No contact-atlas bound rows. 10816 newly emitted tris: 0 degenerates (position/UV), 0 overlaps including opposite-facing at 0.15mm and 1mm² thresholds, max normal residual 5.96e-8. Official Khronos 0 errors each, 5/5/7 warnings (generated tangent space on existing source geometry, NPOT artwork, retained unused resources). New geometry explicit tangent. No route/placement/collision changes. New physical rebake required.

out/full-comparison.jpg and out/brick-close-comparison.jpg are same-projection/same-simple-light CPU raster diagnostics on exact actual meshes/albedo, NOT gameplay screenshots. R16b actual ordinary screenshots were reviewed before changes; integrated candidate browser/gameplay visual acceptance remains pending coordinated root QA.
