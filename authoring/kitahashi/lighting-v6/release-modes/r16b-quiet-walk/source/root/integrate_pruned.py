import json,hashlib,gzip,shutil,sys
from pathlib import Path
D=Path('r16-b');S=Path('architect-10/cross/pruned');rows=json.load(open(S/'receipt.json'))
def sha(a):return hashlib.sha256(a).hexdigest()
def integrate(rows,folder):
 for row in rows:
  idx=row['index'];m=row['model'];rel=m['url'].split('?')[0];p=folder/rel;c=p.read_bytes();a=gzip.decompress(c)
  assert sha(c)==row['gzipSha256'] and sha(a)==m['sourceSha256'] and len(a)==m['decodedBytes'] and len(c)==m['transferBytes']
  dst=D/'imports'/rel;dst.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(p,dst)
  for mode in ('','evening','night'):
   f=D/mode/'imports/placements.json';d=json.load(open(f));assert d['instances'][idx]['model'] in (row['oldId'],row['newId'])
   before={k:v for k,v in d['instances'][idx].items() if k!='model'};assert before==row['unchangedTransform'],(idx,before,row['unchangedTransform'])
   x=dict(m);x['url']=('../../imports/' if mode else '')+rel+'?v=r16b'
   old=next((q for q in d['models'] if q['id']==m['id']),None)
   if old is None:d['models'].append(x)
   else:d['models'][d['models'].index(old)]=x
   d['instances'][idx]['model']=row['newId'];f.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n')
  print(idx,row['oldId'],'→',row['newId'],sha(c),len(c))
if __name__=='__main__':integrate([x for x in rows if x['index']!=6],S)
