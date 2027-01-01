from pathlib import Path
import json,gzip,hashlib,sys,shutil
root=Path('r15');src=Path(sys.argv[1]);files=sorted(src.glob('kyoto-*.glb.gz'))
if not files:raise ValueError('no rebuilt models')
maps=src/'facade-model-maps';dst=root/'imports/facade-model-maps';dst.mkdir(exist_ok=True)
for p in maps.glob('*.jpg'):
 assert hashlib.sha256(p.read_bytes()).hexdigest()==p.stem,(p,'hash');shutil.copy2(p,dst/p.name)
new={}
for f in files:
 b=f.read_bytes();raw=gzip.decompress(b);new['arch-'+f.name[:-7]]={'filename':f.name[:-7]+'-r15.glb.gz','sha':hashlib.sha256(raw).hexdigest(),'decoded':len(raw),'transfer':len(b)}
 (root/'imports/architecture'/new['arch-'+f.name[:-7]]['filename']).write_bytes(b)
for mode in ('','evening','night'):
 d=root/mode;p=d/'imports/placements.json';doc=json.loads(p.read_text())
 for row in doc['models']:
  if row['id']not in new:continue
  r=new[row['id']];row['url']=('' if not mode else '../../imports/')+'architecture/'+r['filename']+'?v=r15';row['sourceSha256']=r['sha'];row['adaptedSourceSha256']=r['sha'];row['decodedBytes']=r['decoded'];row['transferBytes']=r['transfer'];row.pop('embeddedFallbackSourceSha256',None)
 p.write_text(json.dumps(doc,separators=(',',':'),ensure_ascii=False)+'\n')
 for file,old,newv in [('index.html','main.js?v=r14','main.js?v=r15'),('main.js','render.js?v=r14','render.js?v=r15'),('render.js','imports-render.mjs?v=r14','imports-render.mjs?v=r15'),('imports-render.mjs','imports-gltf.mjs?v=r14','imports-gltf.mjs?v=r15'),('imports-render.mjs','placements.json?v=r14','placements.json?v=r15')]:
  p=d/file;s=p.read_text()
  if old in s:p.write_text(s.replace(old,newv))
 p=d/'imports-gltf.mjs';s=p.read_text();old="(await get(local(im.uri,modelURL))).blob()";replacement="loadExternalImage(im)"
 if old in s:
  marker="const imgPromises=new Map();"
  helper="""async function loadExternalImage(im){
  const url=local(im.uri,modelURL),r=await get(url),name=new URL(url).pathname.split('/').pop();
  if(!new URL(url).pathname.includes('/facade-model-maps/'))return r.blob();
  const id=im.extras?.yomichiRaster?.id;
  if(!id||!(/^[a-f0-9]{64}$/.test(id))||name!==id+'.jpg')throw Error('Invalid shared facade image identity '+url);
  const a=await r.arrayBuffer(),h=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a)),v=>v.toString(16).padStart(2,'0')).join('');
  if(h!==id)throw Error('Shared facade image hash mismatch '+url);
  return new Blob([a],{type:im.mimeType||'image/jpeg'});
 }
 """
  assert marker in s;s=s.replace(marker,helper+marker).replace(old,replacement);p.write_text(s)
 print(mode or'day','models',len(new))
Path('r15-integration.json').write_text(json.dumps(new,indent=2))
