# Exact R7 ordinary rerun
The first ordinary R7 run was stopped at 309.66 strictly credited foreground seconds due a QA-only route planning omission (not completed). It exercised actual player, media, camera controls, rail gate/crossing, 8 public goals and 6 trusted E reads. The real game stopped at its visible rail flank fence correctly. Corrected planner reads the actual runtime crossing.js permanent fence/cabinet rectangles in addition to world solids. All 74 public goals unchanged and 16 action approaches statically connected; only Kosen read eye now on the accessible side.

Use the exact sealed final day runtime with SHA-256 manifest `391b2130740a0ca50b04847c6ee7bade486161ca96c50e562afb2983a1312bf2`. Run (from source checkout with Python Playwright/NumPy/SciPy/Pillow):

```bash
python qa/V6/v6_field_walk.py PATH_TO_SEALED_DAY OUTPUT_DIR qa/V6/r7-visual/route-with-permanent-crossing-colliders.json --expect-manifest 391b2130740a0ca50b04847c6ee7bade486161ca96c50e562afb2983a1312bf2 --seconds 600 --w 480 --h 320 --mode both --browser /path/to/chromium
```

Optional `--visibility PATH_TO_EXACT_R7_STATIC_VISIBILITY_JSON` binds the source ray receipt to exact runtime topology. The cloud headless absolute mouse pointer lock recentered in synthetic automation and did not verify real hardware; native actual trusted pen drag through the game's unlocked pointermove after ordinary M/Esc passed the actual .28/-.10/.055-radian calibration. Keyboard W/E/P and actual ordinary UI focus separately passed. No direct player writes, hidden time, or visual parity claim.
