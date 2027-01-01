from pathlib import Path
import json,hashlib,gzip,shutil,re,struct
root=Path('r19-visual');old=Path('r18-edge-candidate');sha=lambda x:hashlib.sha256(x).hexdigest()
models={}
for name in ['kitahashi-gate','arcade-entry','arcade-span']:
 src=Path('arcade-r18/out')/(name+'.glb.gz');receipt=json.load(open(src.with_name(name+'.receipt.json')));b=src.read_bytes();raw=gzip.decompress(b)
 assert sha(raw)==receipt['rawSha256'] and sha(b)==receipt['gzipSha256']
 dst=root/'imports/infra'/src.name;oldraw=sha(gzip.decompress(dst.read_bytes()));shutil.copyfile(src,dst);models[name]=('infra/'+src.name,oldraw,sha(raw),len(raw),len(b))
 for i in json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])['images']:
  if '../facade-model-maps/' in i.get('uri',''):
   name=i['uri'].split('/')[-1];srcmap=Path('arcade-r18/out/maps')/name;assert sha(srcmap.read_bytes())==srcmap.stem;shutil.copyfile(srcmap,root/'imports/facade-model-maps'/name)
tree='nature-yamazakura-far-pruned-i6-combined';rel='nature/'+tree+'.glb.gz';r=json.load(open('aki-nature-r18-hybrid/receipt.json'));b=Path('aki-nature-r18-hybrid/yamazakura-i6-hybrid.glb.gz').read_bytes();raw=gzip.decompress(b);dst=root/'imports'/rel
assert sha(raw)==r['rawSourceSha256'] and sha(b)==r['gzipSha256'] and sha(gzip.decompress(dst.read_bytes()))==r['sourceRawSha256'];dst.write_bytes(b);models[tree]=(rel,r['sourceRawSha256'],sha(raw),len(raw),len(b))
for mode in ['','evening','night']:
 d=root/mode; p=d/'imports/placements.json';P=json.load(open(p));orig=P['instances']
 for m in P['models']:
  if m['id'] not in models:continue
  rel,oldsha,newsha,n,packed=models[m['id']];assert m['sourceSha256']==oldsha
  m.update(url=('../../imports/' if mode else '')+rel+'?v=r19visual',sourceSha256=newsha,adaptedSourceSha256=newsha,decodedBytes=n,transferBytes=packed);m.pop('embeddedFallbackSourceSha256',None)
 assert P['instances']==orig;p.write_text(json.dumps(P,ensure_ascii=False,separators=(',',':'))+'\n')
 p=d/'imports-gltf.mjs';s=p.read_text()
 needle='const sourceW=b.width,sourceH=b.height,edge=isSrgb&&('
 patch="const sourceW=b.width,sourceH=b.height,imgName=d.images[i].name||'',exactShootAtlas=expectedModelId==='nature-yamazakura-far-pruned-i6-combined'&&imgName==='16 mature cherry shoot leaf-group photo atlas'&&sourceW===512&&sourceH===1536&&isSrgb,exactRoad=expectedModelId==='district-road'&&imgName.startsWith('Poly Haven '),exactGate=expectedModelId==='kitahashi-gate'&&(/^(Original Kitahashi gate lettering|Actual fired clay face atlas|Actual mortar scan)/.test(imgName)),edge=exactShootAtlas?1536:exactRoad?1024:exactGate?(imgName.startsWith('Original')?1240:1024):isSrgb&&("
 assert s.count(needle)==1;p.write_text(s.replace(needle,patch))
 for name,regex in [('imports-render.mjs',r'(\./imports-gltf\.mjs)\?v=[\w-]+'),('render.js',r'(\./imports-render\.mjs)\?v=[\w-]+'),('main.js',r'(\./render\.js)\?v=[\w-]+'),('index.html',r'(main\.js)\?v=[\w-]+')]:
  p=d/name;s,c=re.subn(regex,r'\1?v=r19visual',p.read_text());assert c==1,(p,c);p.write_text(s)
 p=d/'CREDITS.txt';p.write_text(p.read_text().rstrip()+'\n\nR19: individual actual clay tile geometry and CC0 scans (Poly Haven red_brick_03, Rob Tuytel, https://polyhaven.com/a/red_brick_03; metal_plate_02 reused from licensed R16 source). Fictional Kitahashi sign authored with Noto Sans CJK JP (OFL). Existing sakura model licensed source retained; reconstructed shoot geometry and original photographic atlas per R18 tree6 source proof.\n')
print(models)
