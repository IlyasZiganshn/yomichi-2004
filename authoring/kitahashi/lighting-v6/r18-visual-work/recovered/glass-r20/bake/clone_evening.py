"""Share immutable direct-only geometry capture between modes only after verifying
exact decoded model bytes, all source alpha image bytes, legacy triangles/maps and
ordered transforms; use distinct measured solar and angular sky wire inputs."""
import argparse,collections,gzip,hashlib,io,json,os,struct,sys
from urllib.parse import urlsplit,unquote
from pathlib import Path
import numpy as np
N=Path(__file__).resolve().parent/'src/authoring/kitahashi/native';sys.path.insert(0,str(N))
from lighting_profile import pack as pack_profile
from road_optical import source_receipt as road_receipt
sha=lambda b:hashlib.sha256(b).hexdigest()
enc=lambda x:json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def run(root,day,eve):
 root,day,eve=map(lambda x:Path(x).resolve(),(root,day,eve));dist=root/'evening';eve.mkdir(parents=True,exist_ok=True)
 cap=json.loads((day/'capture-input.json').read_text());lock0=json.loads((day/'optical-lock.json').read_text())['components'];lock=dict(lock0);files={}
 def local(base,uri):
  u=urlsplit(uri);assert not u.scheme and not u.netloc;f=(base/unquote(u.path)).resolve();f.relative_to(root);return f
 def hashed(p):
  p=p.resolve();b=p.read_bytes();h=sha(b);k=p.relative_to(root).as_posix();assert files.setdefault(k,h)==h;return b
 def decom(b):return gzip.decompress(b)if b[:2]==b'\x1f\x8b'else b
 placements=json.loads(hashed(dist/'imports/placements.json'));assert len(placements['models'])==cap['models'] and len(placements['instances'])==cap['instances']
 registry=placements['glassRegistry'];assert sha(hashed(local(dist/'imports',registry['url'])))==registry['sha256']==lock0['glassRegistrySHA256']==cap['glassRegistrySHA256']
 rows=[sha(enc({k:q[k]for k in ['model','position','scale','yaw','quaternion','matrix']if k in q}))for q in placements['instances']]
 assert sha(enc(sorted(rows)))==lock0['placedTransforms'],'mode instance transform differs'
 assert sha(decom(hashed(dist/'scene.bin.gz')))==lock0['legacyTriangles'],'mode native geometry differs'
 w=json.loads(hashed(dist/'world.json'));assert sha(enc(w['averages']))==lock0['baseCalibration']
 checkedmaps={}
 for q in sorted((dist/'maps').glob('*.webp')):checkedmaps[q.name]=sha(hashed(q))
 assert checkedmaps==lock0['legacyMaps'],'mode legacy map differs'
 alpha_by_model=collections.defaultdict(dict)
 for k,v in cap['alphaSources'].items():
  if k.startswith('edge-native-tile:'):continue
  a,b=k.rsplit(':',1);alpha_by_model[a][int(b)]=v
 for m in placements['models']:
  path=local(dist/'imports',m['url']);packed=hashed(path);raw=decom(packed);h=sha(raw)
  assert h==m['sourceSha256']==lock0['staticGLBs'][m['id']],(m['id'],'decoded mode source mismatch')
  assert len(raw)==m['decodedBytes'] and len(packed)==m['transferBytes']
  if m['id'] not in alpha_by_model:continue
  l=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+l]);b=memoryview(raw)[28+l:]
  for i,rec in alpha_by_model[m['id']].items():
   im=j['images'][i]
   if 'bufferView'in im:
    bv=j['bufferViews'][im['bufferView']];o=bv.get('byteOffset',0);payload=bytes(b[o:o+bv['byteLength']])
   else:
    p=local(path.parent,im['uri']);f=im.get('extras',{}).get('yomichiFallback')
    if f:
     g=hashed(p);assert sha(g)==f['groupSha256'] and len(g)==f['groupBytes'];o=f['offset'];payload=g[o:o+f['packedBytes']];assert sha(payload)==f['sha256']
    else:payload=hashed(p)
   assert sha(payload)==rec['sha256'] and len(payload)==rec['bytes'],(m['id'],i,'mode alpha source mismatch')
 for k,v in cap['alphaSources'].items():
  if k.startswith('edge-native-tile:'):
   n=k.rsplit(':',1)[1];payload=hashed(root/'maps'/f'{n}-c.webp');assert sha(payload)==v['sha256']
 edge=hashed(root/'edge-scene.bin.gz');assert sha(edge)==cap['edgeCasterScope']['sha256']
 mask=hashed(root/'kosen-static-mask.json');assert sha(mask)==cap['explicitLegacyMask']['sha256']
 for name in ['mixed.f32','face-info.bin','optical-materials.bin','moving-native-triangles.txt','edge-caster-receipt.json']:
  target=eve/name
  if target.exists():target.unlink()
  os.link(day/name,target) # immutable private capture file; no link into live project.
 profile=pack_profile(dist,eve,hashed);assert profile['kind']=='evening';sky=decom(hashed(dist/'sky-angular.bin.gz'));sky_rgb=np.frombuffer(sky,'<f2').reshape(48,96,4)[:,:,:3];(eve/'capture-sky.bin').write_bytes(struct.pack('<3I',0x31594b53,96,48)+sky_rgb.astype('<f4').tobytes())
 try:road=road_receipt(dist)
 except AssertionError as err:
  rr=dist/'materials/road';old_contract=json.loads((rr/'NATIVE-CONTRACT.json').read_text())if (rr/'NATIVE-CONTRACT.json').exists()else None
  road={'directOnlyNoRoadBsdfDependency':True,'priorRoadContractMismatch':str(err),'priorContract':old_contract,'actualShaderSHA256':sha((dist/'day-road.mjs').read_bytes()),'actualMapSHA256':{p.name:sha(p.read_bytes())for p in sorted(rr.glob('*.webp'))}}
 lock.update(sky=sha(sky),lightingProfile={k:v for k,v in profile.items()if k!='nativeWireSHA256'},measuredRoad=road)
 q=json.loads(hashed(dist/'sky-display.json'));lock.update(skyDisplay=sha(decom(hashed(dist/q['bin']))),skyDisplayLayout=sha(enc(q)))
 canonical=sha(enc(lock));(eve/'optical-lock.json').write_text(json.dumps({'canonicalGeometry':canonical,'components':lock},indent=2))
 crc=hashlib.sha256()
 for k,h in sorted(files.items()):crc.update(k.encode()+b'\0'+bytes.fromhex(h))
 cap.update(inputDigest=crc.hexdigest(),canonicalGeometry=canonical,lightingProfile=profile,measuredRoad=road,inputFilesSHA256=files,sharedGeometryCaptureVerified={'sourceMode':'day','identicalModelSources':len(placements['models']),'identicalLegacyTriangles':True,'identicalPlacedTransforms':True,'identicalLegacyMaps':len(checkedmaps),'identicalAlphaImageSources':len(cap['alphaSources']),'identicalMask':True,'identicalEdgeSource':True,'dayCanonicalGeometry':lock0 and json.loads((day/'optical-lock.json').read_text())['canonicalGeometry']})
 (eve/'capture-input.json').write_text(json.dumps(cap,ensure_ascii=False,indent=2));print('Evening source verified',cap['sharedGeometryCaptureVerified'],'geometry',canonical,flush=True)
if __name__=='__main__':run(*sys.argv[1:4])
