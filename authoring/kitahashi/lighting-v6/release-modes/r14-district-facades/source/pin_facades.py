import json,gzip,struct,hashlib,collections
from pathlib import Path
root=Path('r13/imports');folder=root/'texture-pages';p=folder/'index.json';d=json.loads(p.read_text());re=d['records'];pages=d['pages']
wanted={}
for f in sorted((root/'architecture').glob('*.gz')):
 b=gzip.decompress(f.read_bytes());n=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+n])
 for i,m in enumerate(g['materials']):
  if m.get('alphaMode','OPAQUE')!='OPAQUE':continue
  name=m.get('name','');target=None
  if f.name.startswith(('house1','house2','house3')): target=1024
  elif name in ('Photographic facade atlas','Photogrammetric facade colour'):target=1024
  elif f.name.startswith(('kyomanga','kyorest','kyodojo','flowers')) and name in ('Material_311','Material_313','Material_315','Material_317','Material_181','Material_179','Material_43','Material_42','Material.001','Material.006'):target=1024
  if target is None:continue
  pm=m.get('pbrMetallicRoughness',{})
  for role,q in [('s',pm.get('baseColorTexture')),('n',m.get('normalTexture')),('m',pm.get('metallicRoughnessTexture'))]:
   if not q or role!='s' and not f.name.startswith(('house1','house2','house3')):continue
   t=g['textures'][q['index']];im=g['images'][t.get('extensions',{}).get('EXT_texture_webp',{}).get('source',t.get('source'))];rid=im.get('extras',{}).get('yomichiRaster',{}).get('refs',{}).get(str(q['index']),{}).get(role)
   if rid in re:
    rec=re[rid];cap=target if role=='s' else 512
    if max(rec['levels'][0][:2])>=512:wanted[rid]=(cap,f.name,name,role)
cache={}
def pagedata(pg):
 if pg not in cache:
  a=(folder/pages[pg]['url']).read_bytes();assert hashlib.sha256(a).hexdigest()==pages[pg]['sha256'];cache[pg]=gzip.decompress(a)
 return cache[pg]
# Pull exact existing mip bytes, consolidate only the previously deferred chains
# into one small page. Old pages stay content-addressed and unchanged.
b=bytearray();records=[];extra=0
for k,(cap,model,name,role) in sorted(wanted.items()):
 r=re[k];levels=r['levels'];start=next((i for i,v in enumerate(levels) if max(v[:2])<=cap),len(levels)-1)
 low=next((i for i,v in enumerate(levels) if max(v[:2])<=384),len(levels)-1)
 if start>=low:continue
 allbytes=[None]*len(levels)
 for pg,offset,a,z in r['segments']:
  raw=pagedata(pg)
  for i in range(a,z):
   n=levels[i][2];allbytes[i]=raw[offset:offset+n];offset+=n
 assert all(x is not None and len(x)==levels[i][2] for i,x in enumerate(allbytes))
 # Keep the old segments but split at start/low; priority block includes
 # only levels that now become visible from the first frame.
 parts=[]
 for pg,off,a,z in r['segments']:
  if a<start:parts.append([pg,off,a,min(z,start)])
  if z>low:
   lo=max(a,low);off2=off+sum(levels[i][2] for i in range(a,lo));parts.append([pg,off2,lo,z])
 off=len(b);b.extend(b''.join(allbytes[start:low]));parts.append([len(pages),off,start,low]);parts.sort(key=lambda x:x[2]);r['segments']=parts;r['baseEdge']=cap
 assert [i for _,_,a,z in parts for i in range(a,z)]==list(range(len(levels)))
 records.append({'id':k,'cap':cap,'model':model,'material':name,'role':role,'promotedBytes':sum(levels[i][2] for i in range(start,low))});extra+=records[-1]['promotedBytes']
# one additional small texture page, no frame-to-frame quality changes
name='facade-priority-r14.bin.gz';q=gzip.compress(bytes(b),compresslevel=6,mtime=0);(folder/name).write_bytes(q)
pages.append({'url':name,'decodedBytes':len(b),'transferBytes':len(q),'sha256':hashlib.sha256(q).hexdigest()})
p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
Path('facade-pin-receipt.json').write_text(json.dumps({'records':records,'totalExtraGpuBytes':extra,'additionalTransferBytes':len(q),'page':name},indent=2))
print('promoted',len(records),'gpu MiB',extra/2**20,'transfer MiB',len(q)/2**20)
