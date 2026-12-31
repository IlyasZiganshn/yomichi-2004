"""Regenerate compact, texture-free individual CC BY survey subjects directly from the two official Kyoto B3DM tiles. Only the named public building and construction-year metadata survive."""
import argparse,sys,os,subprocess,json,struct,shutil,hashlib
from pathlib import Path
from urllib.request import Request,urlopen
args=argparse.ArgumentParser();args.add_argument('--baseline-work',type=Path,required=True);args.add_argument('--work',type=Path,required=True);args.add_argument('--tile-cache',type=Path);a=args.parse_args();B=a.baseline_work.resolve();O=a.work.resolve();D=Path(__file__).resolve().parent.parent;assert O!=D and not O.is_relative_to(D);O.mkdir(exist_ok=True,parents=True);sys.path.insert(0,str(B));import plateau_extract as pe
from plateau_extract import data,Writer,bounds,rmat,np
pe.PS=O
def sha(f):
 h=hashlib.sha256()
 with f.open('rb')as a:
  for b in iter(lambda:a.read(262144),b''):h.update(b)
 return h.hexdigest()
for path in sorted((D/'survey-meshes').glob('*.json')):
 j=json.loads(path.read_text());assert j['license']=='CC BY 4.0' and j['year_of_construction']<2004 and j['source'].startswith('https://assets.cms.plateau.reearth.io/assets/')
 k=j['id'].split('__')[0];raw=O/(k+'.b3dm');gltf=raw.with_suffix('.glb');tc=(a.tile_cache/raw.name if a.tile_cache else None)
 if not raw.exists():
  if tc and tc.exists():assert sha(tc)==j['input_b3dm_sha256'];raw.symlink_to(tc.resolve())
  else:
   temp=raw.with_suffix('.part')
   with urlopen(Request(j['source'],headers={'User-Agent':'Yomichi verified PLATEAU source repro'}),timeout=120) as ins,temp.open('wb')as out:shutil.copyfileobj(ins,out)
   assert sha(temp)==j['input_b3dm_sha256'];temp.replace(raw)
 assert raw.stat().st_size==j['input_bytes'] and sha(raw)==j['input_b3dm_sha256']
 with raw.open('rb')as r:
  header=r.read(28);assert header[:4]==b'b3dm';v,length,ft,fb,bt,bb=struct.unpack_from('<6I',header,4);assert v==1 and length==j['input_bytes'];r.seek(28+ft+fb+bt+bb)
  with gltf.open('wb')as f:shutil.copyfileobj(r,f)
 (O/(k+'-tile.json')).write_text(json.dumps({'url':j['source'],'lat':j['tile_latitude'],'lon':j['tile_longitude']}))
 subprocess.run(['node',str(B/'plateau-draco.cjs'),str(gltf)],check=True)
 g,allm,years,bt,td=data(gltf);tag=j['group_id'];assert int(years[tag])==j['year_of_construction'] and bt['gml_id'][tag]==j['subject_gml_id'];R=rmat(-j['local_rotation_deg']);ms=[{**q,'P':q['P']@R.T,'N':q['N']@R.T}for q in allm[tag]];lo,hi=bounds(ms);c=(lo+hi)/2;c[1]=lo[1];w=Writer()
 for i,q in enumerate(ms):
  q['P']-=c;q['col']=None;q['uv']=np.zeros_like(q['uv']);mn=g.j['materials'][q['m']].get('name','Survey surface '+str(q['m']));w.j['materials'].append({'name':mn,'pbrMetallicRoughness':{'baseColorFactor':[.58,.57,.53,1],'metallicFactor':0,'roughnessFactor':.9}});w.prim(i,[q])
 f=O/j['normalized_mesh'];w.save(f);assert sha(f)==j['normalized_sha256']==sha(D/'survey-meshes'/f.name);print(j['year_of_construction'],j['subject_gml_id'],'original tile to normalized geometry SHA256 PASS',sha(f))
