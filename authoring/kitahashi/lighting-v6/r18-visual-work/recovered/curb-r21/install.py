from pathlib import Path
import json,hashlib,gzip
D=Path('r21-curb');O=Path('curb-r21');r=json.load(open(O/'receipt.json'));v=json.load(open(O/'validator.json'));assert v['numErrors']==0 and v['numWarnings']==0
z=(O/'curb-returns.glb.gz').read_bytes();assert hashlib.sha256(z).hexdigest()==r['gzipSHA256'] and hashlib.sha256(gzip.decompress(z)).hexdigest()==r['rawSHA256']
C=json.load(open(O/'contact-classification.json'));assert C['strictPairs']==C['classifiedSubstrateContacts']==303 and not C['unclassified']
dst=D/'imports/infra/kosen-concrete-curb-returns.glb.gz';dst.write_bytes(z)
for mode in ['','evening/','night/']:
 p=D/(mode+'imports/placements.json');d=json.load(open(p));assert not any(m['id']=='kosen-concrete-curb-returns'for m in d['models']);d['models'].append({'id':'kosen-concrete-curb-returns','url':('../../imports/'if mode else '')+'infra/kosen-concrete-curb-returns.glb.gz?v=r21curb','sourceSha256':r['rawSHA256'],'adaptedSourceSha256':r['rawSHA256'],'decodedBytes':len(gzip.decompress(z)),'transferBytes':len(z)})
 d['instances'].append({'model':'kosen-concrete-curb-returns','position':[0,0,0],'scale':[1,1,1],'landmark':'Kosen north lane native concrete curb exposed side return, source retained top'})
 p.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n')
 p=D/(mode+'CREDITS.txt');p.write_text(p.read_text().rstrip()+'\n\nR21 Kosen curb repair: native retained CC0 concrete_floor_02 surface, physically reconstructed exposed side faces using source native color/normal/roughness data. Native top and UV unchanged.\n')
print('R21 curb source staging only. Contact atlas, physically bound transport/direct and matched visual tests required.')
