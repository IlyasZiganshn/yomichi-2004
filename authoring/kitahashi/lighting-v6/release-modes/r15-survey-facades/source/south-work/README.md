# Surveyed Kyoto physical-facade materials
The central south-bound screenshot (R14 camera x=0,z=24,yaw=π) identifies the
first building in `arch-kyoto-south` (model X=-8.478…−2.483 and front Z≈−3.03;
world placement X=4.81,Z=33.825). This is a surveyed low-polygon shell carrying a
512×256 atlas, not a high-resolution facade. Its original 850 atlas triangles
have ~210.8m² area but total atlas UV area only 0.169. The original atlas's
fallback JPEG is 23,676 bytes.

No model placement, footprint, collision, surveyed vertices or ordered face
corners changed. Explicit facade source regions separate plaster, lattice/joinery,
window panels, sash, plinths, cedar boarding, roof/eaves and weathered metal.
Privacy panels deliberately remain opaque, since the surveyed buildings have no
behind-glass interior. No geometry opening is invented. All scan-bearing surfaces
use actual metre-scale projected UVs and physical normal, packed roughness and
occlusion scans. Original non-atlas primitive and image metadata unchanged.
No contact-atlas entries exist for these eight models.

`rebuild_south.py` is the exact targeted south reconstruction. `rebuild_groups.py`
uses measured front-facing source orientations and opening position bands on the
seven other survey groups. Its generic material inference is only based on
geometry and old-atlas surface color cues, never retained photographic shading;
same planar chart-connected triangles and pre-existing coplanar overlaps share
the same material to prevent introducing cross-material seams. These are material
reconstructions of existing surveyed shells, not handcrafted full new houses.
A matched actual walk screenshot is required for acceptance; exact geometric
preservation alone is not evidence of photorealism.

## Research before implementation
- Kyoto City, traditional machiya guide and photographed two-storey examples:
  https://www.city.kyoto.lg.jp/sogo/cmsfiles/contents/0000063/63885/h19natu0104.pdf#page=2
- Kyoto Tourism, wooden mud-splash guards, lattice patterns and privacy:
  https://www.moral.kyokanko.or.jp/en/kyoto-touristship
- ICOMOS 2006 Japan report, historical Kyoto machiya front and eaves:
  https://iclafi.icomos.org/wp-content/uploads/2025/07/ICLAFI-2006-Japan-BufferZone.pdf#page=147

No external reference-photo pixels copied. The real CC0 PBR source maps come
from Poly Haven's public individual download pages, cited previously in the café
source receipt. The source files were downloaded before implementation and
exact content SHA-256 is in each model receipt. Original maps are downsampled to
1024px; normal vectors renormalized; JPEG quality 95, no chroma subsampling.

- https://polyhaven.com/a/painted_plaster_wall (Amal Kumar)
- https://polyhaven.com/a/white_plaster_02 (Rob Tuytel)
- https://polyhaven.com/a/old_planks_02 (Rob Tuytel)
- https://polyhaven.com/a/japanese_cedar_planks (public unlocked August 2026)
- https://polyhaven.com/a/grey_roof_tiles (Rob Tuytel)
- https://polyhaven.com/a/metal_plate_02 (Rob Tuytel)

All new direct map URLs use the SHA-256 content filename and raster ID, shared
between every group. Root import location `imports/facade-model-maps` holds
the map set once. Original fallback page references remain unchanged.
