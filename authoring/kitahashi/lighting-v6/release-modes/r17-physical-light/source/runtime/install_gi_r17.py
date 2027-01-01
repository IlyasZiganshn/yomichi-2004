from pathlib import Path
import sys,json,gzip,hashlib,shutil
D=Path(sys.argv[1]);manifest=Path(sys.argv[2]);m=json.load(open(manifest));mode=m['mode'];root=D/('' if mode=='day' else mode)
sha=lambda b:hashlib.sha256(b).hexdigest()
for path,r in m['files'].items():
 a=Path(r['source']).read_bytes();assert len(a)==r['bytes'] and sha(a)==r['sha256'],(path,'source bytes');(root/path).write_bytes(a)
p=root/'imports/irradiance.json';i=json.load(open(p));j=json.load(open(root/'imports/contact-atlas.json'))
assert i['inputDigest']==j['inputDigest']==m['newPhysicalInputDigest']
g=root/'imports/district-specular.bin.gz';b=g.read_bytes();assert sha(b)==i['radiance']['sha256'];i['radiance']['rawHash']=sha(gzip.decompress(b))
p.write_text(json.dumps(i,ensure_ascii=False,separators=(',',':'))+'\n')
q=root/'imports/placements.json';d=json.load(open(q));d['contactAtlas']=m['placementContactAtlasReference'];q.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n')
receipt={'mode':mode,'newPhysicalInputDigest':m['newPhysicalInputDigest'],'originalSourceIrradianceSha':m['files']['imports/irradiance.json']['sha256'],'installedIrradianceSha':sha(p.read_bytes()),'rawRadianceSha':i['radiance']['rawHash'],'contactAtlasSha':sha((root/'imports/contact-atlas.json').read_bytes()),'contactSourceRows':len(j['entries']),'validTexels':j['validTexels'],'note':'Derived decoded-byte integrity field only; numerical lighting data and physical input digest unchanged.'}
Path('r16-root/r17-install-'+mode+'.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(receipt)
