# R16 surveyed buildings and terrain-preserving horizon reconstruction

## Research and provenance before authoring
Historical Japanese source guidance was consulted BEFORE implementing:
- Kyoto City 2000 municipal comprehensive plan: narrow street fronts, elongated lots,
  lattice doors, upper mushikomado earthen walls, tiled roofs:
  https://www.city.kyoto.lg.jp/sogo/page/0000035741.html
- Kyoto City field survey and documented storefront/wood-framed sliding glazing and
  projecting lattice types, 2011:
  https://www.city.kyoto.lg.jp/tokei/cmsfiles/contents/0000089/89608/whole.pdf#page=104
- Kyoto City machiya repair/conservation guide, documented roof and front structure:
  https://www.city.kyoto.lg.jp/tokei/cmsfiles/contents/0000161/161706/kyomachiyadekirukotoshu-R3.pdf#page=18
- Kyoto City traditional wood construction guide:
  https://www.city.kyoto.lg.jp/tokei/page/0000161706.html
- Project PLATEAU, City of Kyoto / MLIT (FY2025) surveyed source geometry and pre-2004
  construction metadata, CC BY 4.0: https://www.mlit.go.jp/plateau/
  The original source records and GML IDs are retained in the receipts; this is fictional
  adapted architecture, not a claim that a 2025 facade looked unchanged in 2004.

All seven texture sets from R15 remain byte-exact and shared by content: Poly Haven
public CC0 scanned painted_plaster_wall, white_plaster_02, old_planks_02,
japanese_cedar_planks, grey_roof_tiles, metal_plate_02, rough_linen. The original R15
provenance receipt is included as r15-scan-provenance.json (per-source hashes/ URLs).
No source photograph is retained on newly constructed house walls. No additional
texture data is necessary; root imports/facade-model-maps already contains all assets.

## Reproduction
From workspace, with r16-base present, numpy/scipy available:
  OPENBLAS_NUM_THREADS=1 python r16-kyoto/build.py
  OPENBLAS_NUM_THREADS=1 python r16-kyoto/build_horizon.py
  OPENBLAS_NUM_THREADS=1 python r16-kyoto/audit.py
  node r16-kyoto/validate.js

The 20 near houses use original_survey.py's measured source parcel size, position,
yaw, height and existing collision records; each has a separately specified
front architecture/type, real aperture-cell walls with thickness, window/door
jambs, structural lintels, actual separate glazing, locally folded private curtains
or recessed shop shelving, rear and side windows, physical roof slopes/eave
fascia/ridge and tile-roll geometry, gutters/downpipes, balcony rails and service
fixtures. No actor or protected audio. Each building has a record with all
opening dimensions and source geometry position. Original world routes and
colliders are unchanged; no new traversable interior promised.

The 61 horizon buildings preserve source locations, height/elevation and conservative
oriented roof footprints determined from original connected source geometry and
matched to recorded construction IDs. North source polygons are irregular; some
roof footprints were conservatively reduced to avoid projected overlap. No source
roads/terrain removed, no boundary fog or panorama substitute. Exterior rear faces
have physical window/door apertures. Distant roofs use lower geometry detail than
near roofs. All 61 original period-specific source construction records retained.

## Scope
This is candidate geometry/material pack; actual matched in-game evidence is required
before promotion. A technical pass does not guarantee photorealistic quality or
absence of every visual source issue. Root integrates into an independently checked
R16 copy, preserving R15 canonical rollback.

All final files: out/*-r16.glb.gz. Exact compressed and raw hashes and dimensions:
out/all-models-receipt.json. Existing model IDs unchanged by integration.
