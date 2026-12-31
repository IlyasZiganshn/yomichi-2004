"""Offline optical ABI: unpack the *shipped* transforms, triangle UVs, vertex normals,
vertex colours and alpha/material maps for the neighbourhood capture. No external dependencies
at runtime; the intermediate material tables and BVH are not sent to the browser.
"""
from pathlib import Path
import sys,struct,json,math,gzip,io,hashlib,collections
import numpy as np
from PIL import Image
from road_optical import pack as pack_road
from lighting_profile import pack as pack_profile,emissive_overrides,verify_emissive_override
from scipy.spatial.transform import Rotation
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'infra'))
from models import av
def mat(node):
 if 'matrix' in node:return np.asarray(node['matrix'],dtype=float).reshape(4,4).T
 m=np.eye(4);m[:3,:3]=Rotation.from_quat(node.get('rotation',[0,0,0,1])).as_matrix()@np.diag(node.get('scale',[1,1,1]));m[:3,3]=node.get('translation',[0,0,0]);return m
FACE=np.dtype([('mi','<i4'),('uv','<f4',(2,3,2)),('col','u1',(3,4)),('norm','i1',(3,4))]);assert FACE.itemsize==76
oldD=np.dtype([('p','<f4',3),('n','i1',3),('flag','i1'),('uv','<f4',2),('c','u1',3),('tile','u1')]); wb=struct.Struct('<6i16f'); binding=struct.Struct('<4i6f')

