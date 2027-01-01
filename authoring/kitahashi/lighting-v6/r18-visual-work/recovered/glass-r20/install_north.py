from pathlib import Path
import json,hashlib,gzip,shutil
D=Path('r20-visual');O=Path('north-r20');r=json.load(open(O/'receipt.json'));v=json.load(open(O/'validator.json'));assert v['numErrors']==0 and v['numWarnings']==0
z=(O/'north-rain-detail.glb.gz').read_bytes();assert hashlib.sha256(z).hexdigest()==r['gzipSHA256'] and hashlib.sha256(gzip.decompress(z)).hexdigest()==r['rawSHA256']
dst=D/'imports/architecture/north-rain-detail.glb.gz';dst.write_bytes(z);C=json.load(open(O/'source-crossings.json'));assert all((q['material']==0 and q['sourcePackedTri']in [4016,4017])or(q['material']==2 and q['sourcePackedTri']in [4016,4130,4131])for q in C['strictPairs'])
for mode in ['','evening/','night/']:
 p=D/(mode+'imports/placements.json');d=json.load(open(p));assert not any(m['id']=='north-rain-detail'for m in d['models']);d['models'].append({'id':'north-rain-detail','url':('../../imports/'if mode else '')+'architecture/north-rain-detail.glb.gz?v=r20north','sourceSha256':r['rawSHA256'],'adaptedSourceSha256':r['rawSHA256'],'decodedBytes':len(gzip.decompress(z)),'transferBytes':len(z)})
 d['instances'].append({'model':'north-rain-detail','position':[0,0,0],'scale':[1,1,1],'landmark':'Kosen actual north side weatherboard, low eave 105mm drain and 60mm downpipe'})
 p.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n')
 p=D/(mode+'world.json');w=json.load(open(p));w['solids'].append([4.729,-46.93,.034,6.26,.953,.195,'Kosen physical timber siding, source wall contact']);w['solids'].append([4.65,-43.86,.060,.060,2.96,.22,'Kosen source-bound 60mm rain downpipe'])
 p.write_text(json.dumps(w,ensure_ascii=False,separators=(',',':'))+'\n')
 p=D/(mode+'CREDITS.txt');p.write_text(p.read_text().rstrip()+'\n\nR20 Kosen rainscreen detail: actual native wall-mounted geometry with CC0 Rob Tuytel old_planks_02 (https://polyhaven.com/a/old_planks_02); historical 105 mm rain gutter and 60 mm downpipe dimensions based on Panasonic historical guide, not a branded product.\n')
 p=D/(mode+'render.js');s=p.read_text();s=s.replace("world.json?v=r17","world.json?v=r20north");p.write_text(s)
print('north detail staged. Existing native wall and roof intact. Requires physical lighting and actual visual validation.')
