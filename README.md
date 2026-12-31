# 夜道 · Yomichi 2004
An original first-person walking game set in a fictional, quiet Japanese neighbourhood in August 2004. This repository is independent of TŌGE 2004. The old Site and private version 1.4 were not replaced. The format used is a new native lighting / WebGL pipeline; playable builds are served from the gh-pages branch.

**Play:** https://ilyasziganshn.github.io/yomichi-2004/  
**Controls:** Start, WASD and mouse, Shift to jog, C to crouch, E to inspect, P to save your actual frame, Escape to pause. Touch: left joystick and drag the right side to look. The opening menu has FOV and resolution settings. Some browsers require an explicit click to enable spatial audio. No trackers or runtime external asset requests.

## What is in the street
The first test street connects through the railway crossing to a new 70.51 m loop beside homes and a family greengrocer, not a complete simulated city. A walk passes Hoshino's film counter, a ramen counter beneath a house, a woodworker's courtyard, and a small coin laundry with a drink machine. Interior props and signs are geometry and original artwork, not projected photographs. The original seven deciduous trees are joined by seventeen distinct mature trees and garden beds along the occupied court, crossing and residential loop. Moriyama bicycle repair, recessed homes, upper galleries and open dwellings are part of the same walkable map. Some actions are contextual observations. Side channels, shop approaches, city bicycles, transformer, suspended utility cables and a narrow-gauge crossing are metrically authored. The street has local field recordings and optional object interactions; there are no mandatory quests.


## Connected Kitahashi district (licensed source-model pipeline)

The original Aki 5c remains the reproducible starting point. The previous publicly verified Kitahashi V3.1 Pages commit is `7d1da879662f7eb5f9c628fce5011b3829d22c30` ([actual ordinary browser and touch tests](qa/KITAHASHI-V3.md)). The V5 authoring source replaces 292,285 original rendered native triangles, with 128 adapted source model types and 633 placed static instances, and retains the original connected walkable Aki–Kitahashi route, train crossing, envelope story, diary, courtyard, map, fruit market and pump. Additions include licensed detailed Aki photo studio, ramen and laundry facades, three historically informed residential houses, four Northern quarter buildings (Komatsu fruit shop, Weaver household, Tada house, Moriyama cycle workshop), period film cameras, real CRT/NEC computer and archive equipment, photographer Hoshino, actual railway infrastructure and seven individually terrain-fitted trees. Original materials and models are attributed at `authoring/kitahashi/credits` and in runtime `CREDITS.txt`; some source geometries are measured surveys, others authored model kits. The fictional neighborhood is not a survey replica or claim of Afterlight rendering parity. The V5 build retains only current validated mixed-scene HDR/SH/GGX and legacy/solar physical fields. The experimental masked surface-vertex field is separate and not installed in this production recipe.

The old `python build.py` makes the verified native Aki baseline. Node.js 18 or later is also used to generate checked visibility metadata. Then install the offline cook dependency (`pip install etcpak==0.9.15`, beside `requirements.txt`) and use:

```sh
python build_kitahashi.py ./build ./district-dist ./district-authoring-work --threads 3 --seal ./district-release
python -m http.server --bind 127.0.0.1 --directory ./district-dist 8000
```

