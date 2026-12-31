# R7 night continuous physical capture interpolation

**Problem.** The old `town-field.mjs` chose four fixed IDs from
a nearest-filtered 2m Cartesian cell. Compact weights depended on position,
but the set changed discontinuously at cell boundaries, especially at night
when a fixture illuminates one probe and not its neighbor. Actual exact QA
ground rays hit the same `district-road` physical PBR material across these
bands; current night solar E/pi is zero, so the solar atlas cannot cause it.
Old day/night native fields are untouched: this is only a runtime interpolation
correction of actual source irradiance/probe ranges and GGX captures.

**Continuous support.** In each cell with center c and half-diagonal δ,
a probe within r5(P)+m (m=.25m) of any P in the cell has center distance
≤ r5(c)+2δ+m. Before keeping it, discard only if at least five other probes
are guaranteed more than m closer over the ENTIRE cell. Squared-distance
differences are affine, so lower bound uses the exact AABB extrema:
d_i(c)^2−d_j(c)^2−sum(cell[k]*|pi[k]−pj[k]|). If this exceeds
m*(di(c)+dj(c)+2δ)+epsilon, then di(P)−dj(P)>m throughout the cell.
The candidate list provably contains every active physical probe everywhere.
True r5 is a continuous order statistic; compact C1 weight reaches 0 on
r5(P)+m. The margin is necessary: actual source contains five-plus
co-spherical nearest ties, so forcing only four with support at r5 could
make the denominator zero. The existing distance/range/hemi/visibility
rules, SH and GGX captures and no extra sampler remain.

At actual night layout, 34,980 cells have max 16 candidate IDs, median 6;
actual active sites median5/P90 6, max12 in 270,468 checked positions.
Texture 212×10×66 RGBA8UI (559,680B), same sampler. Both diffuse and specular
blend the same continuous weights. Independent numeric proof: no missing
active sites from actual 160, 100,252 shared cell-face-center ±10µm pairs;
old P99 relative jump .4012 → .00001873. Worst actual source screenshot road
edge ratio 2.0155 → 1.0000268. Actual JS upload candidate bytes identical to
independent Python rows; GLES3 full shader compile8/8,16 fragment samplers.
This is not browser visual acceptance.

## Apply only in isolated QA candidate

From yomichi root:

```bash
python night-road-v6/make_continuous_town.py EXACT_PROFILE_STAGE night-road-v6/new-overlay
# copy exact new-overlay/town-field.mjs and imports-render.mjs to isolated COPY
# of EXACT_PROFILE_STAGE, then regenerate/seal manifest; no native rebake.
# Do not overwrite day candidate until independent whole scene comparison.
```

The optional `imports-render-night-floor0.mjs` variation changes ONLY the
old .001 SH channel floor in the NIGHT profile to nonnegative clamp0.
Compare separately; it affects far-dark regions, not the physical lamp
magnitudes or cell discontinuity. Existing lamp emission units recovered
exactly (1.7e-16 max relative error), no tint or scale edit. See
`floor-and-emitter-scale-proof.json`. Use ordinary same cameras/actual
meter EV and compare bright/dark lane borders with and without this option.
Meter behavior is a separate possible cause of excessive highlight compression;
do not arbitrarily dim luminaires or hide actual shadows.

Numerical and runtime evidence:
- `continuous-grid-proof.json`, `verify_continuous_town.py`
- `runtime-grid-proof.json`, `verify_runtime_grid.mjs`
- `egl-proof.json` actual GLES3 compile/link; engine's
  `lighting-v6/export_shaders.mjs` and `lighting-v6/check_egl.py` on code-only
  copy, no browser.
- `overlay/source-receipt.json` exact generated sources and original source SHAs.

Acceptance must be the trusted ordinary R7 night gameplay matched views
05 trading alley and 06 alley reverse. No rectilinear probe grid steps, near
lamp gradients continuous with actual physical architectural shadows, no
new JS/GL errors/slowdowns. Retain original exact optical manifest untouched
and compare same-camera locked numerical EV only as diagnostic, then correct
ordinary metering independently. No night/day release based on this source
proof alone.
