# Acceptance register
This is a scope register, not a compliance certificate. The original 18 sections govern future work.
1. Afterlight reference: visual study only; no reuse of art, code or audio. Photorealistic parity remains open.
2. Original engine: CPU multi-bounce ray/sky transport, WebGL2 HDR raster + BRDF, shadow mapping, calibrated HDR capture. GPU model/performance and larger environments require further testing.
3. Detailed models: individually authored and editable architecture, windows, interior fixtures, scan-textured trees, bicycles, electric apparatus and rail profile. Two moving rail cars are now modelled. Pedestrians, road vehicles and cyclists remain open.
4. Physical materials: photographic CC0 maps for asphalt, concrete, earth, walls, ceramic tile, cedar and bark; original leaf/surface art. Complete film-level quality and every material class remain open.
5. Japan 2004: fictional researched August neighbourhood, analogue camera shop, ramen, raised timber house, laundry, vending and utility structures. Not a survey of an exact place.
6. Summer warmth: physical direct/sky response and natural material colour, not an orange filter. Artistic assessment remains scene-dependent.
7. Vegetation: seven detailed original street trees, seventeen individual eastern, western and crossing plantings, an additional thirteen rail-side trees, marsh grasses, and two north-side garden trees with crops, shrubs and low verge grasses; real silhouette masks with two-sided light and wind. No spring blossom pass yet.
8. Lighting: exact whole shipped geometry enters native direct/indirect illumination; verification includes numerical tests and independently sampled camera images. No claims for unbuilt areas.
9. Interiors: the photo lab, laundry and ramen shop retain their interiors, the open produce stand is reachable along the residential loop, and the player can step into the Moriyama bicycle repair shop under its real glazed rooflight. Houses have physical entries and galleries; not every home has a complete interior or accessible living space.
10. Weather and seasons: dry sunny 14:30 is implemented over the connected district. Evening, blue hour, night, overcast, rain, post-rain and spring remain open.
11. Walk: WASD/mouse and touch, run, crouch, inspection, persistence of acquired objects, FOV, fullscreen, photo export and pause. The crossing runs a full approach, warning, barrier, train and reopening cycle; motion and physical exclusion share the same state.
12. Living district: ambient wind and working local props; a two-car electric local train crosses, enters two curved portals and can be seen from the street; moving residents, cyclists and road vehicles remain open.
13. Sound: author-credited field recordings, stereo/spatial emitters, footsteps and device interactions. Never claim the owner heard them, or that shop music exists.
14. Method: 30–35m control street before world expansion. The railway now leads to an original court and an additional connected 70.51 m residential and greengrocer lane. This is real expansion and still not a complete large district.
15. Visual QA: real ordinary start, multiple natural viewpoints, dry 14:30, continuous walk, object interaction, independent C++ rendered reference. See actual test records and remaining defects.
16. Performance: compiled geometry, compact textures, spatial draw packets and offline lighting; CPU browser testimony is not hardware 1080p certification.
17. Iteration: first candidate explicitly rejected for washed road, thin canopy, unreadable sign and front edge; revisions must address the frame, not model counts.
18. Deliverables: code, source art, deterministic tools, web build, offline launcher, screenshots and measurements. This milestone is not the full aspirational goal.

Aki 4 is the connected, inhabited-looking district in daylight; a functioning passenger train, animated residents and time/weather transitions are not part of this milestone.

Aki 4b brings a rooflight which cuts through both the roof and the suspended ceiling at Moriyama, recessed occupied northern facades, and a planted vegetable garden on the walk to Komatsu. The default camera meters the actual HDR view and adapts using elapsed foreground time; the matched-camera reference intentionally locks the exposure, so it is not a proxy for normal interior visibility. The daylight solar position and scattering do not change across rooms.

Aki 5 adds the working local service, the two railway portals with separate daylight fields along the moving train, and the three-stroke pump at Moriyama. This is a dry August afternoon only. The person who plays still needs to assess visual quality, local sound and device performance.

## Kitahashi V5 source scope

The newer connected whole-street source supersedes the Aki 4/5 status notes
above where stated here. It has 128 imported/source-adapted static model types
and 633 placements, a connected Aki–Kitahashi walking district, courtyard
loop, market and rail-side north loop, fictional archival-photo story, map and
diary. A rigged walking resident Kana, a local photographer Hoshino, independently
licensed camera/CRT/workroom furnishings, operating railroad crossing and
three-stroke pump contribute local life; no generalized crowd, driving world
or independent town simulation is claimed. Seven trees were fitted to actual
terrain and architecture, including two whole-branch prunings; this is real
geometry, not downloaded photographs as flat scenery.

Four added northern buildings, three Aki shops and three residential source
models are rebuilt/adapted from licensed geometry, with actual source textural
detail and openings. Some older native buildings/objects remain, and some
building interiors are not accessible. The renderer now uses measured angular
sky and source-matched world asphalt in native transport and the runtime,
geometric-side-correct probe membership, four-bounce mixed HDR/SH/legacy
lighting, and spatial direct-solar receivers. The V5 core explicitly has no
experimental per-vertex GI contribution.

Remaining acceptance requirements: reference-level fidelity across all routes,
fine nonrepeating geometry/materials, true daytime variation and all evening,
rain and spring states, fuller resident/traffic life, user hardware and
physical mobile QA, larger connected district, and the user's assessment.
Actual in-browser and public hash reports are kept separately from source
acceptance. These notes do not certify a feature merely because its source
exists. No music is added.
