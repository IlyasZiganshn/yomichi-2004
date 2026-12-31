# Aki: three working shops

Isolated additive replacement package, **not a deployed candidate**. Three downloaded CC0 architectural models with original material maps, stitched to the measured rooms of Yomichi's original Aki street. The camera-shop variant keeps the counter, glazing at the side, darkroom, remaining native entry jambs, photographs, and workroom. Its upper facade is seated on a complete 3D room and roof, not a cutout above the old roof. Kikuya keeps its existing single-run serving counter, food, menu trigger, chairs, cook line and accessible threshold. Hinata keeps the actual room, washing machines, dryers, vending machine and resident bulletins. None of the source packs embeds recordings or reference pictures. Original sources, SHA-256, exact license, and derivations are in metadata and CREDITS.

## Use

Merge model URLs and instances in `pack/aki-front-placements.json` with the current model manifest; never replace global placement arrays. For each exact native name in `aki-front-removals.json`, remove only that old render mesh from static generation **and associated obsolete shadow occluders**, without deleting its physical world walls or interaction/region. Keep existing collider and action arrays; the append pack requires no new walk circles or shortcuts. Re-bake the real light solver. This replaces production geometry, not the frozen v3/1.4 site. Compare actual ordinary gameplay in the canonical camera angles *before deciding whether to promote*.

Source paths are the official CC0 model pages and full GLB endpoints. `metadata/native-openings.json` records 358 actual original scene object bounds (project-owned, no reference photograph). Native source layers can be inspected by the route tests. Checked doorway/peripheral coordinates are recorded, not inferred from screenshot pixels.

## Reproduce

Use the baseline Python helpers of the separately reproducible `arch-work` build (Python 3, NumPy/SciPy, Pillow). All shots and input/final tests belong in an isolated folder. Avoid running the full native-bake/browser suites simultaneously with this source cook on low-memory machines.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python rebuild.py \
   --baseline-work /absolute/path/to/rebuilt-arch-work \
   --work /absolute/path/to/new-empty-aki-build [--cache /absolute/path/to/official-glbs]
```

The optional cache only bypasses downloads. Model URLs, CC0 license, byte lengths and all content hashes are still enforced. The source GLBs have two UV sets: authored repeating material PBR is retained; the donor's unrelated private UV1 prebaked occlusion is not sampled on UV0. Physical relighting and ambient occlusion belong to the new native production district. Optional per-trim AO is never faked by reducing all exposure. Original installed characters, surface probes, signs and runtime interactions are not embedded as static photo textures.

Current source-only quantitative checks: all 84 hit-tested eye/waist/head-height paths (28 in each door) are clear, and real through-glass/unobstructed lines are independently exercised in each display. This is not an image or end-user hardware claim; integrated return/screen/collision live tests are still required.
