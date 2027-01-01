# R10 graphics recovery hotfix
This is the post-combine runtime overlay for the exact R9 Pages tree
`3ece9552235f27139a017233efa38187feb65c29` (commit
`b4a828b254cc0da3515d8e27af1be4c396b8d56c`). Apply all files in
`overlay/` to its root or an exact reproducible R9 combined output.
It includes the regenerated three manifests; all world, model, texture,
audio and native optical assets are byte-identical to R9. It changes only
the graphics memory budgets, loader, context-loss recovery, and UI routing.
This is deliberately a release overlay rather than an overwrite of
differently versioned authoring fixtures and scene sources.

- Discrete identified GPU: existing up-to-2048 mip policy.
- Integrated/unknown/low-memory GPU: up-to-640 mip policy (131.7 MiB
  of actual ETC2/EAC block allocation vs 400.1 MiB at 2048 cap).
- Explicit `?gpu=compat`: up-to-384 mip policy (51.8 MiB blocks), one texture
  and model worker, capped framebuffer area, no MSAA, 1024 native shadow
  map and 2048 imported-shadow atlas, 256px legacy native color/normal maps.
  Models, geometry, collision and authored HDR light are unchanged.
- A startup context loss triggers one compatible-mode navigation; subsequent
  losses expose a real enabled retry button and do not reload in a loop.
  Once a player has started, navigation requires their retry click.
- Mode transitions retain gpu=compat; normal and compatible choices remain
  accessible in Settings. No music is shipped.
- Reference: https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices
  and https://wikis.khronos.org/webgl/HandlingContextLost .
- Ordinary Chromium 131 SwiftShader QA: normal day, actual WEBGL_lose_context
  while walking + enabled retry + walk, compatible evening/night/day,
  actual forced loss during boot + automatic compatible navigation + walk.
  6 successful actual startup checks, no unexpected page/HTTP/console errors;
  QA measured 2.135m, 1.921m, 1.720m actual ordinary W movement.
  These are local software-rendered browser tests, not Acer or iPhone proof.
- Canonical Pages R10 commit: 5b9487ae54680a5a6d286c2b97e857fbc05ffab4.
  Root manifest SHA256:
  c255573e47af19712432cafea1e053b50b6e2f5bc646469c4548b3591df18844.
