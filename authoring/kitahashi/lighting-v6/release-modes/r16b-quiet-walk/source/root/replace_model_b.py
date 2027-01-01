import sys,json,gzip,struct,hashlib,shutil
from pathlib import Path
D=Path('r16-b')
def unpack(p):
 c=p.read_bytes();a=gzip.decompress(c);n=struct.unpack_from('<I',a,12)[0];return c,a,json.loads(a[20:20+n])
def sha(b):return hashlib.sha256(b).hexdigest()
def update(id,f):
 base=json.load(open(D/'imports/placements.json'));m=next(m for m in base['models'] if m['id']==id);path=m['url'].split('?')[0];p=D/'imports'/path;c,a,d=unpack(f)
 shutil.copy2(f,p)
 rows=json.load(open(D/'imports/contact-atlas.json'))['entries']
 assert not any(r['modelId']==id for r in rows),f"bound chart change must use checked integration: {id}"
 for mode in ('','evening','night'):
  f2=D/mode/'imports/placements.json';doc=json.load(open(f2));m=next(m for m in doc['models'] if m['id']==id);m.update(url=('../../imports/' if mode else '')+path+'?v=r16b',sourceSha256=sha(a),adaptedSourceSha256=sha(a),decodedBytes=len(a),transferBytes=len(c));f2.write_text(json.dumps(doc,ensure_ascii=False,separators=(',',':'))+'\n')
 print(id,sha(c),sha(a),len(c))
if __name__=='__main__':update(sys.argv[1],Path(sys.argv[2]))
