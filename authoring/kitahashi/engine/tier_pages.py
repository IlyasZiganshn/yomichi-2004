"""Split native compressed texture pages into coherent texel-density tiers.
Phones/software load only levels they can use, before Start. No geometry or
detail switching as the user walks, no mid-route uploads or visible LOD pop.
"""
from pathlib import Path
import hashlib,json,gzip,math,sys,collections
def run(d):
 p=d/'imports/texture-pages/index.json';j=json.loads(p.read_text())
 if j['version']==2:return
 assert j['version']==1
 folder=p.parent;tiers=[384,640,100000];out=[];bufs=[bytearray()for _ in tiers];seq=[0,0,0];routes={};ids=[[]for _ in tiers];refs=collections.defaultdict(list)
 for id,r in j['records'].items():refs[(r['page'],r['offset'])].append(id)
 def flush(t):
  if not bufs[t]:return
  name=f'tier-{t}-{seq[t]:02d}.bin.gz';ql=gzip.compress(bufs[t],compresslevel=6,mtime=0);(folder/name).write_bytes(ql);idx=len(out);out.append({'url':name,'tier':t,'decodedBytes':len(bufs[t]),'transferBytes':len(ql),'sha256':hashlib.sha256(ql).hexdigest()})
  for segment in ids[t]:segment[0]=idx
  seq[t]+=1;bufs[t]=bytearray();ids[t]=[]
 oldpage=-1;raw=None
 for (page,offset),names in sorted(refs.items()):
  if oldpage!=page:
   q=j['pages'][page];b=(folder/q['url']).read_bytes();assert hashlib.sha256(b).hexdigest()==q['sha256'];raw=gzip.decompress(b);oldpage=page
  levels=j['records'][names[0]]['levels'];segments=[]
  i=0
  while i<len(levels):
   tier=next(k for k,limit in enumerate(tiers)if max(levels[i][:2])<=limit);k=i+1;n=levels[i][2]
   while k<len(levels):
    if next(t for t,limit in enumerate(tiers)if max(levels[k][:2])<=limit)!=tier:break
    n+=levels[k][2];k+=1
   if len(bufs[tier])+n>4*1024**2:flush(tier)
   segment=[-1,len(bufs[tier]),i,k];ids[tier].append(segment);segments.append(segment);bufs[tier].extend(raw[offset:offset+n]);offset+=n;i=k
  for id in names:
   r=j['records'][id];r['segments']=segments;r.pop('page');r.pop('offset')
 for t in range(len(tiers)):flush(t)
 old=j['pages'];j['pages']=out;j['version']=2;j['tierLimits']=tiers
 for r in j['records'].values():
  assert all(0<=s[0]<len(out) for s in r['segments'])
 tmp=folder/'index.stage.json';tmp.write_text(json.dumps(j,separators=(',',':'))+'\n');tmp.replace(p)
 for q in old:
  file=folder/q['url'];assert file.parent==folder and file.name.startswith('page-');file.unlink()
 print('GPU transfer tier subset, exact bytes:',[sum(q['transferBytes']for q in out if q['tier']<=i)for i in range(3)],'all',len(out),'pages')
if __name__=='__main__':run(Path(sys.argv[1]))
