from pathlib import Path
import json
P=Path(__file__).resolve().parent.parent;pack=P/'pack';C=['YOMICHI 2004 | NORTHERN WORKING NEIGHBOURHOOD','Komatsu family fruit shop, Weaver household, Tada residence, Moriyama cycle repairs.','A fictional street set in August 2004. Historical construction-year attributes identify two actual municipal source subjects, not the dates at which the surveys or photographs were made. Author-created building kits are not described as building scans. No shopkeeper, site or artist endorses this adaptation.','','HISTORIC BUILDING ENVELOPES (modified)']
for f in sorted((P/'survey-meshes').glob('*.json')):
 j=json.loads(f.read_text());C+=[f"{j['year_of_construction']} / {j['subject_gml_id']} — {j['author']}",j['license']+' '+j['license_uri'],j['source'],'B3DM SHA-256: '+j['input_b3dm_sha256'],'Changes: one specific measured pre-2004 building volume isolated, rotated and refit to a native occupied parcel, with actual openings, building-specific roof joins and individual Japanese tile courses. Source aerial photography not included.','']
C+=['BUILDING PARTS, INTERIOR RECORDINGS, FURNITURE AND AUTHORED LOOM (modified)']
for f in sorted((P/'metadata').glob('*.json')):
 if f.stem in ['native-openings','pbr-source-lock']:continue
 j=json.loads(f.read_text());lic=j['license']
 if isinstance(lic,dict):
  C += [j['name']+' — '+j['author'],lic['label']+' — '+lic['url'],j['page'],'Archived original GLB: '+j['source'],'Original SHA-256: '+j['source_sha256']]
  if f.stem=='yashiki':C+=['Changes: only two genuine interior scan regions isolated (raised mats, floorboards, timber alcove). Cut to two adjoining furnished workroom bays; original mesh, normals and texture coordinates retained, textures re-encoded, locally lit. No later roof or outdoor museum grounds used.']
  if f.stem=='traditional-timber-loom':C+=['Changes: case, museum pedestal and display base removed, original wooden mechanism and cloth selected, converted from 10-mm units, rotated 76 degrees and placed on the true floor. An artist’s traditional weaving-machine replica; not claimed to be a documented Japanese artifact.']
 else:C += [j['title']+' — '+j['provider'],lic+' — '+j['license_uri'],j['page'],'Original GLB: '+j['source'],'Original SHA-256: '+j['source_sha256'],'Changes: crop/fit source architecture or place individual modelled household items. The orientation, entrance/clerestory openings and daylight lantern are site-specific; see each model’s named component provenance.']
 C+=['']
C+=['PBR CAPTURES | Independently photographed rough timber, plaster, roof finish as used below. CC0 1.0 Universal, https://polyhaven.com/license.']
ids=set()
for k in ('komatsu','moriyama','tada','weaver'):
 f=pack/('aki-'+k+'-provenance.json')
 if f.exists():
  for r in json.loads(f.read_text())['independently_measured_materials']:ids.add(r['id'])
for r in json.loads((P/'metadata/pbr-source-lock.json').read_text()):
 if r['id']in ids and r['channel']=='diff':C.append(r['id']+' / '+str(r.get('author')or ', '.join(r.get('authors',{}))or'Poly Haven')+' / '+r['page'])
C+=['','SIGN LETTERING: Original text 小松青果店 using the five glyph outlines of Noto Serif CJK JP Bold. Copyright Google LLC, typeface provided under SIL Open Font License 1.1. https://github.com/notofonts/noto-cjk — see authoring/sign/OFL-1.1.txt. The store name and mounting on the original metal signboard are a fictional local adaptation.','', 'See separately existing Kitahashi credits for the native neighborhood, story/actions, working pump, current scanned market fruit/crates and player rendering. This revision does not replace these assets or claim to have made them.']
(pack/'AKI-NORTH-CREDITS.txt').write_text('\n'.join(C)+'\n')