def run(d,out):
 d,out=Path(d),Path(out);out.mkdir(exist_ok=True,parents=True);crc=hashlib.sha256();matbins=[];imgs=[];counts=collections.Counter(); names=[]; logs={};overrides=emissive_overrides(d);usedOverrides={};overrideMaterialIDs={};overrideAreas=collections.defaultdict(lambda:collections.defaultdict(float));overrideTriCounts=collections.defaultdict(lambda:collections.defaultdict(int))
 def hashed(path):
  data=path.read_bytes();crc.update(path.relative_to(d).as_posix().encode()+b'\0'+hashlib.sha256(data).digest());return data
 def fold(x):return json.loads(hashed(x))
 def addimg(im,scale=256):
  # Map footprint at this probe resolution: preserve the unassociated alpha mask
  # independently of radiance, and never gamma-correct ORM/normal bytes.
  im=im.convert('RGBA');n=im.size;ratio=min(1,scale/max(n));im=im.resize((max(1,round(n[0]*ratio)),max(1,round(n[1]*ratio))),Image.Resampling.BOX)if ratio<1 else im
  idx=len(imgs);imgs.append(struct.pack('<II',*im.size)+im.tobytes());return idx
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
  w=fold(d/'world.json');raw=gzip.decompress(hashed(d/'scene.bin.gz'));base=np.frombuffer(raw,dtype=oldD).reshape(-1,3);base=base[base['flag'][:,0]!=-1];C={};matbase=np.zeros(len(base),dtype=np.int32)
  for k,t in np.unique(np.c_[base['flag'][:,0],base['tile'][:,0]].astype(int),axis=0):
   if t not in C:C[t]=[addimg(Image.open(io.BytesIO(hashed(d/'maps'/f'{t}-{ch}.webp'))))for ch in ['c','n']]
   a=3 if k==1 else 1 if k==2 and t>=8 else 0;mr0=ref(C[t][1]);mi=mkt(f'Aki {t}:{k}',a,True,k==2,False,int(k),int(t),[1]*4,[0]*3,1,0,.64,.5,1.52,w['averages'][t],[ref(C[t][0]),mr0,mr0,ref()]);matbase[(base['flag'][:,0]==k)&(base['tile'][:,0]==t)]=mi
  f=np.zeros(len(base),dtype=FACE);f['mi']=matbase;f['uv'][:,0]=base['uv'];f['col'][:,:,:3]=base['c'];f['col'][:,:,3]=255;f['norm'][:,:,:3]=base['n'];write(base['p'],f);counts['legacy']=len(f);del f,base,raw
  doc=fold(d/'imports/placements.json')
  for model in doc['models']:
   path=d/'imports'/model['url'];raw=hashed(path);raw=gzip.decompress(raw) if raw[:2]==b'\x1f\x8b' else raw;n=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+n]);b=memoryview(raw)[28+n:];ims={};local=[]
   def mapped(info):
    if not info:return ref()
    tex=j['textures'][info['index']];i=tex.get('extensions',{}).get('EXT_texture_webp',{}).get('source',tex.get('source'));im=j['images'][i];sam=j.get('samplers',[])[tex['sampler']] if 'sampler'in tex else {}
    if i not in ims:
     bv=j['bufferViews'][im['bufferView']];start=bv.get('byteOffset',0);ims[i]=addimg(Image.open(io.BytesIO(b[start:start+bv['byteLength']])))
    tr=info.get('extensions',{}).get('KHR_texture_transform',{});return ref(ims[i],tr.get('texCoord',info.get('texCoord',0)),sam.get('wrapS',10497),sam.get('wrapT',10497),tr.get('scale',(1,1)),tr.get('rotation',0),tr.get('offset',(0,0)))
   for x in j.get('materials',[])+[{}]:
    base=x.get('pbrMetallicRoughness',{});ext=x.get('extensions',{});em=np.array(x.get('emissiveFactor',[0]*3))*ext.get('KHR_materials_emissive_strength',{}).get('emissiveStrength',1);a={'MASK':1,'BLEND':2}.get(x.get('alphaMode'),0);nt=x.get('normalTexture',{});name=x.get('name','');ior=ext.get('KHR_materials_ior',{}).get('ior',1.5);tau=0.;tag=x.get('extras',{}).get('yomichiDielectric');
    if tag:
     from thin_glass import verify_tag
     ior,tau=verify_tag(model['id'],x);a=4
    overrideKey=(model['id'],name)
    if overrideKey in overrides:
     assert overrideKey not in usedOverrides,'ambiguous source luminaire material';em=np.asarray(verify_emissive_override(model['id'],x,overrides[overrideKey]));usedOverrides[overrideKey]=True;overrideMaterialIDs[len(matbins)]=overrideKey
    local.append(mkt(model['id']+':'+name,a,x.get('doubleSided',False),a==1 and model['id'].startswith('nature-'),'KHR_materials_unlit'in ext,-1,-1,base.get('baseColorFactor',[1]*4),em,base.get('roughnessFactor',1),base.get('metallicFactor',1),nt.get('scale',1),x.get('alphaCutoff',.5),ior,[1]*3,[mapped(base.get('baseColorTexture')),mapped(base.get('metallicRoughnessTexture')),mapped(nt),mapped(x.get('emissiveTexture'))],tau))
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
     meta=np.zeros(len(idx),dtype=FACE);meta['mi']=local[p.get('material',-1)];meta['col']=255
     for key in [0,1]:
      if 'TEXCOORD_'+str(key) in at:meta['uv'][:,key]=av(j,b,at['TEXCOORD_'+str(key)])[idx]
     if 'COLOR_0' in at:
      col=av(j,b,at['COLOR_0']); meta['col'][:,:,:col.shape[1]]=np.round(np.clip(col[idx],0,1)*255).astype('u1')
     yield nt,verts,idx,av(j,b,at['NORMAL']) if 'NORMAL' in at else None,meta
   geom=[]
   for i in j['scenes'][j.get('scene',0)]['nodes']:geom.extend(chunks(i,np.eye(4)))
   for instIndex,q in enumerate(doc['instances']):
    if q['model']!=model['id']:continue
    if 'matrix'in q:M=mat(q)
    else:
     a=q.get('yaw',0)/2;sc=q.get('scale',1);M=mat({'translation':q.get('position',[0]*3),'rotation':q.get('quaternion',[0,math.sin(a),0,math.cos(a)]),'scale':[sc]*3 if np.isscalar(sc)else sc})
    for nt,P,ids,norm,orig in geom:
     X=M@nt;S=X[:3,:3];qscale=float(np.max(np.linalg.norm(S,axis=0)));assert qscale>0 and np.isfinite(qscale);det=np.linalg.det(S/qscale);assert np.isfinite(det) and abs(det)>1e-12,(model['id'],'ill-conditioned world matrix');pos=(P@S.T+X[:3,3])[ids];f=orig.copy()
     if norm is not None:
      normal=norm@np.linalg.inv(S);normal/=np.maximum(1e-10,np.linalg.norm(normal,axis=1,keepdims=True));f['norm'][:,:,:3]=np.round(normal[ids]*127).astype('i1')
     if det<0:pos=pos[:,[0,2,1]];f['uv']=f['uv'][:,:,[0,2,1],:];f['col']=f['col'][:,[0,2,1]];f['norm']=f['norm'][:,[0,2,1]]
     if len(f) and int(f['mi'][0]) in overrideMaterialIDs:
      key=overrideMaterialIDs[int(f['mi'][0])];assert np.all(f['mi']==f['mi'][0]);overrideAreas[key][instIndex]+=float(np.linalg.norm(np.cross(pos[:,1]-pos[:,0],pos[:,2]-pos[:,0]),axis=1).sum()*.5);overrideTriCounts[key][instIndex]+=len(pos)
     write(pos,f);counts[model['id']]+=len(pos)
 with (out/'optical-materials.bin').open('wb') as f:f.write(struct.pack('<4I',0x324d484b,len(matbins),len(imgs),sum(counts.values()))+b''.join(matbins));[f.write(i) for i in imgs]
 assert set(usedOverrides)==set(overrides),'Missing exact source luminaire material override'
 audit=[]
 for key,r in overrides.items():
  indices=[i for i,q in enumerate(doc['instances'])if q['model']==key[0]];actual=[overrideAreas[key][i]for i in indices];ct=[overrideTriCounts[key][i]for i in indices];want=r.get('sourceAreaM2PerInstance');
  if want is not None:assert len(actual)==len(want) and np.allclose(actual,want,rtol=.002,atol=.0001),(key,actual,want)
  if 'sourceEmitterTrianglesPerInstance'in r:assert ct==r['sourceEmitterTrianglesPerInstance'],(key,ct,r['sourceEmitterTrianglesPerInstance'])
  audit.append({'modelId':key[0],'materialName':key[1],'sourceMaterialSHA256':r['sourceMaterialSHA256'],'actualAreaM2PerInstance':actual,'actualTrianglesPerInstance':ct,'instanceIndices':indices,'emissionRGB':r['emissionRGB']})
 road=pack_road(d,out,hashed)
 profile=pack_profile(d,out,hashed);hashed(d/'sky-angular.bin.gz')
 j={'inputDigest':crc.hexdigest(),'measuredRoad':road,'lightingProfile':profile,'emissiveOverrideAudit':audit,'models':len(doc['models']),'instances':len(doc['instances']),'materials':len(matbins),'maps':len(imgs),'triangles':sum(counts.values()),'byModel':dict(counts),'materialNames':names,'maxMapDimension':256};(out/'capture-input.json').write_text(json.dumps(j,ensure_ascii=False,indent=1));print('Packed measured town',j['triangles'],'faces',j['materials'],'surface models',len(imgs),'sampled maps,key',j['inputDigest'][:16],flush=True);return j
if __name__=='__main__':run(*map(Path,sys.argv[1:3]))
