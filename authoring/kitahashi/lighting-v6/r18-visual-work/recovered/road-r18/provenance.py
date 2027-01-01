from pathlib import Path
import json,hashlib,gzip,struct
from PIL import Image
def sha(z):return hashlib.sha256(z).hexdigest()
B=Path('../r17-light/imports');raw=gzip.decompress((B/'infra/district-road.glb.gz').read_bytes());L=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+L]);P=json.load(open(B/'texture-pages/index.json'));R=P['records'];old={}
for i,im in enumerate(j['images']):
 x=im['extras']['yomichiRaster'];refs=x['refs'];k=next(iter(next(iter(refs.values())).values()));rec=R[k];segments=rec['segments'];pgs={}
 for pg,*_ in segments:
  q=P['pages'][pg];b=(B/'texture-pages'/q['url']).read_bytes();un=gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b
  assert len(b)==q['transferBytes'] and len(un)==q['decodedBytes'];pgs[str(pg)]={**q,'verifiedPackedSHA256':sha(b),'verifiedDecodedSHA256':sha(un)}
 old[str(i)]={'imageName':im['name'],'sourceRasterId':x['id'],'recordKey':k,'record':rec,'pages':pgs,'fallback':im['extras']['yomichiFallback']}
maps=json.load(open('out/receipt.json'))['maps']
for q in maps.values():
 f=Path('out/maps')/q['file'];assert sha(f.read_bytes())==f.stem;im=Image.open(f);assert im.size==(1024,1024);q.update(bytes=f.stat().st_size,expectedUri='../facade-model-maps/'+f.name,decodedMode=im.mode,packedRefs='intentionally empty for exact SHA-verified runtime fallback; page packer may reencode but must compute real role/mip records')
credits={'scope':'R18 district-road material and UV source repair; no changed geometry','license':'CC0 1.0 Universal https://creativecommons.org/publicdomain/zero/1.0/','nativeInputSources':json.load(open('../r17-light/materials/road/MATERIAL-SOURCES.json')),'nativeInputFiles':[{'file':p.name,'sha256':sha(p.read_bytes())} for p in sorted(Path('../r17-light/materials/road').glob('surface*.webp'))],'concreteSources':[],'outputMaps':maps}
for id,author,metres in [('brushed_concrete_2','Dimitrios Savva (photography), Dario Barresi (processing)',2.5),('gravel_concrete_04','Dimitrios Savva',2.0)]:
 q={'id':id,'author':author,'widthMetres':metres,'license':'CC0','assetURL':'https://polyhaven.com/a/'+id,'channels':[]}
 for role in ['diff','nor_gl','arm']:
  p=Path('scans')/(id+'_'+role+'_2k.jpg');q['channels'].append({'role':role,'file':p.name,'url':'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/'+id+'/'+p.name,'sha256':sha(p.read_bytes()),'bytes':p.stat().st_size})
 credits['concreteSources'].append(q)
Path('out/R18-ROAD-PROVENANCE.json').write_text(json.dumps(credits,indent=2))
Path('out/old-exact-page-bindings.json').write_text(json.dumps({'packedIndexSHA256':sha((B/'texture-pages/index.json').read_bytes()),'oldGLBrawSHA256':sha(raw),'images':old},indent=2))
print('verified',len(old),'old actual packed records and pages;',len(maps),'new exact role resources')
