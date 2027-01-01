# R12: D3D11/ANGLE pixel-shader loop fix

Base exact Pages R11 commit `0d55612de1907c9bf68aa2e142c7f2d95cadd38f`,
tree `b31770b379c526a3a910a46320763e6359ebbb05`.
Apply every file in `overlay/` to that exact combined output, including the
three manifests. No geometry, maps, native optical data, colliders, gameplay,
music/audio, or resource-budget changes. Canonical Pages R12 commit
`bb41458486f28d9dc6804dc630b1c0b0131163c7`, tree
`27ee7a679768b248b5d72c6c8ea65e595cff429a`; root manifest SHA256
`3718abd85549c4c04bd6d131a8db68756e8ddaddba8716aea453f07cf5fdeca4`.

## Specific observed failure
A user-provided Brave GPU diagnostic showed hardware-accelerated WebGL,
an active NVIDIA D3D11 ANGLE adapter, repeated FXC X3595 (implicit gradient
inside variable-iteration loop) followed by X3511 (forced loop unroll
failed), then ANGLE Context11 dynamic pixel executable compilation failure,
GL_INVALID_OPERATION and GPU-process exit on context lost. The raw private
GPU report is not copied into this public repository. No evidence of a
missing texture or network resource in this failure.

## Correction
1. No implicit texture derivatives inside divergent GLSL loops, including
   nested calls. The actual sampled fragments of R11 contained these
   in imported/natively shared solar-disk PCF and blocker search, crossing
   shadows, planar reflections, irradiance blending, and eye metering.
2. The three depth atlases remain the exact same resolution, DEPTH_COMPONENT24
   render targets and world projections. Replace comparison samplers with
   raw depth samplers and explicit bilinear 2x2 LEQUAL comparison using
   integer texelFetch. Clamped edges and normal offsets are preserved.
   The seven-step blocker search fetches its four depth values once, then
   performs the exact same binary comparisons/weights arithmetically.
   Soft disk, near/far cascade, transmission, moving train and local air
   lighting are retained. This avoids HLSL SampleCmp gradient translation.
3. Single-level scene/irradiance/roughness/reflection/rail/LUT reads use
   explicit LOD0; genuine mip-filtered material and sky maps keep their
   authored sampling (no blanket LOD reduction). No effect is disabled.

References: Khronos GLSL ES 3.00 derivative semantics; Microsoft HLSL
compiler errors X3511 and X3595; ANGLE change a0cc64cd004c73a9e29a88c5abad15fd17f86919
(shadow textureLod can translate to gradient SampleCmp). The raw integer
sampling change avoids depending on that driver-specific translation.

## Real local verification
Chromium/SwiftShader, not the actual Windows FXC driver.
- Hardware comparison fixture, 8192 sampled coordinates, 0 LSB maximum
  discrepancy, 0 GL errors; same bilinear depth visibility math.
- Generated actual day fragment sources: 67 loops, 37 transitive implicit
  derivative paths before, zero after. Evening 75 loops, 45 before, zero
  after. Night actual candidate 67 loops, zero. Source audit traverses
  function calls of each loop and records derivative sites.
- Day, evening, night boots and trusted W movement pass in exact candidate;
  all 139 models, no lost context or GL errors. Matched actual same-camera
  640x360 day and evening images have sub-0.005 mean absolute channel
  difference (0-255 scale). Raw reports and scripts accompany this overlay.
- The exact Windows/Brave RTX driver cannot be tested while the device is
  offline. User may need one full Brave restart after the prior GPU-process
  failures to restore WebGL access; no flags or browser switch are required.

Final paired regression completed: 9/9 matched poses, day/ev/night,
maximum mean absolute channel difference 0.004351 out of 255; night
37 baseline gradient-loop paths -> 0 on the full-size actual candidate.
All six ordinary baseline/candidate startup-walk tests passed, zero
unexpected page, HTTP or console errors. Public deployment exact:
40/40 changed HTTPS files plus canonical root, commit and manifest verified.
