# R8→R9 Komatsu ceiling real T-junction contact continuity

Actual trusted ordinary P at 720×480 showed a pronounced diagonal on a coplanar white ceiling. Source y=2.9799998, Ng/Ns=[0,-1,0], single material MAT_PF_Final_building_white, source local triangles 13379–13384 (mixed 2160716–2160721). Existing chart 42 and 45 had accepted physical contact samples, neighbouring 43/44 still had zero validity/SH fallback. Exact previous full-edge comparison missed T-junction partial-edge splits.

No geometry/material/UV/placement or shader changes. First retrace two actual physical chart sides at 1024 spp (903 actual source grid centers), strict receiver and independent original contact gate. Then support all four original reserved chart rectangles using exact same-world-grid donors, not guessed/smoothed/cross-wall colors: accepted FP16 native samples are copied byte-for-byte into alternate chart rectangles only at the exact matching metric coordinate and normal (identical Float32 receiver wire). Every original physical center and non-target atlas texel is retained. UV and actual source chart layout unchanged. New aliases are intentionally outside individual triangle raster masks, so the original strict installer is applied to the intermediate center-only field; the final alias extension is independently verified by verify_stitch.py and bound to separate seam report, not misrepresented as original strict source texel map. Final metadata retains source chart receipt unchanged and explicit prior strict guard + seam report SHA. No texture size or sampler change.

## Reproduction (exact R7 source and R8 current input only)
From project folder with a new output tree, max two nice CPU threads:

    T=komatsu-ceiling-seam-v6
    S=source-v6
    N=v6-r7-native-day
    Q=v6-r7-prepared-day
    B=komatsu-contact-v6/combined-r7
    E=$N/contact/chart-samples
    nice -n 12 python "$T/prepare.py" "$S" "$Q/authored" "$N/main" "$Q/charts" "$B" "$E" "$T/new-work"
    nice -n 12 "$E" ray "$N/main" "$T/new-work/primary.jobs" "$T/new-work/primary-a.raw" 1024 2 945779
    nice -n 12 python "$T/refine.py" "$S" "$Q/authored" "$N/main" "$Q/charts" "$B" "$E" "$T/new-work" "$T/new-strict" --threads 2
    nice -n 12 python "$T/stitch.py" "$S" "$Q/authored" "$N/main" "$Q/charts" "$B" "$T/new-strict" "$E" "$T/new-stitched" --threads 2
    python "$T/diagnose.py" "$S" "$Q/charts" v6-r7-day-r8-pages qa-v6/r8-live-final "$T/new-witness"
    nice -n 12 "$E" visibility "$N/main" "$T/new-witness/visibility.jobs" "$T/new-witness/visibility.raw" 64 2 887911
    nice -n 12 "$E" ray "$N/main" "$T/new-witness/witness.jobs" "$T/new-witness/witness.raw" 1024 2 1349147
    nice -n 12 python "$T/verify_stitch.py" "$S" "$Q/authored" "$N/main" "$Q/charts" "$B" "$T/new-strict" "$T/new-stitched" "$T/new-witness" qa-v6/r8-komatsu-ceiling-actual-probe/proof.json "$T/new-proof.json"
    python "$T/build_overlay.py" CURRENT_R8_RUNTIME CURRENT_R8_PHYSICAL_RECEIPT "$B" "$T/new-stitched" "$T/new-proof.json" "$T/new-overlay"

Only apply four receipt-listed files to a NEW private candidate after exact old SHA verification. Current source geometry lock and every related native field remain the same. New optical lock or changed chart layout requires fresh physical bake rather than reuse.

## Actual proof
43/44 final strict independent 96×1024 heldouts per group median/P90 .07229/.21911 and .09159/.20752; 883 newly accepted real centers. Intermediate original strict installer PASS 5746 real valid texels, 24 chart sides, 864 holdouts. Exact world-grid extension: 3220 physical grid centers, 3160 valid, 2866 alias copies (duplicates, not new physical samples), four actual split/T-junction shared segments, 219 checks max old premult RGBA mismatch .9268668 → actual new numerical max 1.0158540675320182e-13 (threshold 1e-7). All 211817 non-target texels byte-identical, all 4863 R8 previously valid texels byte-identical. 614 fresh actual off-grid boundary receivers ×1024 spp: every chart strict .18 median/.45 P90 passes (42 .1243/.3761; 43 .09382/.28842;44 .10072/.24547;45 .14915/.34786). Actual trusted P witness native 83/88 physically visible; 39 real visible paired positions, median validity jump .95352→0, 79/83 full measured. QA independently attributed 152 subpixel rays to these exact source ceiling faces (chart43 full valid 0/28→24/28). Still requires ordinary actual visual acceptance and route retest. Original applied overlay and proof preserved; separate precision note explains original rounded numerical zero vs detailed exact residual. No release/browser claim from this source gate.
