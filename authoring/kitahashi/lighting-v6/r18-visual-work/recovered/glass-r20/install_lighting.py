from pathlib import Path
import sys,json,gzip,hashlib,shutil,re
D=Path('r20-visual');mode=sys.argv[1];root=D/('' if mode=='day' else mode);m=json.load(open('r20-bake/'+mode+'-install.json'));assert m['mode']==mode
sha=lambda b:hashlib.sha256(b).hexdigest()
for path,r in m['files'].items():
 a=Path(r['source']).read_bytes();assert len(a)==r['bytes'] and sha(a)==r['sha256'];(root/path).write_bytes(a)
p=root/'imports/irradiance.json';i=json.load(open(p));j=json.load(open(root/'imports/contact-atlas.json'));assert i['inputDigest']==j['inputDigest']==m['newPhysicalInputDigest'];assert i['glassRegistrySHA256']==json.load(open(root/'imports/placements.json'))['glassRegistry']['sha256'];b=(root/'imports/district-specular.bin.gz').read_bytes();assert sha(b)==i['radiance']['sha256'];i['radiance']['rawHash']=sha(gzip.decompress(b));p.write_text(json.dumps(i,ensure_ascii=False,separators=(',',':'))+'\n')
q=root/'imports/placements.json';d=json.load(open(q));d['contactAtlas']=m['placementContactAtlasReference'];q.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n')
if mode!='night':
 c=Path('r20-bake/direct-'+mode);r=json.load(open(c/'mixed-ground-report.json'));assert r['lightingProfile']['kind']==mode and sha((c/'ground-receivers.bin.gz').read_bytes())==r['installedAtlasSHA256']
 for f in ['ground-receivers.bin.gz','mixed-ground-report.json']:shutil.copyfile(c/f,root/'imports'/f)
for f in ['render.js','imports-render.mjs','contact-atlas.mjs','town-field.mjs']:
 p=root/f;s=p.read_text()
 for a in ['ground-receivers.bin.gz','placements.json','irradiance.json','contact-atlas.mjs','town-field.mjs']:
  s=re.sub(re.escape(a)+r'\?v=[\w-]+',a+'?v=r20physical',s)
 if f=='contact-atlas.mjs':s=s.replace("+'?v=r17'","+'?v=r20physical'").replace("+'?v=r19visual'","+'?v=r20physical'")
 if f=='town-field.mjs':s=s.replace("u.searchParams.set('v','r17')","u.searchParams.set('v','r20physical')").replace("u.searchParams.set('v','r19visual')","u.searchParams.set('v','r20physical')")
 p.write_text(s)
receipt={'mode':mode,'newPhysicalInputDigest':m['newPhysicalInputDigest'],'installedIrradianceSha':sha((root/'imports/irradiance.json').read_bytes()),'rawRadianceSha':i['radiance']['rawHash'],'contactAtlasSha':sha((root/'imports/contact-atlas.json').read_bytes()),'validTexels':j['validTexels'],'originalInstallManifestSha':sha(Path('r20-bake/'+mode+'-install.json').read_bytes()),'directSunMapInstalled':mode!='night','notes':'Exact physical data; derived decoded-byte identity field only, geometry unchanged. Existing native legacy non-contact fields retained.'}
Path('r20-bake/'+mode+'-installed.json').write_text(json.dumps(receipt,indent=2));print(receipt)
