# Yomichi 2004 R16 — district architecture production pass
Base: R15 public release `8a9887e98a7cef9c9badb17d25dbf8846ff9232e`.
User rejected R15 visual quality; this is a structural reconstruction pass, not a claim of Afterlight parity.

## Scope
- 8 surveyed close neighborhood groups: 20 separate buildings; 4 surveyed horizon blocks: 61 distinct pre-2004 constructions. All 81 now have physical wall openings, window/door construction, layered facades, roof/eave/gutter details and period-specific typologies; source model envelopes conserved. Terrain and road faces retained exact.
- 10 replacement model types for previously sparse residences, apartment blocks, ryokan, dojo, flower shop, family restaurant, manga cafe and neighborhood stores; 12 prior instances retain placement and collision.
- Seven Aki housing and mixed-use models: targeted retained-construction restoration, real four-wall Machiya shell, accurate roof UVs. Ten commercial models: targeted reconstruction and glazing repair; not all ten were completely rebuilt, Hoshino retained high-detail original geometry.
- Existing Hoshikawa kiosk gained actual side sash, real closed service door with glazed light, rear louver, structural sloped trusses/roof head and rain gutters/downpipe; original licensed raster bytes were reused. 6 original legacy signs layout/lettering were re-typeset to physical board aspect and packed into a single additional existing texture-array layer, no new shader sampler.
- 23 visual-edge houses individually reconstructed, with verified adjacent trim seams; existing roads/vegetation/positions retained. Geometry outside the original playable envelope is visual infill, not additional interactive path.
- Three legacy Kosen buildings: physical windows/roof and material corrections; 1,024 exact old static face IDs excluded from draw/caster packet creation and replaced through imported-model path. Original source scene and native light arrays retained, contact-atlas instance indices preserved. All imported contact rows compare exact ordered vertices/normals/UVs/indices.
- Clear closed pane groups verified as separated manifold boxes; standard alpha diffuse haze replaced by a per-interface Fresnel reflection/transmission approximation. Existing measured single-open thin-sheet path remains separate. This does not model true refractive displacement or rough frosted scattering.
- Moriyama painted steel retains actual scanned micro-surface, original measured source albedo means and dielectric coating. New visibility index regenerated via the same source conservative culling code, no LOD hiding.
- Geometry audit scopes are recorded in per-group receipts; no claim that no overlap anywhere in the entire historic map is possible from scoped tests alone.

## Reproduction
Use exact R15 `gh-pages` checkout as `r16-base` and source branch `main` (archived source assets, original sign PNGs under sources/signs). Source directories correspond to original working directories: source/kyoto -> r16-kyoto, source/ten-types -> architect-10, source/aki -> aki-r16, source/commerce -> commerce-r16, source/legacy -> legacy-r16/front-option, source/edges -> r16-edge-refined, source/root -> r16-root, source/lighting -> r16-mixed. Existing scan data references remain project-local. See per-group READMEs and receipts. Public exact release overlay is archived separately; its tree content is authoritative.

## Limitations
This pass corrects actual geometry/material defects; it does not certify photorealistic Afterlight reference parity. Existing full light probe/radiance/contact field remains R9-derived; direct mixed sun receiver layers are recomputed for changed geometry for day/evening. No NPCs. No user computer hardware testing. Ordinary Windows WARP test establishes D3D11 correctness only; hardware FPS depends on device.
