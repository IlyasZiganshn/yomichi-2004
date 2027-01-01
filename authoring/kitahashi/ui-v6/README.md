# Ёмити 2004 — walk interface and private pocket player
Independent V6-era runtime overlay; this is not a new scene, asset set or published build.

## Design rationale / researched references
The UI is original HTML/CSS/SVG, not a copied website, Sony device shell or generated visual concept. The shared look is simple paper, ink, thin dividing rules and a compact monochrome display with discrete transport controls. This follows actual portable-music interaction patterns available in Japan in August 2004:
- Apple's **iPod Click Wheel User's Guide**, pp. 15–18 ([official manual](https://cdsassets.apple.com/live/6GJYWVAV/user/ma520_ipod_click_wheel_userguide.pdf#page=15)), explains track lists, Now Playing, pause, previous/next, scrub and distinct volume.
- Sony's **2004 Japanese Network Walkman announcement** ([official press release](https://www.sony.jp/CorporateCruise/Press/200409/09-0929/)) says the earlier NW-HD1 used a green LCD backlight; the successor retained the mode/front direction-key selection model from NW-HD1. [Sony product timeline](https://www.sony.com/ja/pressroom/pict_data/p_audio.html) records the NW-HD1 launch July 10, 2004. Sony's [NW-HD1 manual listing](https://www.sony.com/electronics/support/product/nw-hd1/manuals) records the June 30, 2004 manual. The official 2004 PDF itself returned HTTP 403 in this environment; do not claim the actual Sony manual pages were checked.
- [W3C WCAG 2.2 keyboard guidance](https://www.w3.org/WAI/WCAG22/Understanding/keyboard), [WCAG 2.2 criteria](https://www.w3.org/TR/WCAG22/): native button/range/checkbox/file-selection controls, visible focus, meaningful names, Escape, no timing-specific keyboard input, target sizes >=44 CSS px on walk controls and no automatic soundtrack.
- [WHATWG HTML media](https://html.spec.whatwg.org/multipage/media.html), [MDN cross-browser audio](https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Audio_and_video_delivery/Cross-browser_audio_basics), [createObjectURL](https://developer.mozilla.org/en-US/docs/Web/API/URL/createObjectURL_static), [createMediaElementSource](https://developer.mozilla.org/en-US/docs/Web/API/AudioContext/createMediaElementSource), [GainNode](https://developer.mozilla.org/en-US/docs/Web/API/GainNode): native duration, seek, play/pause events and private file object URLs; separate Web Audio gain branch for music, because HTMLMediaElement.volume is not reliably settable on every mobile UA.

### UX
- Entry/pause paper panel with a free-walk intro, Start/Continue, accessible controls, settings, audio levels, sources and (once begun) direct map/journal.
- Clear, discrete HUD (five native 45 px buttons: player, diary/map, camera, fullscreen, pause); date in the corner, interaction shown only near an actual object. No minimap, generic status cards, unnecessary on-screen gauges, external fonts or animation.
- Keyboard: W/A/S/D, arrows, Shift, C, E, P kept; J journal, M map, L music, Esc close/pause. Touch joystick and taps preserve existing touch shim; separate portrait/landscape/safe-area rules.
- Settings retain existing FOV, sensitivity, entry, quality, street audio; new atmosphere volume and music volume are independent; #headbob belongs to the separate walk comfort installer.
- Player starts empty. Local input picks one or multiple audio files. Add, select/play, pause, previous/next, seek, repeat, remove, clear. File names shown with textContent, no remote track lists. Files are in memory for the browser session only. Every active File is opened with one blob: URL, revoked on switch/remove/clear/dispose. No URL is sent through fetch or persisted; only numeric volume preferences go to yomichi.walk.audio.v1. Game audio stays on its existing master bus; player gain is separate, including when street sound is disabled.
- The player is a modal for controls, not for logic: physical walking/look input is suppressed while open; the music and environmental simulation can continue. Game pause/blur stops music and resumes only previously playing music on explicit Continue. Explicit manual pause never causes implicit autoplay. Native picker blur is exempt while selecting files.
- Existing map, story objects, saved journal/inventory, photo download, touch controls and source credits remain available. NPC removal and head-bob are separately authored by the walk installer.

## Integration (full playable clone only, before seal)

    python ui-v6/install_ui.py <isolated-playable> --check
    python ui-v6/install_ui.py <isolated-playable>
    python walk-v6/install_walk.py <isolated-playable>
    # Recreate the deployment manifest after all runtime and content changes.

The UI installer checks every existing anchor before writing, edits only main.js, audio/game-audio.js, touch-hud.mjs, and copies index.html, style.css, kitahashi.css, pocket-player.mjs. It leaves all geometry, material/optical/render fields, sounds, world data and actor binaries unchanged. The walk installer then independently removes actor runtime/assets and installs optional head-bob/quiet-object text. Tested order is UI then walk; never apply to the frozen V5 originals. The local joint-fixture is a read-through test clone: editable runtime files physically copied, immutable assets linked. The fixture must never be published or treated as source. Do not bring fixture dirs, screenshots or synthetic test audio into the game.
 
## Tests

    node ui-v6/proof-player.mjs
    YOMI_TEST_CHROMIUM=/tmp/chromium python ui-v6/live-test.py <playable-clone> <proof-output>

The actual browser test opens the ordinary entrypoint, exercises native desktop and portrait Chromium touch file pickers with quiet non-musical diagnostic WAVs only, actual HTMLMediaElement.currentTime, Web Audio gain, normal walking, actual keyboard seek, map/journal and photo, pause and continue. It verifies network requests, trusted events, source URL revocation, and WebGL errors. No browser device test alone establishes physical iPhone/Safari compatibility or actual headphones listening. UI proof screenshots reflect current V5 geometry, not the V6 geometry freeze.

