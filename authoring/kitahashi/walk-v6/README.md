# Quiet walk: camera motion and people-free runtime
Applied only to a new isolated packaged runtime, after UI/lighting installers:
  python install_walk.py DIST
  node test-walk.mjs
  python live-test.py DIST QA_OUTPUT
Then regenerate SHA manifest; do not deploy until full map QA. The V5 recovery
branches preserve all original source people, not removed from user history.
The new build removes actor draws, AI, collisions and visible conversations,
preserves train/crossing, physical object actions, self-service photo archive,
and walking controls. Physical capsule and audio position remain unchanged.
The motion is distance-driven, not a time sinus while standing. Vertical
excursion ±1.8cm normal, ±2.7cm running, subtle lateral weight transfer and
pitch. No motion if stationary, collision-safe and separately disableable;
honors OS reduced motion when no explicit user setting is stored.
References consulted before coding:
- [Afterlight](https://developers.openai.com/blog/building-afterlight-with-astra):
  study real photographed scale and physical multi-bounce lighting, not cloning assets.
- [Human head stability at walking speeds](https://pubmed.ncbi.nlm.nih.gov/10442403/)
  and [head/torso stabilization](https://pubmed.ncbi.nlm.nih.gov/16489437/):
  gait-linked oscillation with stabilized gaze, not exaggerated head roll.
- [W3C motion animation accessibility](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions):
  user can disable nonessential motion.
JS numerical tests PASS; actual full-world acceptance separate.
