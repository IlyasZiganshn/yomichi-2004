# Reproduce R8 Hoshino measured static solar patch
Run from the workspace root, on the exact R7 day physical inputs. No ordinary runtime or root source is modified. Use a fresh isolated diagnostic tree (`patch`, `patch-high`, `variants`, capture output paths must not already exist). Python 3.12, numpy, scipy, Pillow and project native C++ source. The original current continuous day input field must hash `c0d324f3ceba81b43d2e8800022d6d1ad6f66de26f49a25e223eb841202d9a13`; parent physical receipt `53d1c141cbb6a3f362cac705ebef1e858b439a389b588aeb266611cdf12a951a`; exact native input digest `ea9afb33245f772fe9ec57d74860df0fbfdcd6fece4d4454e780b202f4c6e2a0` from `v6-r7-native-day/main`. No day solar map reuse in other profiles.

```bash
P=yomichi/hoshino-r7-diagnostic
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
# 1. Reproduce reference 67-grid solar alpha and check actual original source jobs/receipt hashes.
python "$P/authoring/solar_chart.py"
# 2. Physical direct-only 257-grid and independent exact native holdout jobs.
python "$P/authoring/prepare_high_solar.py"
# 3. Compile original native physical mixed Scene direct transmission with same geometry/optics.
g++ -O3 -std=c++17 -pthread \
  -I yomichi/source-v6/native \
  -I yomichi/source-v6/authoring/kitahashi/native \
  "$P/authoring/solar_receivers.cpp" -o "$P/QA/solar-receivers"
# 66,306 grid + 2 x 3,243 holdout positions, 128 actual solar disk rays each;
# 1 worker, deterministic independent source phases.
nice -n 10 "$P/QA/solar-receivers" yomichi/v6-r7-native-day/main \
  "$P/QA/high-static-solar.jobs" "$P/QA/high-static-solar.raw" \
  128 1 66306 3243 847293 967039
# 4. Validate independent held-out solar data, append alpha-only 257 tiles, exact old atlas preservation.
python "$P/authoring/high_chart.py"
# 5. Isolated source patch and private variants (the coarse step supplies base diagnostic/compatible shader patch).
python "$P/authoring/stage_patch.py"
python "$P/authoring/stage_high_patch.py"
```

Expected: all 17 actual source witnesses zero measured static sun, 1498 genuinely sunlit fine grid samples, 9,317,376 direct rays, all-holdout MAE `0.0054942` vs original67 `0.0247657`, max source chart seam ≈`1.15e-14`. The entire previous atlas 2048×218 RGBA and its 1016 chart coordinates remain exact; high direct-only alpha tiles append rows to 2048×477 (no extra sampler). Result high field SHA `29432514ebe4b7baa1e025dc9b7a4ba3d1b009c6b0fed443291bda8482bc7388`; renderer SHA `a94b5d1bf8dd8e5b58b7ce6738b857bf2855dc6632a89245f149c32e6bbbf82f`; physical receipt SHA `94ffd91978a156aaf57a5f4c237b751d4583415885ea0407d5ea9dc4d55dc8f0`. Match the root exact source/compiler and source input SHA for bitwise reproduction. Files to integrate in R8 day: `patch-high/render.js`, `patch-high/native-static-solar.json`, `patch-high/surface-field.bin.gz`, `patch-high/lighting-profile.mjs`; chain receipt `patch-high/physical-profile-receipt.json`.

Actual already-captured matched private diagnostic evidence is retained in `QA/actual-coarse-ab-v2`, `QA/actual-high-ab`, `QA/actual-matched-final-proof.json` (SHA `625bf790dc5d855922cb0facfe3c7aa6388a4fc914ff80db2212b4b7eedd61cc`). If a later operator has exclusive browser authorization and wants to repeat, run these commands; do not claim an ordinary gameplay pass from them:

```bash
python "$P/authoring/capture_ab.py" --out "$P/QA/actual-coarse-ab-v2" --width 720 --height 480
python "$P/authoring/capture_ab.py" --physical "$P/variants/high-physical-matched-diagnostic" \
  --out "$P/QA/actual-high-ab" --width 720 --height 480 --cases physical
python "$P/authoring/compare_actual.py"
```

The actual high capture SHA is `4c61884921326d1eb16ebe0b18c981cfe2cbbb1e5c4e8156b6c3d9c445741357`. Five actual nonblack matched frames; high physical versus direct-off at all 17 original blocked wall witnesses exactly same luma, while 4862 actual pixels differ where legitimate source sunlight remains, zero >3RGB-level differences outside projected verified solar region +3px AA halo. Browser diagnostic completed and closed. The production patch does **not** disable the wall's solar light wholesale and contains no private pose/ablation flags.
