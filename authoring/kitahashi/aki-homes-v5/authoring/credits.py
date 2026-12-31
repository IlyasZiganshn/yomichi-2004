from pathlib import Path
import json
P=Path(__file__).resolve().parent.parent
c='''AKI RESIDENTIAL STREET / IMAI, NAKATANI, ARAKAWA
Two distinct historical subjects were extracted from the licensed 2025 Higashiyama survey by Kyoto City / MLIT Project PLATEAU. The years below are original construction-year attributes. This is a fictional August 2004 neighborhood, not a claim that the 2025 survey records those houses exactly as they stood in 2004. No private resident information or original ground photography ships.

Modified CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), including normalized geometry, new parcel orientation, refitted true openings, different scale/setbacks, source-based joinery, individually fitted kawara and independent surface captures:
'''
for f in sorted((P/'survey-meshes').glob('*.json')):
 j=json.loads(f.read_text());c+=f"{j['year_of_construction']} — {j['subject_gml_id']} — {j['author']}\n  {j['source']}\n  CC BY 4.0, https://www.mlit.go.jp/plateau/faq/; original B3DM SHA-256: {j['input_b3dm_sha256']}\n"
c+='\nAdditional real, externally authored 3D kits: Free Game 3D Assets. Actual full original GLBs, not renders or product tags. Modified under CC0 1.0 https://creativecommons.org/publicdomain/zero/1.0/ (https://3d.freegameui.net/en/license). No assertion that these source kits are historical photogrammetry. Read detailed source attribution and per-mesh adaptation records next to the release.\n'
for f in sorted((P/'metadata').glob('*.json')):
 if f.stem in ['native-openings','pbr-source-lock']:continue
 j=json.loads(f.read_text());c+=f"{j['title']} — {j['page']}\n  Original SHA-256: {j['source_sha256']}\n"
c+='\nIndependently scanned surfaces, CC0-1.0 (https://polyhaven.com/license):\n'
for j in json.loads((P/'metadata/pbr-source-lock.json').read_text()):
 if j['channel']=='diff' and j['id']!='rough_linen':c+=f"{j['id']} — {j.get('author') or ', '.join(j.get('authors',{})) or 'Poly Haven'} — {j['page']}\n"
c+='\nOnly the selected components ship. Individual furnishings are named in the provenance, with retained source positions/normals/UVs and offline metric-error-budget geometry selection. Meshoptimizer is MIT-licensed (authoring/vendor/meshopt-LICENSE.md). Independent native district daylight and shared renderer are required for the intended final appearance. No copyrighted music or reference image was added.\n'
(P/'pack/AKI-HOMES-CREDITS.txt').write_text(c)
