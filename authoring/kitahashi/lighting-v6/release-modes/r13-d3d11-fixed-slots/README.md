# R13: Windows D3D11 launch repair

Release: 842570a850d7b5eef52ce369751709b1089ffcbf; tree dca7be44800ebc50e6f7b59bd5c0f03e358717f4; baseline bb41458486f28d9dc6804dc630b1c0b0131163c7.

Windows ANGLE D3D11 WARP reproduced the actual first-frame crash in R11 and R12: X3511 with hardware PCF gradients in R11, then X3511 alone after R12 eliminated gradient sampling. GitHub Actions run 53123376338. Translated HLSL captured in run 53123607771: imported-model material programs 8 and 10, iWeights 24-candidate loop with dynamic compacted writes, data-dependent break and continue. The exact same D3D11 compiler had failed at line 859 in its dynamic pixel executable. No browser setting changes required.

Change in town-field.mjs: fixed candidate slots with generated literal indices, no dynamic local-array compaction or runtime loop unrolling. All 24 slots, same depth-aware light weights and reflection rays retained. Two parallax iterations preserved. 10,000 independent CPU cases, 53,870 nonzero and 91,369 discarded slots, max weight difference 0. No asset or geometry changes. Cache chain advanced to R13.

Windows exact-byte checkout run 53124358158 (candidate c2c68a388f323f7b926dd900c8bce43eb8abe7d4): day job 164506555538, evening job 164506555272, night job 164506555632. All passed ordinary Start, W keyboard, WebGL2 context persisted, GL error 0, no context events. Boot plus 5s interaction on CPU WARP 55.0/56.35/50.0 seconds. WARP is a Microsoft software D3D11 backend, not performance data for physical RTX3050. Direct3D11 backend and compiler were verified. Earlier night test harness failure due CRLF metadata hash (not project public files) resolved by exact byte checkout. Day-only compact alternative fb8964d3d8210e9e24cc2c1d178b3a333828ed58 passed in 38.54s but wasn't selected because all modes not verified.

18 overlay files apply on R12. All 1354 root, 413 evening, 415 night manifest files matched exact bytes locally. Canonical URL unchanged. Physical Acer test not performed.