Preserve the original baseline: `assemble.py` verifies the source vertex ABI and triangle bytes. The new workflow makes a separate mixed-scene capture using the licensed calibrated photographic sky, refreshes the legacy sharp/rough and train optics, traces native and full mixed direct-solar receiver fields including the courtyard and the new northern interior captures, samples the same measured asphalt maps and physical utility-cut materials in both runtime and native transport, validates exact source-to-cooked texture checks, builds ETC2/EAC pages and independent dynamic inhabitant/interaction patches. Oversized raw merchant and residential/shop GLBs are stored losslessly compressed in deterministic verified parts under `authoring/kitahashi/source-archive`; `hydrate_assets.py` restores the exact source before a rebuild. No source asset is reduced merely to satisfy GitHub. `authoring/kitahashi/architecture-pipeline` contains pinned original asset provenance and deterministic architecture rebuild scripts; `nature-authoring` records the vegetation pipeline; `infra` records adapted municipal models, original roads and scanned surface sources. Runtime fetches local packaged assets only; no external music or services are embedded. The web distribution is separate from these editable sources. The offline ZIP can be constructed from the published manifest at the [portable download page](https://ilyasziganshn.github.io/yomichi-2004/downloads/).

The build and native metrics are **not** a claim of a particular owner's hardware FPS or visual parity. 10-minute browser gameplay and release hash evidence are separately measured; physical Safari/iPhone and Acer testing are distinct.

## V6 source revision — quiet walk / physical lighting profiles

V6 deliberately removes inhabitants for this release direction: no photographer or resident meshes, path agents, actor collision, or dialogue. Existing doors, stationary machines, train, self-service film archive and other environmental interactions remain. A restrained, legible hand-authored Japanese street-notice interface replaces the former HUD; player supports local audio files only (playlist, seek, volume and independent ambience, no upload, no bundled songs). Distance-driven visual walk sway is optional and respects reduced motion; disabling it does not change movement or collision.

The repaired district uses source-bound triangle/contact and texture-coordinate repairs, physically fitted licensed black pine, beech, understory plants and pots, and independently audited geometry and walkable routes. Exact source provenance and proofs live in `authoring/kitahashi/v6-p0-receipts`, `architecture-repair-v6`, `props-contact-v6` and `nature-v6`. No guarantee of every pixel, every device, or Afterlight parity follows from a geometry scanner. The actual current published version is recorded separately upon verified deployment.

The V6 wrapper replaces the historical V5 wrapper. Use `--mode day`, `--mode evening` or `--mode night` into fresh distinct work roots. Day preserves measured CC0 HDR environment; evening and night have separate physically modeled astronomical sky and real existing source-mesh lamp emissive transport. Only profiles whose entire native field, renderer, real browser walk and manifest gates pass should be exposed. See [sky source provenance](authoring/kitahashi/lighting-v6/SKY-SOURCES.md). Optional evening/night insect records are independently licensed field recordings with precise credits; the media player contains no protected music. No time-of-day tint or fake star overlay substitutes for a current bake.

## Rebuild
Under Python 3.10+ / C++17, install the small build dependencies in requirements.txt. Run `python build.py`. Then `python -m http.server --bind 127.0.0.1 --directory build 8000` and open http://127.0.0.1:8000/ . The portable distribution includes a Windows starter and a localhost Python launcher. Normal game files load over HTTP(S), not file://.

- `src/`: the actual browser application, optional spatial sound and interactions, shaders, optical passes installed from native sources, touch and desktop input.
- `native/`: deterministic BVH sky/solar/multibounce light solver and camera/path reference, actual alpha coverage, thin two-sided leaf and dielectric transport, local angular radiance probes and self-tests. Build calibrations are in the code and native README.
- `sources/`: editable geometry (metres, +Y up), compressed JSON; original material images, maps and signs. Included source is enough to rebuild without rediscovering a previous runtime.
- `tools/`: scene compiler, road & urban fixture model generators, native light packing, portable packaging.
- `authoring/`: editable sources for the reconstructed assets, Blender scenes, source attribution, and field-recording preparation.
- `qa/`: measurements/real screenshots with documented environment and limitations, where available. Captured frames are evidence, not game backgrounds.
- `portable/`: offline-launch helper.

## What this release does **not** certify
Photorealistic parity with Afterlight is not claimed. Performance captured on a cloud CPU renderer is not evidence of 1080p/60 on the owner's computer or phone. HDR means a linear floating-point render target where supported, not certification for an HDR display. The city-wide expansion, pedestrians, road traffic, all eight season/weather states, and full-district lighting remain separate requirements until feature and visual tests pass. No unlicensed, existing shop music is bundled. The sound recordings have independent verifiable licences (src/audio/assets/CREDITS.txt). Comparison photographs and Afterlight were used for visual study only. No reference assets are redistributed.

Editable Blender scenes are stored gzip-compressed. Unpack a .blend.gz file before opening it in Blender; all textures are packed. The scene interchange plus authoring scripts also allow independent editing and replay.

The day release adds spatial indirect light on 1,497 receiving triangles, an exposure meter running on foreground frame time, the Moriyama rooflight, two newly occupied northern facades and a productive neighbourhood garden. See [the measured daylight note](qa/AKI4B.md).

The full build now needs scipy in addition to numpy/Pillow and a C++17 compiler. The curved rail geometry, moving EMU, field recording provenance and editable contact/clearance tools are under authoring/train. Tests do not certify performance on the visitor’s device.

The two-car local service operates at the level crossing. Its moving wheelsets, illuminated signals, gates, exterior/interior glass, ambient light along the track and recorded sounds all follow the same route and time. The foot pump at Moriyama can now be worked with repeated E.

The optional WebGL multi-draw extension submits consecutive geometry in the original face order. Entire padded packets may be rejected only behind opaque geometry verified in the source mesh; mirrors keep their original projection and triangle IDs. Standard WebGL2 remains supported when the extension is absent. Four matched 416×234 views compared byte-identically; this is not a 60 FPS or device-performance claim.
