# Optional measured August daylight v3 (not the v2 release)

The installed original analytical sky remains the fallback. New photographs are a general natural-sky proxy, not proof of weather or atmosphere on any specific date in Japan.

**Asset** Kloofendal 48d Partly Cloudy (Pure Sky), Greg Zaal (photography) / Jarod Guest (sky edits), [Poly Haven CC0-1.0](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky) ([license](https://polyhaven.com/license)). Download the explicitly unclipped 4K Radiance HDR using the [official asset manifest](https://api.polyhaven.com/files/kloofendal_48d_partly_cloudy_puresky). The source is validated against its published MD5 and the recorded SHA-256 in `build_measured.py`. HDR file is not required in the shipping site and can be acquired again by its identity and checksum.

```
python authoring/kitahashi/native/sky/build_measured.py SOURCE.hdr OUTPUT --baseline-sky V2/sky-angular.bin.gz
python authoring/kitahashi/native/sky/compare_sky.py V2/sky-angular.bin.gz OUTPUT proof.png
```

`build_measured.py` converts the original unclipped panorama to actual angular radiance. It estimates the solar center from the high-brightness disc, integrates the removed disc/point-spread core against solid angle and surface cosine, and replaces only this core using measurements in an enclosing angular annulus. Per-channel renderer calibration is constrained by matching the measured solar irradiance to the **existing** fixed 14:30 direct RGB. No white-balance slider, orange tint, bloom or grade is applied to the game. The measured sun's 47.88° altitude is adapted to the existing 49.74° through a continuous elevation remap that preserves horizon and zenith; azimuth is rotated to the existing solar vector. Source horizon is not tilted into the visible sky. A sky-only HDR is chosen to avoid modern landscape objects.

- `sky-angular.bin.gz`: 96×48, float16 little-endian RGBA, uniform azimuth × positive Y. Native C++ and previous WebGL ABI use this.
- `sky-display.bin.gz` and `sky-display.json`: 1536×768, same encoding and same radiance map before low-pass, with measured cloud shapes. Optional visual loader reads explicit dimensions. The lower hemisphere comes from world geometry; this is no full-screen scene photograph.
- `day-sky.bin`: equivalent float32 native angular radiance table.
- `sky-radiance.json`: authors, source URLs and hashes, calibrated direct RGB, map hashes/dimensions, sensor gains, sky diffuse integrals, manual 18% gray response and fixed old vs new exposure. The optional display map and its metadata are version-specific; never copy just the background into the accepted v2 game.
- `CREDITS-SKY.txt`: public source attribution and clear adaptation note.

Integration after visual gate: stage sky assets, set `daylightGain` from `manualGainNew`, recompute complete mixed HDR captures, GGX convolution and retained native receiver fields against the new sky. Solar shadow geometry/disk need not change, because direct RGB, direction and radius are unchanged. If the next build's legacy dynamic train/crossing uses earlier static probes, review or rebuild those probes too. A sky-only swatch is merely a directional optical comparison; it is not browser gameplay QA.
