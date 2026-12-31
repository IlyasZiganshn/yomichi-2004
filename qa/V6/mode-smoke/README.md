# Ordinary mode short QA

**Do not run a browser without root's exclusive GO.** This is a source-only
plan until a real sealed mode exists. The verified static route is 23.5824 m
through Kitahashi market gate, center of open road, actual Suzuran lamp, and
alley. The lamp target is from the actual mesh's material accessor, not invented:
world emitting range y4.156–4.436 m at [29.4,26.28].

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export YOMI_TEST_CHROMIUM=/tmp/chromium
python mode-smoke-v6/ordinary_mode_smoke.py v6-runtime-day --route-only
# The exact manifest and native seal must already exist. No browser:
python mode-smoke-v6/ordinary_mode_smoke.py /path/to/sealed-night \
  --kind night --native-receipt /path/to/native-night-receipt.json \
  --expect-manifest "$(sha256sum /path/to/sealed-night/manifest.sha256.json | cut -d' ' -f1)" \
  --preflight-only
# GO only; output dir outside mode root must be new/empty:
python mode-smoke-v6/ordinary_mode_smoke.py /path/to/sealed-night /path/to/night-smoke \
  --kind night --native-receipt /path/to/native-night-receipt.json \
  --expect-manifest ACTUAL_EXPECTED_SHA
```

Set `--kind evening` for sunset. Default `--controls touch` is actual
Chromium portrait 390×844 emulation, with real pointer/touch joystick and view
swipes; seek uses native range keyboard input. This is not physical iPhone/Safari.
Optional `--controls desktop` uses trusted W/Shift/Arrow yaw and real native
mouse movement; touch is preferred because its swipe was already validated by
earlier ordinary QA. `--url` optionally supplies an exact no-query HTTPS entry
whose matching manifest and files must still agree with the local sealed root.
No diagnostic pose setter, force-clock, teleport, simulated player state, or
server writer is used.

Evidence:
- Exact native PASS + complete optical files / profile SHA / manifest SHA before
  launch and actual HTTP SHA of core modules, sky display/angular files, scene
  identity and all 47 declared audio recordings.
- 47/47 actual `decodeAudioData` promises and source buffer hashes observed;
  exact licensed Higurashi or night-insects source must be active as a native
  loop; old daytime cicada not requested; night washer inactive. No fake signal
  enters field audio. Local diagnostic WAVs are only fixed non-musical QA tones
  in temporary files, not game assets.
- Actual local user-file selection, playlist/seek/next/gain, moving while audio
  plays, pause/resume, clearing and URL revocation. No external request, actor
  assets, or uploads. No HTTP/JS/GL/lost-context failures; separately reconcile
  expected aborted revoked blob requests and the app's internal file input click.
- Six actual native P/photo captures: gate, upward north sky, distinct east sky
  (night) or west/sunset sky (evening), real lamp, alley and reverse alley. Exact
  screenshot hash, ordinary input and measured WebGL forward/pitch, player
  position, image RGB statistics and native profile date filename are recorded.
- A technical PASS does **not** prove the reference or every visible star.
  Inspect all six PNGs manually, especially night sky/stars and lit surfaces.
  `qa-draft.json` intentionally uses BROWSER_PASS_VISUAL_REVIEW_REQUIRED, not
  a release PASS for selector generation; root may produce the final QA receipt
  only following real photo review. No matched-pose diagnostic is hidden in this
  ordinary report.

Official guides consulted: [Playwright Mouse](https://playwright.dev/python/docs/api/class-mouse),
[FileChooser](https://playwright.dev/python/docs/api/class-filechooser),
[Actions](https://playwright.dev/python/docs/input), [MDN decodeAudioData](https://developer.mozilla.org/en-US/docs/Web/API/BaseAudioContext/decodeAudioData).
