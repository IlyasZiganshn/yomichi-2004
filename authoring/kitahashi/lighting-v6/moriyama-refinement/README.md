# R7 physical interior diagnostic and Moriyama field correction

Exact current DAY source capture ea9afb33245f772fe9ec57d74860df0fbfdcd6fece4d4454e780b202f4c6e2a0,
canonical a54527b526373460a9831ea0b1e4cc8842052a755ee88ed276d73863420d755e.
Actual ordinary photo camera/ray witnesses in qa-v6/r7-live-rerun report.
Source surface diagnostics and actual independent 1024spp × two phases
are in source-room-audit.json and independent-physical-report.json.
Moriyama plaster retained old faces195125/126: sparse fine GI field
causes mottling, not source albedo overlap; exact corrected chart below.
Komatsu imported ceiling chart42/45 prior validity zero: actual local SH
median0.083 vs high-spp true0.033, separate engine targeted repair.
Hoshino party wall legacy source13690/91: physical solar disk zero,
yet sawtooth difference inconsistent with baked E; renderer direct/spec
ablation needed separately, not broad re-bake. No visual claim.
 
## Exact Moriyama group10 targeted physically higher SPP
From yomichi root, use unique output dir, current R7 immutable source/fields.
Supplements actual prior YFS3 c0 predecessor is 0d8a865... (already includes
Hoshino groups1 and0); update only old IDs195125/195126 and preserve all
remaining1014 atlas chart interiors exactly.
 
```bash
K=source-v6/authoring/kitahashi
R=transport-v6/r7-room-audit
OUT=v6-r7-moriyama-refine
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONPATH="$K/lighting-v6:$K/native"
args=(v6-r7-prepared-day/authored v6-r7-native-day/main v6-r7-native-day/legacy v6-r7-native-day/fine-walls v6-r7-wall-supplement "$OUT")
python "$R/refine_moriyama.py" prepare "${args[@]}"
for ph in 'primary 827191' 'holdout-a 1409201' 'holdout-b 1627711'; do
 set -- $ph
 case "$1" in primary) jobs=primary;; *) jobs=holdout;; esac
 test "$(awk '/MemAvailable/{print $2}' /proc/meminfo)" -ge 4000000
 nice -n10 v6-r7-native-day/fine-legacy-receiver v6-r7-native-day/main "$OUT/$jobs.jobs" "$OUT/$1.raw" 1024 4 "$2"
done
python "$R/refine_moriyama.py" pack "${args[@]}"
python "$R/refine_moriyama.py" verify "${args[@]}"
```
 
Actual result accepted: 4,392,960 primary+765,952 fresh holdout paths.
Previous median .116067/P90 .403854→new .041807/.183767.
374 actual off-grid holdouts, two independent angular sequences.
Seam 3.42e-16, exact shared65 points. Other1014 atlas interiors unchanged.
Output `v6-r7-moriyama-refine/surface-field.bin.gz` SHA
c0d324f3ceba81b43d2e8800022d6d1ad6f66de26f49a25e223eb841202d9a13.
Report pack and independent verify exactly match. No geometry, material,
source texture, other source field or runtime edits. Visual acceptance
requires actual same ordinary camera and verify other interiors unchanged.
