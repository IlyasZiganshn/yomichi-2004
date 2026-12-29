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
    python3 develop.py output/opening.pfm output/opening.png --ev .03984

PFM is scene-linear. Example development multiplier 1.028 matches the locked view in the game's QA interface. Default interactive exposure meters 63 samples of the real linear-HDR view with a center-weighted logarithmic luminance average, and adapts over wall time. A travel through an interior is not assigned an arbitrary exposure gain. The .03984 EV is for camera comparison, not a filter. Textures in offline inspection use bilinear level 0, while GPU uses mipmapped photographic maps. Offline camera uses diffuse+GGX sunlight, stochastic glossy paths, diffuse transmission through leaves, dielectric reflection/transmission through panes; it is not meant to be pixel-identical to the interactive renderer.

## Brush and window reflections

The shader looks up local HDR captures generated from actual street surface radiance, distant sky and range, not static source photographs or a single gradient. Fourteen camera centres cover both sides of 36 metres; direction-and-range re-projection and inter-probe blending reduce sliding. This remains an approximation: the finite sky/geometry capture has finite spatial/angular resolution, does not include moving people or the viewer, and is not an unlimited planar ray trace. Glazing composites that reflected component with the lit objects rendered behind the pane. Rain, seasonal light, and alternate times should **not** reuse dry summer lighting to claim physical validation.

## Validation & limits

`test.py` runs analytical scenes for open-sky normalization, occluded solar disc, dielectric vs opaque shielding, red diffuse interreflection in shadow, deterministic multithreading and covered-vs-open alpha mask pixels. The 3D district must also be opened in a real browser; metrics or a flattering ray-traced still are not sufficient. SwiftShader, headless software and short tests do not measure the user's GPU at 1080p. Fine silhouettes, temporal aliasing, V-angle pane visibility, genuine district extent, historical appropriateness of all props, and hardware performance require their own acceptance.
