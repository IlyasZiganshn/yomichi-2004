# R11 ordinary-entry graphics startup and recovery

Base: exact R10 Pages commit `5b9487ae54680a5a6d286c2b97e857fbc05ffab4`,
tree `963e57946415422831937da7220ca1bcea243511`. Overlay every file in
`overlay/` onto its root or reproduced R10 output. No world, model,
texture, audio, lighting, collider, or route asset is changed.
Published commit `0d55612de1907c9bf68aa2e142c7f2d95cadd38f`,
tree `b31770b379c526a3a910a46320763e6359ebbb05`.
Root manifest SHA256 `3ea69d5df675efe9e5ccf05753763a58a1fb1b7f9d924dcc9a0ffa5ec9708a33`.

## Cause and correction
The reported error was WebGL context loss, not a missing game file.
The exact driver trigger on the user's Windows hardware is not yet observed.
R10 still loaded all selected top mips at once (up to 400.1 MiB ETC2/EAC
blocks) and submitted long synchronous shadow work before Start. R11
fixes those concrete startup risks for the ordinary URL:
- The entire 139-model scene starts with complete original lower mip chains:
  721 packed textures, 54,357,896 block bytes (51.84 MiB), 31,527,846
  compressed transfer bytes before high-detail requests. No missing surfaces.
- Near-camera textures promote to their authored higher mip levels through a
  conservative 32/64/192 MiB estimated RGBA working-set cap depending on GPU;
  high handles are installed only once complete. Farther surfaces always
  retain the coarse texture. Eviction deletes high handles; allocation failure
  preserves the base chain instead of destabilizing the renderer. One page
  request/upload job, bounded decoded page cache (16 MiB), no partial high mip
  chain sampled. ETC2/EAC and no-ETC verified fallback both use this policy.
- Shadow draw submission is chunked through nonblocking GPU fences; model and
  base texture batches drain before submitting further work; first frame
  must complete successfully before enabling Start. Default GPU preference
  rather than forcing a GPU switch. Scene HDR, shadows, lighting, mesh and
  collision logic are retained.
- Actual context restoration reconstructs all GPU resources on the same canvas
  and same URL, keeping camera and local session. If the driver never restores,
  one throttled automatic reload uses the identical URL (not a compatibility
  redirect). Repeated actual losses tighten only optional detail residency.
  Session storage blocked -> automatic reload disabled, no infinite loop.
- References: MDN WebGL best practices, WebGLSync, fenceSync; Khronos WebGL 2
  specification and HandlingContextLost.

## QA
Chromium 131/SwiftShader, real controls, context loss extension and actual
rendered frames. This is not a test on Acer or physical Safari.
- Prior candidate: ordinary day / restored same document / evening / night /
  day / never-restored startup auto reload all passed, then idle high detail
  expired before slow first frame and was correctly rejected (see
  `qa/prior-candidate-qa.log`). Fixed by refreshing priorities after first
  completed frame and tolerating slow frames. Final overlay contains that fix.
- Exact final: `qa/stream-final.json`: six 1024px ETC high chains (32.0 MiB
  estimated resident, under 64 MiB cap), W 2.678 m, actual context loss and
  restore same document and coordinates delta 0.0 m, continued W 2.184 m,
  adaptive high-cache budget 32 MiB after loss. No ETC: 642 shared fallback
  maps, 2 high chains up to 512px, W 3.324 m, no WebGL/page/HTTP/console errors.
- Unit pressure test verifies eviction, cap, and OOM fallback while preserving
  complete base textures. Exact final ordinary modes are tested separately.
- This addresses the reported startup behavior; do not infer universal
  browser/driver compatibility or claim physical Acer validation.
