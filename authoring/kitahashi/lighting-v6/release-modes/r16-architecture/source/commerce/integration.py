"""Integrate into a PRIVATE working copy only. Root responsible for final release."""
import json,hashlib,sys,shutil
from pathlib import Path
from detail_inspect import readglb,tridata
BASE=Path('../r16-base');selfdir=Path(__file__).resolve().parent;out=selfdir/'out'
p=json.load(open(BASE/'imports/placements.json'));r=json.load(open(out/'receipts.json'))
rows={}
for model,x in r.items():
 m=next(m for m in p['models'] if m['url'].split('?')[0].endswith('/'+x['file']))
 std='architecture/'+x['file'][:-7]+'-r16-commerce.glb.gz';rows[m['id']]={'source':x['file'],'url':std,'sourceSha256':x['rawSha256'],'decodedBytes':x['rawBytes'],'transferBytes':x['gzipBytes'],'originalCookedSha256':m['sourceSha256'],'retainAdaptedSourceSha256':m['adaptedSourceSha256']}
 (out/'integration.json').write_text(json.dumps(rows,indent=2)+'\n')
f=json.load(open(BASE/'imports/facade-surfaces/materials.json'))
roof=f['materials']['roof']['meanLinear'];flat=f['materials']['flatMetal']['meanLinear']
rules=[]
for name,tint,old,area in [('phong6',[.87,1.02,1.57],[.0704230592,.129346192,.214041144],22.55),('lambert4',[.95,1.08,1.66],[.0917751491,.151742727,.235093072],21.)]:
 rules.append(dict(model='arch-takeout',material=name,scan='roof',style='matched',tint=tint,oldMean=old,expectedMean=[round(a*b,5) for a,b in zip(roof,tint)],sourceArea=area))
old=next(x for x in f['rules'] if x['model']=='aki-komatsu' and x['material']=='MAT_PF_Final_building_roof')
tint=[1.3,1.75,2.]
replacement={**old,'scan':'flatMetal','style':'matched','tint':tint,'expectedMean':[round(a*b,5) for a,b in zip(flat,tint)]}
(out/'rules.json').write_text(json.dumps({'append':rules,'replace':[replacement]},indent=2)+'\n')
if len(sys.argv)>1:
 root=Path(sys.argv[1]).resolve()
 if root==BASE.resolve():raise ValueError('never modify clean R15')
 for row in rows.values():shutil.copy2(out/row['source'],root/'imports'/row['url'])
 for i,mode in enumerate(['','evening/','night/']):
  fn=root/mode/'imports/placements.json';d=json.loads(fn.read_text())
  for m in d['models']:
   if m['id'] not in rows:continue
   s=rows[m['id']];assert m['sourceSha256']==s['originalCookedSha256'],(m['id'],'unexpected base')
   # retain adapted digest of original immutable contact-bound geometry.
   m.update(sourceSha256=s['sourceSha256'],decodedBytes=s['decodedBytes'],transferBytes=s['transferBytes'],url=('../../imports/' if i else '')+s['url']+'?v=r16')
   m.pop('embeddedFallbackSourceSha256',None)
  fn.write_text(json.dumps(d,separators=(',',':'),sort_keys=True)+'\n')
 mfile=root/'imports/facade-surfaces/materials.json';d=json.loads(mfile.read_text())
 for replacement in [replacement]:
  idx=next(i for i,x in enumerate(d['rules']) if x['model']==replacement['model'] and x['material']==replacement['material']);d['rules'][idx]=replacement
 d['rules']+=rules;mfile.write_text(json.dumps(d,indent=2)+'\n')
