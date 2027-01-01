# Yomichi · August 2004 · shop-house reconstruction
Original fictional architecture, furnishings, mesh UVs and Japanese business identities. New geometry replaces, rather than covers, four inherited lots.
- E1 星野写真館: a shallow open corner to the street and sheltered entry, analog counter, photographic stock, drawer counter and period CRT, a setback processing wing with folded-metal roof.
- W2 中華そば 菊屋: street-level ramen counter, a split cotton noren, half-wall sash, real back cook line, stool bases and upper living rooms under wave tile.
- W1 住宅と木工作業場: compound silhouette with a genuinely recessed engawa and garden openings, one-story joinery annex and setback tiled upper house.
- E3 ひなた コインランドリー: small one-storey hall with a set-back sliding entrance, seven front-load washers, two stacked dryers, bench, tube fixtures.
Each shop has a navigable public area and a specific E interaction; a physical 2004 coin-operated vending cabinet at the laundry sells barley tea, and a grille and fan model gives the lab condenser a real 3D location. The closed residence is not a public interior. All buildings join the maintained native street in metres; there is no gallery backdrop.
## Source of visual research — photographs studied only, not included in exported models, textures or screenshots
- yisris, Yanaka, near the photo studio, 2006-05-06: https://commons.wikimedia.org/wiki/File:Yanaka_Ginza_by_yisris_in_Tokyo.jpg . The image shows how a perpendicular photo-processing sign, projecting awnings and utility wires read from across the narrow street. No business names or logos were copied.
- kolshica, Yanaka Ginza, 2007-03-04: https://commons.wikimedia.org/wiki/File:Yanaka_Ginza_Street_by_kolshica_in_Tokyo.jpg . Shopfront openings have material thickness, an irregular skyline and shaded sales zones beneath shallower sign bands. A reference within the requested 1998–2007 period, not a 2004 survey or a source for the fictional lot geometry.
- Afterlight, Thomas Ricouard (visual quality benchmark only): https://developers.openai.com/showcase/afterlight and https://afterlight-piscine-des-ormes.openai.chatgpt.site/ . No Afterlight geometry, shaders, images or audio included.
## Texture assets from Poly Haven
All four downloadable imagesets are CC0: https://polyhaven.com/license . Original 1K JPG base colour, OpenGL tangent normal and packed ambient occlusion/roughness/metallic maps come from the directly downloadable texture files (not the website's copyrighted preview images). See scan-manifest.json for each download URL, hash and pixel dimensions.
- https://polyhaven.com/a/japanese_wooden_wall — charred/sheltered cladding.
- https://polyhaven.com/a/japanese_cedar_planks — exposed timber members and joinery.
- https://polyhaven.com/a/beige_wall_001 — Japanese buildings' mineral/rendered surface substrate (generic painted/plastered scan).
- https://polyhaven.com/a/grey_roof_tiles — weathered ceramic roof surface, combined with modeled eave noses; no claim that a European scan documents a particular Japanese building.
Signs are original lettering rasterized from installed Noto Sans CJK (SIL OFL); no glyph program is embedded or redistributed. Photographs are never projected onto meshes.
## Rebuild
Set YOMICHI_R21_SCENE to the archived r21-scene.json.gz (or place the inherited sealed R21 scene in ../baseline/game/renderer.js). Install Pillow/Noto CJK, then run python build_street.py, and blender -b --python blender_source.py. The first step uses Pillow and Noto CJK at /usr/share/fonts/opentype/noto/. The .blend packs its textures and contains 4 named editable collections. The .glb contains 4 storefronts in their common world placement and the KHR_materials_transmission panes. Collision/render/interaction data are separate in street.json. Editing PBR or rebuilding GLBs need not touch R21/1.4.
