# R16-b exact-source imported district GI, specular, contact charts
This is an offline source bundle. It never changes its input site. Source site is the frozen R16-b root (day at root, evening/night subdirectories), and must retain the prior accepted R15 contact atlas files and placements pointers for the reconstruction of the old-approved receiver mask. Its runtime geometry/moving-face selection, model transforms, material maps, sun/sky profile, edge geometry, measured road shader contract, and legacy mask are verified against the actual files. Source digests are not reassigned from earlier captures.

## Reproduce
Requirements: Linux, Python 3 with numpy, scipy, Pillow; g++ C++17, pthread. Roughly 1.1 GiB modeled resident per native process, plus Python/image processing and OS; do not run more than two large native jobs concurrently on the 10-GiB host. 618 MiB intermediates/profile, plus a few MiB for final outputs.

From this directory:
```sh
g++ -O3 -std=c++17 -pthread src/authoring/kitahashi/native/district_probes.cpp -o district-probes
g++ -O3 -std=c++17 -pthread src/authoring/kitahashi/contact-atlas/chart_samples.cpp -o chart-samples
export OPENBLAS_NUM_THREADS=1
python -u production.py /path/to/r16-b day /path/to/gi-day --threads 4
python -u contact_rebake.py /path/to/r16-b day /path/to/gi-day /path/to/contact-day --threads 3 --spp 128
python install_manifest.py /path/to/r16-b day /path/to/gi-day /path/to/contact-day /path/to/day-install-manifest.json
# Repeat with evening or night, retaining day-validated identical 160 sites:
python -u production.py /path/to/r16-b evening /path/to/gi-evening --threads 4 --points-reference /path/to/gi-day/points-receipt.json
python -u contact_rebake.py /path/to/r16-b evening /path/to/gi-evening /path/to/contact-evening --threads 3 --spp 128
python install_manifest.py /path/to/r16-b evening /path/to/gi-evening /path/to/contact-evening /path/to/evening-install-manifest.json
```
For the supplied verified captures, use `production.py ... --use-verified-capture` to skip material packing. Capture raw files are offline only, never part of browser shipping files. Deterministic sampling is based on original transport seed scheme and exact sources, but compiler/architecture floating point results may differ slightly; compare actual hashes and quality receipts, don't assign prior hashes. Exact original compiler invocation archived separately if available.

The installer manifest verifies the frozen geometry, exact probe/contact source digest, row bindings and binary integrity. Copy only its four listed files, update the derived `placements.contactAtlas.sha256`, regenerate existing release manifests; require ordinary game boot and matched fixed/adaptive-exposure route shots. No validation bypass is required or allowed. The separate physical direct-sun receiver maps are unaffected.

## Fidelity scope
Uses 160 real spatial sites, 64×32 directional bins/site, 64 paths/bin, four surface bounces, NEE/MIS and 128 GGX samples per filtered bin, original Lambert SH9 projection, explicit direct solar disk excluded from reflected environment. Original contact UV rows remain exact. New contact irradiance only reconstructs old-approved chart texel centers; actual visibility, primary 128spp, independent 192spp local + three holdout stages, same median ≤.18/P90 ≤.45/12-witness thresholds and seam guard. Invalid or unrepresented cells use zero alpha and new physical SH fallback. Non-contact legacy runtime geometry fields (e.g. light.bin.gz) remain prior data; this is not a whole-surface comprehensive Afterlight lightmap rebuild.

Reference: official OpenAI Afterlight engineering account, https://developers.openai.com/blog/building-afterlight-with-astra — baked diffuse transport, view-dependent filtered reflections and separate runtime direct light. Do not present the Yomichi probe approach as equivalent to its 768-spp per-surface lightmaps.
