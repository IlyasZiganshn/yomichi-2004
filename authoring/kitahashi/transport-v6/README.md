# Yomichi V6 source-matched physical transport

Isolated source overlay; V5 untouched. The authoritative source is overlay/,
apply_overlay.py, prepare_v6.py, prepare_mode.py, bake_v6.sh, validate_sky.py.
Generated test-source, tagged-preflight-raw, and preview assets are scratch
evidence only, not shipping source or visual acceptance.

Primary documentation reviewed:
- [Afterlight lighting/HDR technical note](https://developers.openai.com/blog/building-afterlight-with-astra):
  static daylight and multiple indirect bounces precomputed; dynamic shadows and
  direct light separate; fixed exposure for visual comparisons.
- [Google Filament PBR](https://google.github.io/filament/main/filament.html):
  linear lighting, cosine-convolved irradiance, GGX/Smith and prefiltered IBL.
- [Khronos glTF 2.0](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html):
  metric node transforms, separate source vertex coordinates, sRGB color and
  linear roughness/metal/normal/coverage. BLEND is not inherently a dielectric.
- [Poly Haven measured pure-sky HDRI](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky):
  existing CC0 photographic day source; source-matched solid-angle angular
  and display sky, separate finite calibrated sun disk. Real astronomical night
  requires its own profile and separately baked fields.

## Reproducible lifecycle (root GO only)
    python transport-v6/apply_overlay.py v5-source source-v6 --check-only
    python transport-v6/apply_overlay.py v5-source source-v6

Assemble actual complete raw geometry from final source asset modifications;
then, with the original final source assets matched byte-for-byte:

    python transport-v6/prepare_v6.py source-v6 RAW source-v6/authoring/kitahashi/assets lighting-v6/day PREPARED_DAY

This derives nonoverlapping actual P0 interior charts after exact source-only
P1 tags (4 Hoshino and 48 Kyoto gate open panes only). Original RAW and K/assets
are untouched. The raw ordered triangle attribute stream is re-read from
derived GLBs and verified byte-identical. Custom chart UV only, no modified
original geometry positions/material/texture graph. PREPARED_DAY/optical-assets
mirrors exact final per-model GLBs, not the old source names. Use this mirror
for both cook-preflight and seal_engine --assets-dir. Source archive includes
original source + derivation code + asset-chain.json + glass/chart receipts.

    THREADS=4 bash transport-v6/bake_v6.sh source-v6 PREPARED_DAY/authored NATIVE_DAY PREPARED_DAY/charts

Fresh profile-bound full mixed SH/GGX, all retained legacy surfaces and backs,
all old sharp/rough/rail, all legacy and mixed solar visibility. No cached
daylight solar samples retained in V6 even at matching solar orientation.
Contact atlas actual >=64 spp, independent local mask + 3x192 spp holdouts,
strict unchanged .18/.45 and >=12 per accepted chart-side, seam proof.
Failed/masked area exact indirect SH fallback. No double AO/direct/spec.

Engine core install on a separate cooked stage using --authored-dist.
Then independent contact installer:

    python source-v6/authoring/kitahashi/contact-atlas/install_contact.py PREPARED_DAY/authored NATIVE_DAY/main PREPARED_DAY/charts NATIVE_DAY/contact COOKED_STAGE
    # add --install only to an approved staging copy after check succeeds

For evening/night, same derived static geometry and charts, new complete
physical sky/profile and separate native outputs:

    python transport-v6/prepare_mode.py source-v6 PREPARED_DAY lighting-v6/evening AUTHORED_EVENING
    THREADS=4 bash transport-v6/bake_v6.sh source-v6 AUTHORED_EVENING NATIVE_EVENING PREPARED_DAY/charts

Night same command using lighting-v6/night and new paths. No reuse of the
previous native field. All images, light/profile parameters and geometry
enter lock/input digest. Native profile YLP1 is LE [u32 0x31504c59,u32 version1,
f32 dir3, E/pi3, solar radius, common radianceScale] (40B). Emissive and unlit
radiance scaled identically; angular sky and sun already scaled by source
profile. Engine runtime consumes exact mode/physical scale. No HDR image or
synthetic fog presented as evidence of playable acceptance.

## Budget
Actual 2,461,694-face source preflight after tags/charts: 125 charts and 37,942
unique physical texel sides; 512×204×2 RGBA16F atlas 1.59 MiB; 884.94 MiB
conservative native upper allocation, 785.2 MiB scratch. 3.5M native cap only
for mixed path tracing, historic linked-radiosity remains 2.5M. Exact
sidecar sizes and reserved geometry allocation <=1536 MiB. Sequential
>=3GiB free RAM startup per phase, root monitors >2GiB. Mechanical 3M/3.5M
benchmark source provided; actual high-count test only after root GO.

## Optional actual evening/night mesh luminaires
Do not modify the frozen day source. Copy its complete source tree into a
separate mode-source copy; then use apply_nee_overlay.py DAY_SOURCE MODE_SOURCE.
This is a separate, tested source patch. Per-mode lighting-profile.json defines
emissiveOverrides keyed exact model/material, canonical original material SHA,
original emission factor/strength, physical linear emission RGB, actual source
area per placed instance, and documented lumens/CCT. No extra point fills and
no geometry changes. Native pack must consume each override exactly once and
compare actual world-transformed emitter triangle areas against the source audit.

    python transport-v6/apply_nee_overlay.py source-v6 source-v6-lit
    python transport-v6/prepare_mode.py source-v6-lit PREPARED_DAY lighting-v6/evening AUTHORED_EVENING
    THREADS=4 bash transport-v6/bake_v6.sh source-v6-lit AUTHORED_EVENING NATIVE_EVENING PREPARED_DAY/charts

Use independently generated night profile for night. The recipe rejects a
nonempty emitter override until NEE source module exists. Native importance
samples actual emissive triangle surfaces using bounded locality/global
power proposals; exact area-to-solid-angle PDF, mask/coverage and thin
dielectric transmission, complementary power-heuristic MIS between
light-directed and BSDF-directed emitter hits. Receiver-domain E/pi uses its
own actual emitter NEE with cosine-ray MIS. No duplicate local-light
contribution added in runtime. Source-only unit proof:
tests/emitter-mis-proof.log (65,536 actual samples each): analytic
triangle E/pi relative error .0167%, through actual absorbing sheet .0395%.
This numerical proof is not a substitute for actual mixed-town bake and
ordinary evening/night browser acceptance.

Capacity mechanical benchmark (root-authorized actual run):
3.0M faces, 1,048,575 nodes, 65,536 deterministic hit/miss queries,
559.69 MiB peak RSS; 3.5M faces, 1,757,119 nodes, 65,536 queries,
673.21 MiB peak RSS; both all ordinals exact, old 2.5M guard remains.
3,500,001 wire rejected before allocation. Actual unchanged V5 optical
oracle: 160 sites' scout and 3×64×32×16 HDR/depth raw outputs byte-identical
old/new on the exact original 2,461,694-face data. Logs in capacity-proof/,
not synthetic full-town imagery or a claim of V6 visual parity.
