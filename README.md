# 夜道 · Yomichi 2004
An original first-person walking game set in a fictional, quiet Japanese neighbourhood in August 2004. This repository is independent of TŌGE 2004. The old Site and private version 1.4 were not replaced. The format used is a new native lighting / WebGL pipeline; playable builds are served from the gh-pages branch.

**Play:** https://ilyasziganshn.github.io/yomichi-2004/  
**Controls:** Start, WASD and mouse, Shift to jog, C to crouch, E to inspect, P to save your actual frame, Escape to pause. Touch: left joystick and drag the right side to look. The opening menu has FOV and resolution settings. Some browsers require an explicit click to enable spatial audio. No trackers or runtime external asset requests.

## What is in the street
The first test street connects through the railway crossing to a new 70.51 m loop beside homes and a family greengrocer, not a complete simulated city. A walk passes Hoshino's film counter, a ramen counter beneath a house, a woodworker's courtyard, and a small coin laundry with a drink machine. Interior props and signs are geometry and original artwork, not projected photographs. The original seven deciduous trees are joined by seventeen distinct mature trees and garden beds along the occupied court, crossing and residential loop. Moriyama bicycle repair, recessed homes, upper galleries and open dwellings are part of the same walkable map. Some actions are contextual observations. Side channels, shop approaches, city bicycles, transformer, suspended utility cables and a narrow-gauge crossing are metrically authored. The street has local field recordings and optional object interactions; there are no mandatory quests.


## Connected Kitahashi district (licensed source-model pipeline)

The original Aki 5c remains the reproducible starting point; the accepted previous Kitahashi V2 Pages commit is `5f12d3a46e83d85e1f3d0384d36264be1a898fe5` (see [its actual ordinary browser tests](qa/KITAHASHI-V2.md)). The playable branch now includes a connected shopping street, original merchant-room access, a green phone booth, paper-envelope story and optional district diary (J), alongside the railway crossing, fruit market and bicycle repair. Numerous original Aki fixtures remain; 101 adapted model types and 569 static placements incorporate independently licensed building, botanical, street-prop and public-infrastructure models, plus an independently licensed rigged walking resident and a functioning rotary capsule machine. The district refinement adds a genuine two-exit 36.55 m courtyard path, independent fruit scans and two city bicycles, a restored merchant receiving room, improved near-gate masonry and joinery, and a background of 61 additional verified pre-2004 surveyed buildings. See `authoring/kitahashi/credits` and runtime `CREDITS.txt` for individual source links, licenses and modifications. A fictional Japanese neighborhood in August 2004, not a historical survey replica. The visual benchmark is Afterlight; equivalence with that benchmark is not claimed.

The old `python build.py` makes the verified native Aki baseline. Node.js 18 or later is also used to generate checked visibility metadata. Then install the offline cook dependency (`pip install etcpak==0.9.15`, beside `requirements.txt`) and use:

```sh
python build_kitahashi.py ./build ./district-dist ./district-authoring-work --threads 3 --seal ./district-release
python -m http.server --bind 127.0.0.1 --directory ./district-dist 8000
```

Preserve the original baseline: `assemble.py` verifies the source vertex ABI and triangle bytes. The new workflow makes a separate mixed-scene capture using the licensed calibrated photographic sky, refreshes the legacy sharp/rough and train optics, traces native and full mixed direct-solar receiver fields including the courtyard, validates exact source-to-cooked texture checks, builds ETC2/EAC pages and independent dynamic inhabitant/interaction patches. HUD actions on touch use the actual primary pointer release when a browser suppresses compatibility clicks after a camera swipe; native mouse/keyboard clicks remain supported. The oversized raw merchant GLB is stored losslessly compressed with both hashes under `authoring/kitahashi/source-archive`; `hydrate_assets.py` restores the exact source before a rebuild. No source asset is reduced merely to satisfy GitHub. `authoring/kitahashi/architecture-pipeline` contains pinned original asset provenance and deterministic architecture rebuild scripts; `nature-authoring` records the vegetation pipeline; `infra` records adapted municipal models, original roads and scanned surface sources. Runtime fetches local packaged assets only; no external music or services are embedded. The web distribution is separate from these editable sources. The offline ZIP can be constructed from the published manifest at the [portable download page](https://ilyasziganshn.github.io/yomichi-2004/downloads/).

The build and native metrics are **not** a claim of a particular owner's hardware FPS or visual parity. 10-minute browser gameplay and release hash evidence are separately measured; physical Safari/iPhone and Acer testing are distinct.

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
