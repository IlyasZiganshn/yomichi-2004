# R7 day Komatsu exact physical contact supplement

Scope: target chart IDs 42 and 45, opaque source triangles 2160716 / 2160720 and the other actual triangle in chart 45. This is not a geometry/material/UV change or a display filter. Exact native capture input digest ea9afb33245f772fe9ec57d74860df0fbfdcd6fece4d4454e780b202f4c6e2a0. Original guard remains independently enforced; source optic lock, original chart layout, original chart entries and other native fields unchanged. Old SH fallback retained wherever validity is zero. Physical estimators use the authoritative native four-bounce solver, exact authored geometry, cosine hemisphere, 0.1m physical texels; same original E/pi field convention. 1024 spp per actual target center and independent sample; three disjoint validation phases, 96 off-grid receiver points per side each. All actual accepted texels are the raw native FP16 estimates, no smoothing.

Run from the project root with new output paths (nice 12, maximum two threads):
```sh
S=source-v6
Q=v6-r7-prepared-day
N=v6-r7-native-day
D=komatsu-contact-v6
nice -n 12 python "$D/prepare.py" "$S" "$Q/authored" "$N/main" "$Q/charts" "$N/contact" "$D/new-work"
nice -n 12 "$N/contact/chart-samples" ray "$N/main" "$D/new-work/primary.jobs" "$D/new-work/primary-a.raw" 1024 2 873577
nice -n 12 python "$D/refine.py" "$S" "$Q/authored" "$N/main" "$Q/charts" "$N/contact" "$D/new-work" "$D/new-combined" --threads 2
nice -n 12 python "$D/verify.py" "$S" "$Q/authored" "$N/main" "$Q/charts" "$N/contact" "$D/new-work" "$D/new-combined" transport-v6/r7-room-audit/independent-physical-report.json "$D/new-proof.json"
python "$D/build_overlay.py" CURRENT_RUNTIME CURRENT_PHYSICAL_RECEIPT "$N/contact" "$D/new-combined" "$D/new-proof.json" "$D/new-overlay"
```
Only apply the four files listed in the overlay receipt to a private runtime copy after rechecking each old SHA; retain the new physical receipt and reseal manifest. Existing physical receipt refinements are retained unchanged. A changed optical lock or source layout requires a fresh bake, not this exact R7 supplement. The ordinary scene appearance and browser behavior still need actual QA.

Actual R7 evidence: 2,372,608 primary paths, 201,728 local screen paths, 589,824 independent heldout paths. Both groups passed all three phases; final med/P90 .08650/.32479 (1600/1624) and .11886/.27936 (677/693). Combined atlas independently passes original install_contact.require; 4863 valid texels, 22 chart sides and 672 final holdouts. All 216819 non-target texels bit-exact; 24 seam checks zero. 40 target texels retain invalid/SH fallback after source-physical rejection; no arbitrary filling. Independently check previously measured actual ordinary photo receiver positions, not used for acceptance: 15/16 full alpha, med/P90 physical E/pi error 1.15172/3.00239 -> .13919/.37369. This is an irradiance comparison, not a rendered image or visual gate.
