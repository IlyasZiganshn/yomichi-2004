# R7 evening finite clear-air transport correction

Actual ordinary evening photos at the west horizon and reverse of the trading alley showed a broad orange veil over shaded pavement, booth and buildings. The former shader used `mix(surface, ySky(viewDirection), 1-exp(-distance*.00085))` on every surface. That is the wrong source term: the same scene sky texture is already an integrated long atmospheric path, not the local volumetric source, and the old mixing parameter implies ~4.6 km extinction visibility independent of the authored clear atmosphere.

The exact current source profile is evening 2004-08-16 18:20 JST, solar elevation 4.2398°, E_direct/π RGB [2.06089577, .87879990, .17712873]. The source `lighting-v6/sky_profiles.py` uses BR [.005802,.013558,.0331], Mie scattering .003996, Mie extinction .00444 km^-1, Rayleigh scale height 8km, aerosol scale height 1.2km, HG g=.8. Local correction reuses these coefficients in meters (same profile sky source); at ground, extinction RGB [1.0242e-5,1.7998e-5,3.754e-5]/m. Ground ozone density is zero in source model. Assumed near-ground height same source sea-level atmosphere.

For the finite camera-to-surface segment, preserve physical surface radiance times Beer transmittance and add the local direct-solar single-scattering source, Rayleigh/HG angular phase, using three equal subsegments with analytically exact attenuation in each constant segment and existing actual static legacy + imported shadow-depth maps sampled at midpoints, including thin bands where available. When all three volume samples are solar-occluded, local single-scatter term is zero. Entirely clear constant visibility telescopes exactly to the homogeneous closed-form integral. Source atmosphere is single scatter; adding arbitrary diffuse local air emission/scatter would be a different model. This is a finite static depth-map approximation, not full native per-fragment volumetric ray tracing, not dynamic moving-caster fog and not an outdoor visibility measurement for a real town. No global orange tint, sky dimming, changed camera exposure, geometry, surface light, materials, native bake or star field. The actual open-sky/sun shader remains unchanged.

Primary physics:
- [PBRT v4 equation of transfer](https://www.pbr-book.org/4ed/Light_Transport_II_Volume_Rendering/The_Equation_of_Transfer).
- [Bruneton reference atmospheric scattering functions](https://ebruneton.github.io/precomputed_atmospheric_scattering/atmosphere/functions.glsl).
- [Bruneton and Neyret atmospheric scattering and terrain shadow/shafts, EG 2008](https://diglib.eg.org/items/0af15b7c-795a-4cca-97d3-4cc9b99126e4).

## Reproduction (exact isolated phase)
```sh
python evening-aerial-v6/build_overlay.py v6-r7-runtime-evening lighting-v6/sky_profiles.py NEW_OVERLAY
# Existing runtime/source not modified. Verify all oldFiles and requiredUnchanged
# in NEW_OVERLAY/overlay-receipt.json before applying four newFiles to private copy.
nice -n 12 python evening-aerial-v6/witness.py v6-mode-source v6-r7-runtime-evening v6-r7-native-evening/main qa-v6 NEW_WITNESS
```
Compile all shader variants in an isolated JS-only copy with `lighting-v6/export_shaders.mjs`, additionally `evening-aerial-v6/export_moving.mjs`, then `lighting-v6/check_egl.py` with one Mesa GLES CPU thread. Actual proof in egl-proof-r7.json: 9 programs PASS, static/native/imported at most 15 active fragment samplers, moving 8; no new sampler. Source must be rebased if the exact inputs change; never overwrite a later unrelated renderer change.

## Actual R7 geometry witness
Native source `aerial_probe.cpp`, actual ordinary camera pose default FOV66, 144 camera rays, 132 opaque hits, 12 sky rays. All source geometry and transmission from the exact evening optical lock. Independent 48-position finite-disk reference, 16 true solar visibility rays per position. At west horizon 60/60 opaque paths fully occluded, median original local inserted angular-LOD0 sky luma .015398, physical actual local scatter 0; median all-lit physical bound .0002886. At reverse alley 70/72 opaque paths fully occluded, original .010548 vs physical median0; all-lit .00019465. Three-center actual static visibility vs 48×16 reference max local-scatter absolute luma error .0003465 on alley, 0 west. Actual GPU visibility approximation still needs same-camera ordinary visual QA, and these are estimates of injected linear air radiance, not screenshot reconstruction. No claim all orange hues disappear: actual source sunlight/lamps remain warm and visible clear sky/sun remains physically luminous. Reseal manifest and real gameplay after matched scene A/B.
