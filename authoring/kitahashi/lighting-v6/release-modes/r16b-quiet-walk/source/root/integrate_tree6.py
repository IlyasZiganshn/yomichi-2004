from pathlib import Path
import json,hashlib,gzip,shutil
D=Path('r16-b');S=Path('aki-bark-r17');r=json.load(open(S/'combined-receipt.json'));f=S/'nature-yamazakura-far-pruned-i6-combined.glb.gz'
b=f.read_bytes();a=gzip.decompress(b);sha=lambda x:hashlib.sha256(x).hexdigest();assert sha(b)==r['gzipSha256'] and sha(a)==r['rawSourceSha256']
name='nature-yamazakura-far-pruned-i6-combined';rel='nature/'+name+'.glb.gz';shutil.copy2(f,D/'imports'/rel)
for mode in ('','evening','night'):
 p=D/mode/'imports/placements.json';d=json.load(open(p));i=d['instances'][r['instanceIndex']];assert i['model']=='nature-yamazakura-far' and i['position']==r['originalPosition'] and i['scale']==r['originalScale'] and i['yaw']==r['originalYaw'];i['model']=name;i['position']=r['finalPosition']
 d['models'].append({'id':name,'url':('../../imports/' if mode else '')+rel+'?v=r16b','sourceSha256':r['rawSourceSha256'],'adaptedSourceSha256':r['rawSourceSha256'],'decodedBytes':r['decodedBytes'],'transferBytes':r['transferBytes']})
 p.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n')
 p=D/mode/'world.json';w=json.load(open(p));assert w['solids'][r['colliderIndex']]==r['oldCollider'];w['solids'][r['colliderIndex']]=r['newCollider'];p.write_text(json.dumps(w,ensure_ascii=False,separators=(',',':'))+'\n')
print('tree6 exact root/collider aligned',r['finalPosition'],r['newCollider'])
