"""Offline optical ABI: unpack the *shipped* transforms, triangle UVs, vertex normals,
vertex colours and alpha/material maps for the neighbourhood capture. No external dependencies
at runtime; the intermediate material tables and BVH are not sent to the browser.
"""
from pathlib import Path
import sys,struct,json,math,gzip,io,hashlib,collections
from urllib.parse import urlsplit,unquote
from functools import lru_cache
import numpy as np
from PIL import Image
from road_optical import source_receipt as road_receipt
from lighting_profile import pack as pack_profile
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'infra'))
from models import av
def mat(node):
 if 'matrix' in node:return np.asarray(node['matrix'],dtype=float).reshape(4,4).T
 m=np.eye(4);m[:3,:3]=Rotation.from_quat(node.get('rotation',[0,0,0,1])).as_matrix()@np.diag(node.get('scale',[1,1,1]));m[:3,3]=node.get('translation',[0,0,0]);return m
FACE=np.dtype([('mi','<i4'),('uv','<f4',(2,3,2)),('col','u1',(3,4)),('norm','i1',(3,4))]);assert FACE.itemsize==76
oldD=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')]); wb=struct.Struct('<6i16f'); binding=struct.Struct('<4i6f')

def run(d,out,site_root=None,legacy_mask=None,edge_profiles=()):
 d,out=Path(d).resolve(),Path(out).resolve();root=Path(site_root or d).resolve();out.mkdir(exist_ok=True,parents=True);crc=hashlib.sha256();matbins=[];imgs=[];counts=collections.Counter();names=[];logs={};files={};decoded_models={};alpha_sources={};image_ids={};source_mask=[]
 def local(base,uri):
  q=urlsplit(uri)
  if q.scheme or q.netloc:raise ValueError('Nonlocal asset URL '+uri)
  p=(base/unquote(q.path)).resolve();p.relative_to(root);return p
 def sha(b):return hashlib.sha256(b).hexdigest()
 def key(path):return path.resolve().relative_to(root).as_posix()

 def hashed(path):
  path=path.resolve();data=path.read_bytes();k=key(path);h=sha(data)
  if k in files:assert files[k]==h,('input changed during capture',k)
  else:files[k]=h;crc.update(k.encode()+b'\0'+bytes.fromhex(h))
  return data
 def fold(x):return json.loads(hashed(x))
 def addimg(im,scale=256):
  # Map footprint at this probe resolution: preserve the unassociated alpha mask
  # independently of radiance, and never gamma-correct ORM/normal bytes.
  im=im.convert('RGBA');n=im.size;ratio=min(1,scale/max(n));im=im.resize((max(1,round(n[0]*ratio)),max(1,round(n[1]*ratio))),Image.Resampling.BOX)if ratio<1 else im
  payload=struct.pack('<II',*im.size)+im.tobytes();h=sha(payload)
  if h in image_ids:return image_ids[h]
  idx=len(imgs);imgs.append(payload);image_ids[h]=idx;return idx
 def ref(ix=-1,uv=0,ws=10497,wt=10497,sc=(1,1),rot=0,off=(0,0)):
  if uv not in (0,1):raise ValueError(f'Unshipped UV set {uv}')
  return binding.pack(ix,uv,ws,wt,sc[0]*math.cos(rot),-sc[1]*math.sin(rot),off[0],sc[0]*math.sin(rot),sc[1]*math.cos(rot),off[1])
 def mkt(name,alpha,double,foliage,unlit,legacy,tile,base,em,r,m,ns,cut,ior,mean,refs,opticalDepth=0.):
  a=wb.pack(alpha,int(double),int(foliage),int(unlit),legacy,tile,*base,*em,r,m,ns,cut,ior,*mean,opticalDepth)
  assert len(refs)==4;matbins.append(a+b''.join(refs));names.append(name);return len(matbins)-1
 with (out/'mixed.f32').open('wb') as tf,(out/'face-info.bin').open('wb') as ff:
  def write(pos,meta):
   z=np.empty((len(pos),12),dtype='<f4');z[:,:9]=pos.reshape(-1,9);z[:,9:]=.5 # all optical properties are looked up from the matched sidecar
   z.tofile(tf);meta.tofile(ff)
  w=fold(d/'world.json');raw=gzip.decompress(hashed(d/'scene.bin.gz'));native=np.frombuffer(raw,dtype=oldD).reshape(-1,3);native_sha=sha(raw);keep=native['flag'][:,0]!=-1
  if legacy_mask:
   aux=Path(legacy_mask).read_bytes();mask_sha=sha(aux)
   try:
    val=json.loads(aux)
    if isinstance(val,dict):
     if 'sceneUncompressedSHA256'in val:assert val['sceneUncompressedSHA256']==native_sha,'legacy mask scene SHA mismatch'
     if 'sourceSha'in val:assert val['sourceSha']==w['sourceSha'],'legacy mask source SHA mismatch'
     source_mask=val.get('ids',val.get('faceIndices',val.get('faces',[])))
    else:source_mask=val
   except json.JSONDecodeError:source_mask=[int(v)for v in aux.split()]
   source_mask=sorted(set(map(int,source_mask)));assert all(0<=x<len(native)for x in source_mask)
   keep[source_mask]=False
  else:mask_sha=None
  ids=np.cumsum(keep)-1;moving_old=[i for i in range(204320,min(204392,len(keep))) if keep[i]];moving_ids=[int(ids[i])for i in moving_old]
  (out/'moving-native-triangles.txt').write_text(''.join(str(i)+'\n'for i in moving_ids))
  base=native[keep];C={};matbase=np.zeros(len(base),dtype=np.int32)
  for k,t in np.unique(np.c_[base['flag'][:,0],base['tile'][:,0]].astype(int),axis=0):
   a=3 if k==1 else 1 if k==2 and t>=8 else 0
   if a==1 and t not in C:C[t]=addimg(Image.open(io.BytesIO(hashed(d/'maps'/f'{t}-c.webp'))))
   mi=mkt(f'Aki {t}:{k}',a,True,k==2,False,int(k),int(t),[1]*4,[0]*3,1,0,.64,.5,1.52,w['averages'][t],[ref(C[t]) if a==1 else ref(),ref(),ref(),ref()]);matbase[(base['flag'][:,0]==k)&(base['tile'][:,0]==t)]=mi
  f=np.zeros(len(base),dtype=FACE);f['mi']=matbase;f['uv'][:,0]=base['uv'];f['col'][:,:,:3]=base['c'];f['col'][:,:,3]=255;f['norm'][:,:,:3]=base['n'];write(base['p'],f);counts['legacy']=len(f);del f,base,raw,native
  doc=fold(d/'imports/placements.json')
  glass_ref=doc['glassRegistry'];glass_path=local(d/'imports',glass_ref['url']);glass_bytes=hashed(glass_path);glass_sha=sha(glass_bytes);glass_registry=json.loads(glass_bytes);assert glass_ref['version']==glass_registry['version']==1 and glass_sha==glass_ref['sha256'] and len(glass_registry['models'])==23;glass_used=set()
  @lru_cache(maxsize=8)
  def group(path):
   return hashed(path)
  bymodel=collections.defaultdict(list)
  for q in doc['instances']:bymodel[q['model']].append(q)
  for model in doc['models']:
   path=local(d/'imports',model['url']);packed=hashed(path);raw=gzip.decompress(packed) if packed[:2]==b'\x1f\x8b' else packed
   digest=sha(raw);assert digest==model['sourceSha256'],(model['id'],'decoded GLB hash',digest,model['sourceSha256'])
   if 'decodedBytes'in model:assert len(raw)==model['decodedBytes'],model['id']
   if 'transferBytes'in model:assert len(packed)==model['transferBytes'],model['id']
   decoded_models[model['id']]=digest;n=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+n]);b=memoryview(raw)[28+n:];ims={};local_materials=[]
   from glass_registry import apply_registry
   new_clear=apply_registry(model['id'],digest,j,glass_registry)
   if new_clear:glass_used.add(model['id'])
   def mapped(info):
    if not info:return ref()
    tex=j['textures'][info['index']];i=tex.get('extensions',{}).get('EXT_texture_webp',{}).get('source',tex.get('source'));im=j['images'][i];sam=j.get('samplers',[])[tex['sampler']] if 'sampler'in tex else {}
    if i not in ims:
     if 'bufferView'in im:
      bv=j['bufferViews'][im['bufferView']];start=bv.get('byteOffset',0);payload=bytes(b[start:start+bv['byteLength']])
     elif 'uri'in im:
      ip=local(path.parent,im['uri']);fallback=im.get('extras',{}).get('yomichiFallback')
      if fallback:
       g=group(ip);assert sha(g)==fallback['groupSha256'] and len(g)==fallback['groupBytes'],ip
       off=fallback['offset'];payload=g[off:off+fallback['packedBytes']];assert sha(payload)==fallback['sha256'],(model['id'],i,'fallback image SHA')
      else:
       payload=hashed(ip);rid=im.get('extras',{}).get('yomichiRaster',{}).get('id')
       if rid:assert sha(payload)==rid,(model['id'],i,'shared raster SHA')
     else:raise ValueError((model['id'],i,'invalid image'))
     alpha_sources[model['id']+':'+str(i)]={'sha256':sha(payload),'bytes':len(payload)}
     ims[i]=addimg(Image.open(io.BytesIO(payload)))
    tr=info.get('extensions',{}).get('KHR_texture_transform',{});return ref(ims[i],tr.get('texCoord',info.get('texCoord',0)),sam.get('wrapS',10497),sam.get('wrapT',10497),tr.get('scale',(1,1)),tr.get('rotation',0),tr.get('offset',(0,0)))
   for x in j.get('materials',[])+[{}]:
    base=x.get('pbrMetallicRoughness',{});ext=x.get('extensions',{});em=np.array(x.get('emissiveFactor',[0]*3))*ext.get('KHR_materials_emissive_strength',{}).get('emissiveStrength',1);a={'MASK':1,'BLEND':2}.get(x.get('alphaMode'),0);nt=x.get('normalTexture',{});name=x.get('name','');ior=ext.get('KHR_materials_ior',{}).get('ior',1.5);tau=0.;tag=x.get('extras',{}).get('yomichiDielectric');
    if tag:
     from thin_glass import verify_tag
     ior,tau=new_clear[name] if name in new_clear else verify_tag(model['id'],x);a=4
    local_materials.append(mkt(model['id']+':'+name,a,x.get('doubleSided',False),a==1 and model['id'].startswith('nature-'),'KHR_materials_unlit'in ext,-1,-1,base.get('baseColorFactor',[1]*4),em,base.get('roughnessFactor',1),base.get('metallicFactor',1),nt.get('scale',1),x.get('alphaCutoff',.5),ior,[1]*3,[mapped(base.get('baseColorTexture')) if a in (1,2) else ref(),ref(),ref(),ref()],tau))
   def chunks(i,parent):
    node=j['nodes'][i];nt=parent@mat(node)
    for c in node.get('children',[]):yield from chunks(c,nt)
    for p in j['meshes'][node['mesh']]['primitives'] if 'mesh'in node else []:
     at=p['attributes'];verts=av(j,b,at['POSITION']);idx=av(j,b,p['indices']).reshape(-1).astype('int32') if 'indices'in p else np.arange(len(verts));mode=p.get('mode',4)
     if mode==4:idx=idx.reshape(-1,3)
     elif mode==5:
      idx=np.stack([idx[:-2],idx[1:-1],idx[2:]],-1);idx[1::2,:2]=idx[1::2,1::-1].copy()
     elif mode==6:idx=np.stack([np.repeat(idx[0],len(idx)-2),idx[1:-1],idx[2:]],-1)
     else:raise ValueError(mode)
     meta=np.zeros(len(idx),dtype=FACE);meta['mi']=local_materials[p.get('material',-1)];meta['col']=255
     for key in [0,1]:
      if 'TEXCOORD_'+str(key) in at:meta['uv'][:,key]=av(j,b,at['TEXCOORD_'+str(key)])[idx]
     if 'COLOR_0' in at:
      col=av(j,b,at['COLOR_0']); meta['col'][:,:,:col.shape[1]]=np.round(np.clip(col[idx],0,1)*255).astype('u1')
     yield nt,verts,idx,av(j,b,at['NORMAL']) if 'NORMAL' in at else None,meta
   geom=[]
   for i in j['scenes'][j.get('scene',0)]['nodes']:geom.extend(chunks(i,np.eye(4)))
   for q in bymodel[model['id']]:
    if 'matrix'in q:M=mat(q)
    else:
     a=q.get('yaw',0)/2;sc=q.get('scale',1);M=mat({'translation':q.get('position',[0]*3),'rotation':q.get('quaternion',[0,math.sin(a),0,math.cos(a)]),'scale':[sc]*3 if np.isscalar(sc)else sc})
    for nt,P,ids,norm,orig in geom:
     X=M@nt;S=X[:3,:3];qscale=float(np.max(np.linalg.norm(S,axis=0)));assert qscale>0 and np.isfinite(qscale);det=np.linalg.det(S/qscale);assert np.isfinite(det) and abs(det)>1e-12,(model['id'],'ill-conditioned world matrix');pos=(P@S.T+X[:3,3])[ids];f=orig.copy()
     if norm is not None:
      normal=norm@np.linalg.inv(S);normal/=np.maximum(1e-10,np.linalg.norm(normal,axis=1,keepdims=True));f['norm'][:,:,:3]=np.round(normal[ids]*127).astype('i1')
     if det<0:pos=pos[:,[0,2,1]];f['uv']=f['uv'][:,:,[0,2,1],:];f['col']=f['col'][:,[0,2,1]];f['norm']=f['norm'][:,[0,2,1]]
     write(pos,f);counts[model['id']]+=len(pos)
  edge_report=None
  if edge_profiles:
   edge_path=root/'edge-scene.bin.gz';edge_packed=hashed(edge_path);edge_raw=gzip.decompress(edge_packed)
   magic,num,stride,opaque=struct.unpack_from('<4I',edge_raw);assert magic==0x32444559 and stride==16 and num%3==opaque%3==0 and 0<opaque<=num and len(edge_raw)==16+num*64
   edge=np.frombuffer(edge_raw,'<f4',offset=16).reshape(-1,3,16)
   tri=edge[:opaque//3];tile=tri[:,0,11].round().astype(int);assert np.all(tri[:,:,11].round().astype(int)==tile[:,None])
   ny=tri[:,:,4];assert not np.any((tile==7)&(ny.min(1)<=.85)&(ny.max(1)>.85)),'edge tile7 depth discard needs hit interpolation'
   depth=(tile!=1)&~((tile==7)&(ny.min(1)>.85))
   p=tri[:,:,:3].astype(float);lo=p.min(1);hi=p.max(1);n=hi[:,1]>=-.30
   regions=[(8,4,68,36),(-23,-74,15,-35),(-46,14,15.5,60.5)]
   union=np.zeros(len(tri),bool);per=[]
   # Entire continuous solar disk bound, deliberately conservative around finite sampled rays.
   # The directional angular deviation component bound 2sin(r/2) encloses every sample.
   for prof_path in edge_profiles:
    prof=json.loads(Path(prof_path).read_text());D=np.asarray(prof['solarDirection']);rad=float(prof['solarDiskRadiusRad']);e=2*math.sin(rad/2)
    assert D[1]>e,'solar disk crosses/below horizon; exact direct profile required'
    slopes=[]
    for k in [0,2]:
     quot=[(D[k]+a*e)/(D[1]+b*e)for a in [-1,1]for b in [-1,1]];slopes.append([min(quot),max(quot)])
    d0=np.maximum(0,lo[:,1]-.8);d1=np.maximum(0,hi[:,1]+.30)
    bounds=[]
    for k,(s0,s1) in zip([0,2],slopes):
     pr=np.stack([d0*s0,d0*s1,d1*s0,d1*s1],axis=1)
     bounds.append((lo[:,k]-pr.max(1)-.015,hi[:,k]-pr.min(1)+.015))
    hit=np.zeros(len(tri),bool)
    for X0,Z0,X1,Z1 in regions:
     hit|=(bounds[0][0]<=X1)&(bounds[0][1]>=X0)&(bounds[1][0]<=Z1)&(bounds[1][1]>=Z0)
    hit&=depth&n
    union|=hit;per.append({'profile':prof['kind'],'sourceSHA256':sha(Path(prof_path).read_bytes()),'solarDiskSlopeBoundsXZ':slopes,'potentialCasters':int(hit.sum())})
   # Static source edge depth pass disables cull, includes only opaque prefix; clear-glass
   # suffix deliberately omitted to match source depth semantics. Alpha foliage uses
   # exactly the same source native texture layer alpha as edgeDepthFS.
   selected=np.where(union)[0];ec={};mids={}
   for k in np.unique(tile[selected]):
    if k in (8,10,23):
     ip=root/'maps'/f'{k}-c.webp';payload=hashed(ip);ec[k]=addimg(Image.open(io.BytesIO(payload)));alpha_sources['edge-native-tile:'+str(k)]={'sha256':sha(payload),'bytes':len(payload)}
    a=1 if k in (8,10,23)else 0
    mids[k]=mkt('edge-static-tile:'+str(k),a,True,a==1,False,-1,-1,[1]*4,[0]*3,1,0,1,.5,1.5,[1]*3,[ref(ec[k]) if a else ref(),ref(),ref(),ref()])
   selected_tri=tri[selected];emeta=np.zeros(len(selected),dtype=FACE);emeta['mi']=[mids[int(k)] for k in tile[selected]];emeta['uv'][:,0]=selected_tri[:,:,6:8];emeta['col']=255
   nn=selected_tri[:,:,3:6];nn=nn/np.maximum(1e-10,np.linalg.norm(nn,axis=2,keepdims=True));emeta['norm'][:,:,:3]=np.round(np.clip(nn,-1,1)*127).astype('i1')
   write(selected_tri[:,:,:3],emeta);counts['edge-static-potential-casters']=len(selected)
   edge_report={'sha256':sha(edge_packed),'decodedSHA256':sha(edge_raw),'allTriangles':num//3,'opaquePrefixTriangles':opaque//3,'eligibleDepthCasterTriangles':int(depth.sum()),'excludedOpaqueNonCasterTiles':int((~depth).sum()),'excludedGlassSuffixTriangles':(num-opaque)//3,'selectedUnionTriangles':len(selected),'excludedByConservativeSeparation':int(depth.sum()-len(selected)),'selectedIndicesSHA256':sha(selected.astype('<u4').tobytes()),'profileBounds':per,'projection':'Conservative AABB over every direction in continuous physical solar disk and receiver y[-.30,.8]; only exact original opaque prefix caster geometry, tile1 and tile7 upward discarded per depth shader; static time zero alpha-cutout source layer tiles 8,10,23; no glass suffix. Margin 15mm includes ray bias.'}
   (out/'edge-caster-receipt.json').write_text(json.dumps(edge_report,indent=2))
 with (out/'optical-materials.bin').open('wb') as f:f.write(struct.pack('<4I',0x324d484b,len(matbins),len(imgs),sum(counts.values()))+b''.join(matbins));[f.write(i) for i in imgs]
 # Direct visibility never samples the BRDF or road albedo, but preserve source lock.
 try:road=road_receipt(d)
 except AssertionError as err:
  # Direct visibility ray uses no BRDF/road surface sampling. Current shader may
  # legitimately change after prior optical contract. Record actual new source
  # hashes and preserve the prior contract, not a false matched road proof.
  rr=d/'materials/road';old_contract=json.loads((rr/'NATIVE-CONTRACT.json').read_text()) if (rr/'NATIVE-CONTRACT.json').exists()else None
  road={'directOnlyNoRoadBsdfDependency':True,'priorRoadContractMismatch':str(err),'priorContract':old_contract,'actualShaderSHA256':sha((d/'day-road.mjs').read_bytes()),'actualMapSHA256':{p.name:sha(p.read_bytes())for p in sorted(rr.glob('*.webp'))}}
 profile=pack_profile(d,out,hashed);sky_bytes=hashed(d/'sky-angular.bin.gz');sky_raw=gzip.decompress(sky_bytes)
 assert profile is not None
 sky=np.frombuffer(sky_raw,'<f2').reshape(48,96,4)[:,:,:3]
 (out/'capture-sky.bin').write_bytes(struct.pack('<3I',0x31594b53,96,48)+sky.astype('<f4').tobytes())
 enc=lambda x:json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
 rows=[sha(enc({k:q[k]for k in ['model','position','scale','yaw','quaternion','matrix']if k in q}))for q in doc['instances']]
 legacy_maps={q.name:sha(q.read_bytes())for q in sorted((d/'maps').glob('*.webp'))}
 lock={'staticGLBs':decoded_models,'placedTransforms':sha(enc(sorted(rows))),'legacyTriangles':native_sha,'legacyMaps':legacy_maps,'baseCalibration':sha(enc(w['averages'])),'sky':sha(sky_raw),'measuredRoad':road,'lightingProfile':{k:v for k,v in profile.items()if k!='nativeWireSHA256'},'legacyExplicitMask':{'sha256':mask_sha,'faces':source_mask},'alphaImageSources':alpha_sources,'edgeCasterScope':edge_report}
 q=json.loads((d/'sky-display.json').read_text());lock['skyDisplay']=sha(gzip.decompress((d/q['bin']).read_bytes()));lock['skyDisplayLayout']=sha(enc(q))
 assert glass_used==set(glass_registry['models']);lock['glassRegistrySHA256']=glass_sha;canonical=sha(enc(lock));(out/'optical-lock.json').write_text(json.dumps({'canonicalGeometry':canonical,'components':lock},indent=2))
 j={'glassRegistrySHA256':glass_sha,'inputDigest':crc.hexdigest(),'measuredRoad':road,'lightingProfile':profile,'models':len(doc['models']),'instances':len(doc['instances']),'materials':len(matbins),'maps':len(imgs),'triangles':sum(counts.values()),'byModel':dict(counts),'materialNames':names,'maxMapDimension':256,'canonicalGeometry':canonical,'inputFilesSHA256':files,'exactMovingNativeOldFaceIdsExcluded':moving_old,'movingNativePackedIndices':moving_ids,'explicitLegacyMask':{'sha256':mask_sha,'faces':source_mask},'directOnly':True,'alphaSources':alpha_sources,'edgeCasterScope':edge_report};(out/'capture-input.json').write_text(json.dumps(j,ensure_ascii=False,indent=1));print('Packed measured town',j['triangles'],'faces',j['materials'],'surface models',len(imgs),'sampled maps,key',j['inputDigest'][:16],flush=True);return j
if __name__=='__main__':
 import argparse
 cli=argparse.ArgumentParser();cli.add_argument('dist',type=Path);cli.add_argument('out',type=Path);cli.add_argument('--site-root',type=Path);cli.add_argument('--legacy-mask',type=Path);cli.add_argument('--edge-profile',type=Path,action='append',default=[]);q=cli.parse_args();run(q.dist,q.out,q.site_root,q.legacy_mask,q.edge_profile)
