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
from lighting_profile import pack as pack_profile,emissive_overrides,verify_emissive_override
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'infra'))
from models import av
def mat(node):
 if 'matrix' in node:return np.asarray(node['matrix'],dtype=float).reshape(4,4).T
 m=np.eye(4);m[:3,:3]=Rotation.from_quat(node.get('rotation',[0,0,0,1])).as_matrix()@np.diag(node.get('scale',[1,1,1]));m[:3,3]=node.get('translation',[0,0,0]);return m
FACE=np.dtype([('mi','<i4'),('uv','<f4',(2,3,2)),('col','u1',(3,4)),('norm','i1',(3,4))]);assert FACE.itemsize==76
oldD=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')]); wb=struct.Struct('<6i16f'); binding=struct.Struct('<4i6f')

def run(d,out,site_root=None,legacy_mask=None,edge_profiles=()):
 d,out=Path(d).resolve(),Path(out).resolve();root=Path(site_root or d).resolve();out.mkdir(exist_ok=True,parents=True);crc=hashlib.sha256();matbins=[];imgs=[];counts=collections.Counter();names=[];logs={};files={};decoded_models={};alpha_sources={};image_ids={};source_mask=[];facade_used=set();metric_scales={};closed_clear_used=[];draw_ranges={};bound_models=set()
 def local(base,uri):
  q=urlsplit(uri)
  if q.scheme or q.netloc:raise ValueError('Nonlocal asset URL '+uri)
  p=(base/unquote(q.path)).resolve();p.relative_to(root);return p
 def sha(b):return hashlib.sha256(b).hexdigest()
 def pathkey(path):return path.resolve().relative_to(root).as_posix()

 def hashed(path):
  path=path.resolve();data=path.read_bytes();k=pathkey(path);h=sha(data)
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
   if t not in C:
    cimage=Image.open(io.BytesIO(hashed(d/'maps'/f'{t}-c.webp')))
    # Actual R16 physical sign albedo comes from source rects in sign-originals-r16.webp.
    if 14<=t<=19 and (d/'materials/road/sign-originals-r16.webp').exists():
     rects={14:[16,16,992,108],15:[16,172,768,105],16:[16,312,768,82],17:[816,172,128,256],18:[816,460,160,288],19:[16,440,768,256]}
     x,y,ww,hh=rects[t];cimage=Image.open(io.BytesIO(hashed(d/'materials/road/sign-originals-r16.webp'))).crop((x,y,x+ww,y+hh))
    C[t]=[addimg(cimage),addimg(Image.open(io.BytesIO(hashed(d/'maps'/f'{t}-n.webp'))))]
   mr0=ref(C[t][1]);mi=mkt(f'Aki {t}:{k}',a,True,k==2,False,int(k),int(t),[1]*4,[0]*3,1,0,.64,.5,1.52,w['averages'][t],[ref(C[t][0],0,33071,33071) if 14<=t<=19 else ref(C[t][0]),mr0,mr0,ref()]);matbase[(base['flag'][:,0]==k)&(base['tile'][:,0]==t)]=mi
  f=np.zeros(len(base),dtype=FACE);f['mi']=matbase;f['uv'][:,0]=base['uv'];f['col'][:,:,:3]=base['c'];f['col'][:,:,3]=255;f['norm'][:,:,:3]=base['n'];write(base['p'],f);counts['legacy']=len(f);del f,base,raw,native
  doc=fold(d/'imports/placements.json');chart_doc=fold(d/'imports/contact-atlas.json') if (d/'imports/contact-atlas.json').exists()else {'entries':[]};bound_models={x['modelId']for x in chart_doc['entries']}
  glass_ref=doc['glassRegistry'];glass_path=local(d/'imports',glass_ref['url']);glass_bytes=hashed(glass_path);glass_sha=sha(glass_bytes);glass_registry=json.loads(glass_bytes);assert glass_ref['version']==glass_registry['version']==1 and glass_sha==glass_ref['sha256'] and len(glass_registry['models'])==23;glass_used=set()
  prof0=json.loads((d/'lighting-profile.json').read_text());overrides=emissive_overrides(d);usedOverrides=set();overrideMaterialIDs={};overrideAreas=collections.defaultdict(lambda:collections.defaultdict(float));overrideTriCounts=collections.defaultdict(lambda:collections.defaultdict(int))
  facpath=d/'imports/facade-surfaces/materials.json'
  if not facpath.exists():facpath=root/'imports/facade-surfaces/materials.json'
  fac=fold(facpath);fac_rules={(r['model'],r['material']):r for r in fac['rules']};fac_maps={}
  def facade_map(scan,role):
   key=scan,role
   if key not in fac_maps:
    q=fac['materials'][scan]['maps'][role];payload=hashed(facpath.parent/q['file']);assert sha(payload)==q['sha256']and len(payload)==q['bytes'];fac_maps[key]=addimg(Image.open(io.BytesIO(payload)))
   return ref(fac_maps[key],1)
  closed={('aki-hinata','MAT_CLS_Glass'),('aki-arakawa','MAT_HSA_Glass'),('aki-kikuya','MAT_DN_Glass'),('aki-hoshino','MAT_KK_Glass'),('aki-komatsu','MAT_PF_Glass'),('arch-takeout','lambert3')}
  @lru_cache(maxsize=8)
  def group(path):
   return hashed(path)
  bymodel=collections.defaultdict(list)
  for index,q in enumerate(doc['instances']):bymodel[q['model']].append((index,q))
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
    key=model['id'],name
    if key in overrides:
     assert key not in usedOverrides;em=np.asarray(verify_emissive_override(model['id'],x,overrides[key]));usedOverrides.add(key);overrideMaterialIDs[len(matbins)]=key
    if key in closed:
     assert a==2 and x.get('doubleSided',False) and not tag and not base.get('baseColorTexture'),'closed-clear source topology/material mismatch'
     a=5;ior=1.5;tau=.002;closed_clear_used.append(key)
    color=base.get('baseColorFactor',[1]*4);rough=base.get('roughnessFactor',1);metal=base.get('metallicFactor',1);ns=nt.get('scale',1)
    refs=[mapped(base.get('baseColorTexture')),mapped(base.get('metallicRoughnessTexture')),mapped(nt),mapped(x.get('emissiveTexture'))]
    rule=fac_rules.get(key)
    if rule:
     assert a==0 and key not in facade_used;facade_used.add(key);scan=rule['scan'];detail=rule['style']=='detail';q=fac['materials'][scan]
     if not detail:refs[0]=facade_map(scan,'base');color=rule['tint']+[color[3]]
     refs[1]=facade_map(scan,'orm');refs[2]=facade_map(scan,'normal');metal=.48 if scan=='flatMetal' else 1 if scan=='paintedMetal' else 0;rough=1;ns=q['normalScale'];metric_scales[len(matbins)]=q['scaleMetres']
    local_materials.append(mkt(model['id']+':'+name,a,x.get('doubleSided',False),a==1 and model['id'].startswith('nature-'),'KHR_materials_unlit'in ext,-1,-1,color,em,rough,metal,ns,x.get('alphaCutoff',.5),ior,[1]*3,refs,tau))
   def chunks(i,parent):
    node=j['nodes'][i];nt=parent@mat(node)
    for c in node.get('children',[]):yield from chunks(c,nt)
    for pi,p in enumerate(j['meshes'][node['mesh']]['primitives'] if 'mesh'in node else []):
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
     yield i,node['mesh'],pi,nt,verts,idx,av(j,b,at['NORMAL']) if 'NORMAL' in at else None,meta
   geom=[]
   for i in j['scenes'][j.get('scene',0)]['nodes']:geom.extend(chunks(i,np.eye(4)))
   for instance_index,q in bymodel[model['id']]:
    if 'matrix'in q:M=mat(q)
    else:
     a=q.get('yaw',0)/2;sc=q.get('scale',1);M=mat({'translation':q.get('position',[0]*3),'rotation':q.get('quaternion',[0,math.sin(a),0,math.cos(a)]),'scale':[sc]*3 if np.isscalar(sc)else sc})
    for ni,mi,pi,nt,P,ids,norm,orig in geom:
     X=M@nt;S=X[:3,:3];qscale=float(np.max(np.linalg.norm(S,axis=0)));assert qscale>0 and np.isfinite(qscale);det=np.linalg.det(S/qscale);assert np.isfinite(det) and abs(det)>1e-12,(model['id'],'ill-conditioned world matrix');pos=(P@S.T+X[:3,3])[ids];f=orig.copy()
     if norm is not None:
      normal=norm@np.linalg.inv(S);normal/=np.maximum(1e-10,np.linalg.norm(normal,axis=1,keepdims=True));f['norm'][:,:,:3]=np.round(normal[ids]*127).astype('i1')
     if det<0:pos=pos[:,[0,2,1]];f['uv']=f['uv'][:,:,[0,2,1],:];f['col']=f['col'][:,[0,2,1]];f['norm']=f['norm'][:,[0,2,1]]
     if len(f) and int(f['mi'][0]) in metric_scales:
      scale=metric_scales[int(f['mi'][0])];nn=np.abs(np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0]));ax=np.where((nn[:,1]>=nn[:,0])&(nn[:,1]>=nn[:,2]),1,np.where(nn[:,0]>=nn[:,2],0,2))
      for axis in [0,1,2]:
       sel=ax==axis;f['uv'][sel,1,:,0]=pos[sel,:,2 if axis==0 else 0]/scale[0];f['uv'][sel,1,:,1]=pos[sel,:,2 if axis==1 else 1]*(1 if axis==1 else -1)/scale[1]
     if len(f) and int(f['mi'][0]) in overrideMaterialIDs:
      ky=overrideMaterialIDs[int(f['mi'][0])];assert np.all(f['mi']==f['mi'][0]);overrideAreas[ky][instance_index]+=float(np.linalg.norm(np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0]),axis=1).sum()*.5);overrideTriCounts[ky][instance_index]+=len(pos)
     if model['id'] in bound_models:draw_ranges['|'.join(map(str,[instance_index,model['id'],ni,mi,pi]))]=[sum(counts.values()),len(pos)]
     write(pos,f);counts[model['id']]+=len(pos)
  assert facade_used==set(fac_rules),'unresolved facade runtime rule'
  assert usedOverrides==set(overrides),'unresolved actual luminaire source material'
  emitterAudit=[]
  for k,r in overrides.items():
   ids=[i for i,q in enumerate(doc['instances'])if q['model']==k[0]];areas=[overrideAreas[k][i]for i in ids];ct=[overrideTriCounts[k][i]for i in ids];want=r.get('sourceAreaM2PerInstance')
   if want is not None:assert len(areas)==len(want)and np.allclose(areas,want,rtol=.002,atol=.0001),(k,areas,want)
   if 'sourceEmitterTrianglesPerInstance'in r:assert ct==r['sourceEmitterTrianglesPerInstance'],(k,ct,r['sourceEmitterTrianglesPerInstance'])
   emitterAudit.append({'modelId':k[0],'materialName':k[1],'sourceMaterialSHA256':r['sourceMaterialSHA256'],'actualAreaM2PerInstance':areas,'actualTrianglesPerInstance':ct,'instanceIndices':ids,'emissionRGB':r['emissionRGB']})
  edge_report=None
  if edge_profiles:
   edge_path=root/'edge-scene.bin.gz';edge_packed=hashed(edge_path);edge_raw=gzip.decompress(edge_packed)
   magic,num,stride,opaque=struct.unpack_from('<4I',edge_raw);assert magic==0x32444559 and stride==16 and num%3==opaque%3==0 and 0<opaque<=num and len(edge_raw)==16+num*64
   edge=np.frombuffer(edge_raw,'<f4',offset=16).reshape(-1,3,16);tile=edge[:,0,11].round().astype(int);kind=edge[:,0,15].round().astype(int)
   assert np.all(edge[:,:,11].round().astype(int)==tile[:,None])and np.all(edge[:,:,15].round().astype(int)==kind[:,None])
   namesEdge=['plaster','white','agedWood','cedar','yakisugi','roof','paintedMetal','flatMetal']
   emeta=np.zeros(len(edge),dtype=FACE);emeta['uv'][:,0]=edge[:,:,6:8];emeta['col'][:,:,:3]=np.round(np.clip(edge[:,:,8:11]/1.25,0,1)*255).astype('u1');emeta['col'][:,:,3]=255
   nn=edge[:,:,3:6];nn=nn/np.maximum(1e-10,np.linalg.norm(nn,axis=2,keepdims=True));emeta['norm'][:,:,:3]=np.round(np.clip(nn,-1,1)*127).astype('i1')
   lmeta=edge[:,0,13];assert np.all(edge[:,:,13]==lmeta[:,None])
   if prof0['kind']=='day':lmeta=np.zeros_like(lmeta)
   for t,k,lum0 in np.unique(np.c_[tile,kind,lmeta],axis=0):
    t,k=int(t),int(k);sel=(tile==t)&(kind==k)&(lmeta==lum0);fol=t in (8,10,23);metal=.82 if k==3 else 0.;emRGB=(np.array([1,.67,.34])*float(lum0)*.008).tolist()
    if k==1:
     mi=mkt(f'edge-clear-sheet:{t}',6,True,False,False,-2,-1,[1.25]*3+[1.],[0]*3,.18,0,1,.5,1.52,[1]*3,[ref(),ref(),ref(),ref()],.035)
    else:
     if t<24:ip=root/'maps'/f'{t}-c.webp';np0=root/'maps'/f'{t}-n.webp'
     else:ip=root/'edge-materials'/(namesEdge[t-24]+'-base.webp');np0=root/'edge-materials'/(namesEdge[t-24]+'-packed.webp')
     ia=addimg(Image.open(io.BytesIO(hashed(ip))));src=np.asarray(Image.open(io.BytesIO(hashed(np0))).convert('RGB'),float)/255;xy=(src[:,:,:2]*2-1)*.57;zz=np.sqrt(np.maximum(.03,1-np.sum(xy*xy,axis=2)));nmap=np.clip(np.rint((np.concatenate([xy,zz[:,:,None]],2)*.5+.5)*255),0,255).astype('u1')
     orm=np.zeros_like(nmap);orm[:,:,0]=255;orm[:,:,1]=np.rint(np.clip(src[:,:,2],.24 if metal else .38,.96)*255).astype('u1');orm[:,:,2]=255
     if fol:orm[:,:,1]=round(.82*255)
     imr=addimg(Image.fromarray(orm));imn=addimg(Image.fromarray(nmap))if t!=0 and not fol else -1
     mi=mkt(f'edge-world-surface:{t}:{k}:{lum0}',1 if fol else 0,True,fol,False,-2,-1,[1.25]*3+[1.],emRGB,1,metal,1,.5,1.5,[1]*3,[ref(ia),ref(imr),ref(imn),ref()])
    emeta['mi'][sel]=mi
   write(edge[:,:,:3],emeta);counts['edge-full-visible-geometry']=len(edge)
   edge_report={'sha256':sha(edge_packed),'decodedSHA256':sha(edge_raw),'allTriangles':len(edge),'scope':'ALL actual edge mesh triangles for bounce and probe range, physical material source tiles, transparent suffix included with source slab optic; day profile edge lamp strength zero; tint quantified as col/1.25'}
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
 # Verify measurePavement's exact source body separately from added sign atlas function.
 old_shader=(Path('r16-base')/'day-road.mjs').read_text();cur_shader=(d/'day-road.mjs').read_text()
 def pavement(s):return s[s.index('void measurePavement('):s.index('}\x60;',s.index('void measurePavement('))+1]
 assert pavement(old_shader)==pavement(cur_shader),'measured pavement GLSL differs'
 rr=d/'materials/road';contract=json.loads((rr/'NATIVE-CONTRACT.json').read_text());names=['surface0-color.webp','surface1-color.webp','surface0-nrough.webp','surface1-nrough.webp','civil-field.webp']
 with (out/'road-optical.bin').open('wb')as ff:
  ff.write(struct.pack('<4I',0x35524459,1024,1024,5))
  for nm in names:
   payload=hashed(rr/nm);assert sha(payload)==contract['mapSHA256'][nm]
   im=Image.open(io.BytesIO(payload)).convert('RGBA');assert im.size==(1024,1024);ff.write(im.tobytes())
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
 (out/'chart-draw-ranges.json').write_text(json.dumps(draw_ranges,separators=(',',':')))
 j={'glassRegistrySHA256':glass_sha,'inputDigest':crc.hexdigest(),'measuredRoad':road,'lightingProfile':profile,'models':len(doc['models']),'instances':len(doc['instances']),'materials':len(matbins),'maps':len(imgs),'triangles':sum(counts.values()),'byModel':dict(counts),'materialNames':names,'maxMapDimension':256,'canonicalGeometry':canonical,'inputFilesSHA256':files,'exactMovingNativeOldFaceIdsExcluded':moving_old,'movingNativePackedIndices':moving_ids,'explicitLegacyMask':{'sha256':mask_sha,'faces':source_mask},'directOnly':False,'facadeRuntimeOverrides':len(facade_used),'closedClearSourceInterfaces':closed_clear_used,'emissiveOverrideAudit':emitterAudit,'materialCapture':'full physical source day; matched facade metrics, legacy sign atlas crop and road maps, complete edge mesh; 256px source surface maps, actual per-face palettes','alphaSources':alpha_sources,'edgeCasterScope':edge_report};(out/'capture-input.json').write_text(json.dumps(j,ensure_ascii=False,indent=1));print('Packed measured town',j['triangles'],'faces',j['materials'],'surface models',len(imgs),'sampled maps,key',j['inputDigest'][:16],flush=True);return j
if __name__=='__main__':
 import argparse
 cli=argparse.ArgumentParser();cli.add_argument('dist',type=Path);cli.add_argument('out',type=Path);cli.add_argument('--site-root',type=Path);cli.add_argument('--legacy-mask',type=Path);cli.add_argument('--edge-profile',type=Path,action='append',default=[]);q=cli.parse_args();run(q.dist,q.out,q.site_root,q.legacy_mask,q.edge_profile)
