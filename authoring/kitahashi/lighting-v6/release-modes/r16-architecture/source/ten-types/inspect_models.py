import json,gzip,struct,numpy as np,math
from pathlib import Path
root=Path('../r16-base')
p=json.load(open(root/'imports/placements.json'));w=json.load(open(root/'world.json'));c=json.load(open(root/'imports/contact-atlas.json'))
ids=['arch-house1','arch-house2','arch-house3','arch-apartments','arch-inn','arch-kyodojo','arch-kyomanga','arch-kyorest','arch-flowers','arch-heiwa']
models={m['id']:m for m in p['models']}
for id in ids:
 m=models[id]; raw=gzip.decompress((root/'imports'/m['url']).read_bytes());n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]); print('\n',id,m['url'],'contacts',len([r for r in c['entries'] if r['modelId']==id]))
 print('nodes',d['nodes'][:3]);print('mats',[(j,v.get('name')) for j,v in enumerate(d['materials'])]);print('p bounds',[(d['accessors'][v['attributes']['POSITION']].get('min'),d['accessors'][v['attributes']['POSITION']].get('max')) for q in d['meshes'] for v in q['primitives']][:10])
 for i,v in enumerate(p['instances']):
  if v['model']==id:
   print('instance',i,v)
   x,y,z=v['position']; print('nearest solids',sorted(w['solids'],key=lambda q:(q[0]-x)**2+(q[1]-z)**2)[:2])
