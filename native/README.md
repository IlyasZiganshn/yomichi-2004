# Yomichi light transport — Aki street

This is the native authoring toolchain, not an offline image painted onto the road. `make.sh` needs a C++17 compiler. The numerical examples use Python 3, NumPy and Pillow, and `compare_browser.py` additionally uses a compatible Playwright/Chromium. Runtime does **not** require a compiler, Python, or access to another server.

## Geometric contract and regeneration

Coordinates are metres, Y up. In a fresh build write the exact vertex order submitted by the WebGL driver. The float inputs use little endian. `bake-input.f32` is a sequence of triangles: 3 XYZ positions followed by 3 sRGB [0,1] face-reflectance components. `optics.bin`: one byte per triangle: 0 opaque, 1 thin dielectric pane (IOR 1.52), 2 two-sided foliage, 3 excluded. Optional `bake-input.f32.alpha-uv.f32`: 7 floats per tri, 3 UV pairs then layer or -1. The companion `.alpha.u8` is [width,height,layers] in uint32, then one coverage byte per texel. V=0 = first row. 128/255 coverage cutoff is used for direct, indirect, and camera/shadow queries.

    ./make.sh
    python3 test.py
    ./transport bake build/bake-input.f32 build/optics.bin day-sky.bin output/light.f32 96 4 5
    python3 pack_reference.py build output/refmaterial
    YOMI_REFERENCE_MAPS=output/refmaterial ./transport probes build/bake-input.f32 build/optics.bin day-sky.bin output/probe.f32 output/light.f32 probe-points.txt 128 64 8 5
    python3 pack_probes.py output/probe.f32 probe-points.txt served/

The uncompressed output has **six float32 values per triangle**: cosine-weighted sky irradiance/π + all diffuse bounces (RGB), unprojected solar-disc visibility (0..1), diffuse sky escape fraction, bounced-only luminance. Do not add ambient over the sky term. Current gray-card calibration integrates the directional sky [0.9948,1.3893,2.2575] plus projected sun to a neutral Y=4.04954; gain=0.246942. The same angular field drives the shader, native solve, reflections and camera.

A second `light.f32.leafback.f32` contains the same records in input order for the back side of every valid leaf. The optical model preserves separate reflection and transmission at both sides, constraining R+T to ≤1. Leaf BTDF (.024,.084,.010) is the existing authored broadleaf profile, not a species-specific measurement. Glass attenuates direct/indirect rays with angular Fresnel on both interfaces plus bulk transmission; it is not an empty hole or an opaque blocker.

The static scene uses a median-split BVH, cosine-distributed hemisphere links, 12 finite-sun visibility samples per triangle, stratified surface origins, 96 diffuse samples and four diffuse scattering orders. Work scheduling is per receiver, not a global unordered energy sum; output is independent of CPU thread count. Directional sky is a 96×48 linear SKY1 field calculated by humid_sky.py (Preetham/Shirley/Smits, turbidity 3.6, direct normal 88 klx; assumed weather, not a 2004 weather measurement); direct sun radiance/π and disc size use its exported dry 14:30 parameters. Runtime and independent path tracing use the same angular sky, without a warm global tint.

## Actual independent reference

The camera integrator builds its own stochastic transport paths; it does not read the baked light or render the GPU frame. Optional reference maps are matched to the GPU's exported positions and UVs before use.

    python3 pack_reference.py build output/refmaterial
    YOMI_REFERENCE_MAPS=output/refmaterial ./transport camera build/bake-input.f32 build/optics.bin day-sky.bin output/opening.pfm 480 270 32 4 4 -.28 1.605 14.15 -.245 1.656 13.152 66
    python3 develop.py output/opening.pfm output/opening.png --curve daylight --ev .03984

PFM is scene-linear. Example development multiplier 1.028 matches the locked view in the game's QA interface. Default interactive exposure meters 63 samples of the real linear-HDR view with a center-weighted logarithmic luminance average, and adapts over wall time. A travel through an interior is not assigned an arbitrary exposure gain. The .03984 EV is for camera comparison, not a filter. Textures in offline inspection use bilinear level 0, while GPU uses mipmapped photographic maps. Offline camera uses diffuse+GGX sunlight, stochastic glossy paths, diffuse transmission through leaves, dielectric reflection/transmission through panes; it is not meant to be pixel-identical to the interactive renderer.

## Brush and window reflections

The shader looks up local HDR captures generated from actual street surface radiance, distant sky and range, not static source photographs or a single gradient. Fourteen camera centres cover both sides of 36 metres; direction-and-range re-projection and inter-probe blending reduce sliding. This remains an approximation: the finite sky/geometry capture has finite spatial/angular resolution, does not include moving people or the viewer, and is not an unlimited planar ray trace. Glazing composites that reflected component with the lit objects rendered behind the pane. Rain, seasonal light, and alternate times should **not** reuse dry summer lighting to claim physical validation.

## Validation & limits

`test.py` runs analytical scenes for open-sky normalization, occluded solar disc, dielectric vs opaque shielding, red diffuse interreflection in shadow, deterministic multithreading and covered-vs-open alpha mask pixels. The 3D district must also be opened in a real browser; metrics or a flattering ray-traced still are not sufficient. SwiftShader, headless software and short tests do not measure the user's GPU at 1080p. Fine silhouettes, temporal aliasing, V-angle pane visibility, genuine district extent, historical appropriateness of all props, and hardware performance require their own acceptance.

