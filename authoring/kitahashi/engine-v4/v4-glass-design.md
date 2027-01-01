# V4 optical pane design — not applied to V3

V3 must finish its measured HDR field and real gameplay/public gates. This is
a subsequent physical material upgrade, not a filter and not a change to the
running V3 authored geometry/optical lock.

## Visible material problem

The imported GLTF BLEND pass applies SRC_ALPHA to the entire PBR radiance,
including specular reflection. Clear glass may have low normal opacity
(0.14–0.25), so its real first-interface reflection is incorrectly weakened by
that alpha. A true dielectric pane remains reflective (~4% at each interface
for IOR 1.5) and increasingly so towards grazing incidence. Its transmission is
the physical remaining radiance, not geometric coverage. Existing legacy native
glass already uses a two-interface approximation with planar capture; preserve
that legacy path in the first upgrade.

V3 genuinely named candidate panes: green-booth/MAT_PhoneBooth_phone-booth_Glass,
arch-kyoto-gate/Recess glass, ky-capsule/Glass, arch-chuo/Y2004 glass,
ky-delivery/UCB_GLASS_CLEAN, aki-86-sedan/UCB_GLASS_CLEAN. Likely anonymous
candidates ky-vending/Material.012 and arch-flowers/Material.003 require
inspection of source geometry and texture semantics before tagging. Do not
apply to labels, headlight lenses, decal/coverage cards, MAT_ARC_RoofPanelOpal,
washi paper, foliage, bicycle cutouts, or garden water merely because of BLEND.
Water basin is a separate dielectric/volume task (IOR ~1.333).

## Explicit material ABI

Author per confirmed physical pane a glTF material extras tag:

    {"yomichiOptics":{"kind":"thinDielectric","ior":1.5,
    "normalTransmittance":0.82,"alphaSource":"absorption","geometry":"singleSheet"}}

normalTransmittance is scene-linear incoherent transmission at normal incidence.
Initial neutral value derives from the source normal total opacity (alpha .18
means T0 .82), so approved near-normal appearance remains consistent. Clamp at
the two-surface lossless physical maximum. Textured alpha can vary absorption
only if that material's actual texture semantics are verified; for cutout or
coverage keep original blend/mask. For real thick shell geometry, do not
double-count a thin slab: tag closedShell and only draw entry-facing surface,
or model actual separate interfaces. Double-sided rendering of one thin glTF
triangle sheet does not imply two geometry layers. Add source provenance and
recompute optical lock; tag changes transport, never apply just to old bake.

## Physical incoherent slab

Let c=abs(cos incident), n=IOR, ct=sqrt(1-(1-c*c)/(n*n)). Compute exact
unpolarized Fresnel F from squared S/P coefficients. Let F0 be normal incidence.
Calibrate single-pass Beer absorption A0 by stable inversion of the incoherent
infinite two-interface sum:

    D = (1-F0)^2
    A0 = clamp(2*T0/(D+sqrt(D*D+4*T0*T0*F0*F0)),0,1)
    A = pow(A0, 1/max(ct,0.001))
    R = F + ((1-F)^2 * F*A*A)/(1-F*F*A*A)
    T = ((1-F)^2 * A)/(1-F*F*A*A)

At grazing limit F→1 use R=1,T=0 explicitly. R+T<=1; remaining energy absorbed,
not re-emitted as diffuse tint. At A0=1 this is legacy lossless R=2F/(1+F).
For IOR1.5 lossless normal slab reflectance=7.69%, transmission=92.31%.
v4-glass-energy.py tests physical conservation and calibrated normal T.

## HDR compositor without scene texture, new sampler or framebuffer

For each tagged pane in existing back-to-front list, draw two passes in the
same linear HDR framebuffer, depthTest ON/depthMask OFF:
1. Transmission shader outputs T (neutral scalar phase; later RGB).
   blendFuncSeparate(ZERO,SRC_COLOR,ZERO,ONE) computes dst*=T preserving alpha.
2. Reflection shader outputs reflected radiance already multiplied by R,
   direct sun microfacet reflection plus true local environment, no fake
   diffuse glow. blendFuncSeparate(ONE,ONE,ZERO,ONE) adds reflected radiance.

Correctly composes stacked panes back-to-front with existing geometry and MSAA
per-sample coverage. No framebuffer feedback or extra scene copy texture. Use
lightweight transmission shader (only pane parameters and normal). Reflection
uses existing depth-aware GGX radiance captures and direct light; for rough but
clear glass approximate R at view angle times prefiltered Li, exact in smooth
finite sheet limit; microfacet direct light evaluates R at half-angle. Measure
any rough-glass approximation. Preserve normal mapping and specular AA.

If a material primitive contains disconnected physical panes/shells, partition
at actual pane boundaries, retain original triangles, sort each pane by true
camera-depth. Generic BLEND restores SRC_ALPHA/ONE_MINUS_SRC_ALPHA. Genuine
pane triangle count is small, but actual GPU timing required.

## Matched native physical transport

Phase 1: neutral scalar transmission (same existing direct/ground atlas
channel ABI). Suggested new material alpha code 4 distinct from legacy pane 3,
MASK1 and ordinary coverage BLEND2; MRMat already has IOR and reserved
storage. Document/version semantics rather than reinterpreting old bytes.
Visible ray query recognizes real sheet, firstOpaqueRange skips it; direct
multiplies T(c,n,T0) for each pane. Path roulette probabilities R/T/absorption:
reflect, continue through parallel thin sheet, or absorb. No unphysical diffuse.
Initial very smooth pane may use legacy specular direction; if roughness is
modeled in trace, correct microfacet PDF/throughput. Ground receiver search
skips tagged sheet but disk-shadow rays measure its T. Re-bake main captures,
old 32+51+rail compat, legacy and mixed ground under one physical lock.

Runtime four-band transparent depth atlas thresholds on actual solar incidence
opacity 1-T(cosSun,n,T0) for tagged panes, not arbitrary source alpha. Mixed
ground rays accurately integrate actual solar disk. Four bands still approximate
facade transmission; do not claim exact spectral volume shadow.

Phase 2 optional: RGB Beer absorption where explicit colored transmission
is needed; same multiply/add HDR compositor. Native transport then needs RGB
direct transmission and compatible per-channel receiver representation. Do not
fake spectral runtime tint while solver still neutral. Path roulette uses
luminance probabilities and vector throughput correction.

## True planar reflections for new straight shop windows

Register only actual confirmed coplanar transformed triangles with exact
normal and plane D; curved car and capsule panes use current depth-aware
ray-probe fallback. Merge eligible plane groups with native registry; retain
two dominant real screen-coverage candidates, same two HDR targets and
camera-specific scissor. Generalize mirror-window bounds to dot(normal,P)+d
rather than axis-only, including neighboring triangles shader might sample.
Same reflected camera/geometry, no recursive glass. Dedicated thin reflection
shader can reuse mirror samplers 8/9 (AO/emissive not needed for clear glass),
with true local probe fallback elsewhere. No pasted images.

## Acceptance

- Energy sweep and GLSL/C++ scalar optics agree, verified source tag inventory.
- Matched exposure views at real phone booth exterior/interior, Chuo shop,
  Kyoto recess and capsule; opal, washi, decals and foliage unaffected.
- Test near-normal and grazing actual movement, overlapping panes, actor/train
  reflections, indoors/outdoors. No stale images or duplicate shadow factors.
- Exact geometry/asset checks, sampler/VRAM budget, real GL errors/context
  stability, trusted input and final rendered 600s/HTTPS gates.
- Only apply with root's explicit V4 work approval after final V3 release gate.