Current branch adds real mirrored scene cameras for the two dominant visible window planes; probes remain for metals and other panes. The reflected cameras use the actual architecture and a physical clip plane, updating when the real eye moves by 4.5 cm or turns roughly 1.6°. Near-ground shadow derivatives are too small for the original 108 m directional atlas. Build the separate centimeter-scale sun field from the same optical mesh (do not copy a map from another tree layout):

    YOMI_REFERENCE_MAPS=output/refmaterial ./transport ground build/bake-input.f32 build/optics.bin day-sky.bin output/ground-sun.raw 512 1536 12 5
    gzip -n -c output/ground-sun.raw > served/ground-sun.bin.gz

The 12×42 m terrain atlas stores direct sun visibility **and** receiver elevation, blur is physical penumbra, not a darkened decal. It reads only on the correct tagged receiver near the measured elevation. Other geometry or geometry outside the control patch uses the directional shadow map. Aki2 had 76,937 genuine fractional cells out of 786,432; upload was ~125 KB. Time-varying people/vehicles would need a separate dynamic shadow pass on top. For dry 14:30 historical content no extra fields represent seasons, rain, night, or a tested completed neighborhood.

## Rough dielectric image-based reflection (Aki 3)

Dry asphalt and wood are **nonmetals**, not perfectly diffuse surfaces. Aki 2 calculates the GGX sun lobe for dielectrics but omits the corresponding sky/structure lobe for them. Add the independently integrated optical path without changing the camera, ambient illumination, diffuse reflectance, or direct sun:

    YOMI_REFERENCE_MAPS=output/refmaterial ./transport probes build/bake-input.f32 build/optics.bin day-sky.bin output/rough.f32 output/light.f32 glossy-points.txt 128 64 8 5
    python3 split_sum.py output/rough.f32 served/
    python3 patch_ground.py served/render.js served/render.js
    python3 patch_ibl.py served/render.js served/render.js

Source modules: `split_sum.py`, `rough-ibl.mjs`, `patch_ibl.py`, `glossy-points.txt`, `ground.inc`, `patch_ground.py`. Source optics load the runtime `rough-ibl.bin.gz`, `dc-ggx.bin.gz`, `ground-sun.bin.gz`, plus `rough-ibl.mjs`. Apply to a fresh copy after `patch_render.py` and `patch_photographic.py`, never twice. The LUT and material filtering work offline; no Monte Carlo loop or CPU readback in gameplay. Twenty-two world positions (14 by the street, 2 inside each of four modeled ground-floor interiors) capture actual reflected radiance. Offline prefilter is 96 GGX directions per texel at each of five roughnesses [0.32,0.98]; the 96×96 energy table integrates Smith masking-shadowing and Schlick Fresnel independently using 512 angular samples. The scene radiance map omits the direct solar disk (handled explicitly). The two largest window planes retain projectively correct mirrored scene cameras; polished metals still use their sharper directional probes. Captures are finite and use a diffuse approximation of the observed source surfaces; average-to-pixel rough directions do not amount to unlimited per-pixel ray tracing. Interiors not surveyed by individual radiance probes, rooftops, moving items, and outside the 36 m street strip do not have equivalent spatial accuracy. Roughness below .32 is outside this new LUT's material region.

Rail court extension: use `probe-points-court.txt` (20 outside captures reaching z=-43; probe header remains compatible), and 34 entries in `glossy-points.txt` including 6 inside the rail-court residents' rooms and tin workshop. The final two-layer ground field uses `YOMI_SUN_COURT=1` with the same `transport ground … 512 1536 12 5` command. This writes one 12×68 m atlas divided into two 512×1536 layers, preserving roughly 2.34×2.21 cm sampling within WebGL2's portable texture-dimension limits. The small pre-Aki3 diagnostic frame used the older single 12×42 m footprint and only 22 rough probes; do not present it as the rail-court test.

Aki 3b includes a closed 70.5 m walking loop beyond the former rail-court boundary. Build sharp with `probe-points-lane.txt` (29), rough with `glossy-points-lane.txt` (43, 215 rough-array layers), and ground with `YOMI_SUN_LANE=1 ./transport ground … 640 1536 12 5`. The four 640×1536 receiver layers include the original central 12×68 m (1.875 × 2.214 cm) and a second 32 × 35 m loop footprint (2.500 × 2.279 cm). This is about 7.9 MB in base-level GPU RG8 or 10.5 MB including mipmaps. The selected sharp environment still fits 32 shader centers; the rough array fits the WebGL 2 portable minimum 256 layers. Surface positions outside either measured patch use a normal depth-tested directional shadow; the data are not extended by stretching them. Native reproducible driver: `python author_court.py path/to/fresh-build path/to/output <exact SHA-256 of bake-input.f32> --lane --camera`. After regenerating, run the ordinary game and match the new endpoint eyes; success of the binary does not establish a visual pass.

Aki 4 uses `author_court.py … --district`. The 4th branch adds measured spatial captures in the cycle workshop, fruit shop, and five upper floors whose suspended slab was corrected. Use `probe-points-district.txt` (32 sharp positions), `glossy-points-district.txt` (51, 255 roughness-array layers) and `YOMI_SUN_DISTRICT=1 … ground … 640 1536 12 5`. Far-west secondary receiver extends to x−21 under the workshop's footprint. This is below WebGL 2's minimum 256-array-layer capacity, with no change to the main street's ground-texel density.
