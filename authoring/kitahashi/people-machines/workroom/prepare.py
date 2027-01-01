"""Core source mesh adaptation for Hoshino; one CPU, source textures/geometry,
no changes to the shared V4 world. All coordinates metre and original UV.
"""
from pathlib import Path
import sys,json,struct,hashlib,copy,math,collections,io
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R.parent/'camera'));from geo import Doc
src=Path(sys.argv[1]);allmeta=json.load(open(src/'source-index.json'));E=R/'export';E.mkdir(exist_ok=True);models={}
sha=lambda b:hashlib.sha256(b).hexdigest()
def pack(key,id,selection=None,metric=None,rot=np.eye(3),dup=None,description=''):
 path=src/(key+'.glb');meta=allmeta[key];assert sha(path.read_bytes())==meta['sha256'];d=Doc(path);g=d.g;rows=[];rec=R/'selection'/(key+'.json')
 rd={(q['node'],q['primitive']):q for q in json.load(open(rec))} if rec.exists() else {};nodes=[]
 for i,n in enumerate(d.nodes):
  if 'mesh' not in n:continue
  for pi,p in enumerate(g['meshes'][n['mesh']]['primitives']):nodes.append((i,pi,n['name'],p))
 if selection:nodes=selection(nodes)
 for i,pi,name,p in nodes:
  a=p['attributes'];m=d.matrix(i);q=rd.get((i,pi));J=np.fromfile(R/'selection'/q['id'],dtype='<u4') if q else (d.attr(p['indices']).ravel()if'indices'in p else np.arange(g['accessors'][a['POSITION']]['count'],dtype='u4'));K,I=np.unique(J,return_inverse=True)
  P=(d.attr(a['POSITION'])[K]@m[:3,:3].T+m[:3,3])@rot.T
  N=d.attr(a['NORMAL'])[K].astype('f8')@np.linalg.inv(m[:3,:3])@rot.T if'NORMAL'in a else np.tile([0,1,0],(len(K),1)).astype('f8')
  U=d.attr(a['TEXCOORD_0'])[K].astype('f4') if'TEXCOORD_0'in a else np.zeros((len(K),2),dtype='f4');I=I.reshape(-1,3);assert np.isfinite(P).all() and np.isfinite(U).all()
  if np.linalg.det(m[:3,:3])<0:I=I[:,[0,2,1]]
  rows.append(dict(name=name,mat=p.get('material',0),P=P,N=N,U=U,I=I,before=q['before'] if q else len(I)))
 if dup:
  for q in list(rows):
   if dup(q):
    p=q.copy();p['name']=q['name']+' [modular upper shelf]';p['P']=q['P']+[0,.48,0];rows.append(p)
 lo=np.min([q['P'].min(0)for q in rows],axis=0);hi=np.max([q['P'].max(0)for q in rows],axis=0);dim=hi-lo;scale=np.ones(3) if metric is None else np.array(metric(dim) if callable(metric)else metric)/dim
 center=(lo+hi)*.5;center[1]=lo[1]
 V=[];A=[];mat=[];tex=[];ims=[];buf=bytearray();seen={};mm={};fact=[];prims=[]
 def view(data,target=None):
  buf.extend(b'\0'*(-len(buf)%4));v={'buffer':0,'byteOffset':len(buf),'byteLength':len(data)};buf.extend(data)
  if target:v['target']=target
  V.append(v);return len(V)-1
 def attr(value,typ,ct,tar,box=False):
  value=np.ascontiguousarray(value,dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[ct]);q={'bufferView':view(value.tobytes(),tar),'count':len(value),'componentType':ct,'type':typ}
  if box:q.update(min=value.min(0).tolist(),max=value.max(0).tolist())
  A.append(q);return len(A)-1
 def texture(ref,kind):
  ix=ref['index'];o=g['textures'][ix];k=(ix,kind=='baseColorTexture')
  if k not in seen:
   t=copy.deepcopy(o);image=d.im(t['source']);pic=Image.open(io.BytesIO(image));orig=pic.size;mx=1024 if kind=='baseColorTexture' and key in ('crt','nec-keyboard') else 768 if kind=='baseColorTexture' else 512;pic.thumbnail((mx,mx),Image.Resampling.LANCZOS);f=io.BytesIO();pic.convert('RGB').save(f,format='JPEG',quality=93,subsampling=0);data=f.getvalue();t['source']=len(ims);ims.append({'bufferView':view(data),'mimeType':'image/jpeg','extras':{'sourceSHA256':sha(image)}});seen[k]=len(tex);tex.append(t);fact.append({'role':kind,'sourceSize':list(orig),'outputSize':list(pic.size),'sourceSHA256':sha(image),'outputSHA256':sha(data)})
  ref['index']=seen[k]
 groups=collections.defaultdict(list);components=[]
 for q in rows:
  P=(q['P']-center)*scale;N=q['N']/scale;N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
  components.append({'name':q['name'],'material':q['mat'],'bounds':[P.min(0).round(6).tolist(),P.max(0).round(6).tolist()],'triangles':len(q['I'])})
  groups[q['mat']].append((P,N,q['U'],q['I']))
 for old,parts in sorted(groups.items()):
  m=copy.deepcopy(g['materials'][old]);p=m.setdefault('pbrMetallicRoughness',{})
  if key=='nec-keyboard':m.pop('extensions',None);p.update(metallicFactor=0,roughnessFactor=.72)
  if key=='cabinet-alt':p.update(metallicFactor=0,roughnessFactor=.84)
  if key=='light-single':
   m.pop('extensions',None)
   if old==1:p.update(metallicFactor=0,roughnessFactor=.42)
   if old==3:p.update(metallicFactor=.9,roughnessFactor=.24)
   if old==4:
    # Daylight: actual source tubular mesh is off, like the original room.
    m.pop('emissiveFactor',None);m.pop('emissiveTexture',None);p.update(baseColorFactor=[.79,.79,.77,1],metallicFactor=0,roughnessFactor=.38)
  for part in (m,p):
   for name,v in part.items():
    if name.endswith('Texture')and isinstance(v,dict)and'index'in v:texture(v,name)
  # Keep one shared material per source material. No generated colour texture.
  mm[old]=len(mat);mat.append(m);P=np.concatenate([z[0]for z in parts]);N=np.concatenate([z[1]for z in parts]);U=np.concatenate([z[2]for z in parts]);inds=[];cnt=0
  for z in parts:inds.append(z[3]+cnt);cnt+=len(z[0])
  J=np.concatenate(inds).ravel();prims.append({'attributes':{'POSITION':attr(P,'VEC3',5126,34962,True),'NORMAL':attr(N,'VEC3',5126,34962),'TEXCOORD_0':attr(U,'VEC2',5126,34962)},'indices':attr(J,'SCALAR',5123 if cnt<65536 else 5125,34963),'material':mm[old]})
 H={'asset':{'version':'2.0','generator':'Yomichi | licensed existing Hoshino equipment','extras':{'author':meta['creator'],'sourcePage':meta['sourcePage'],'sourceSHA256':meta['sha256'],'license':meta['licenseURL']}},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':id,'mesh':0}],'meshes':[{'name':id,'primitives':prims}],'materials':mat,'textures':tex,'images':ims,'samplers':g.get('samplers',[]),'accessors':A,'bufferViews':V,'buffers':[{'byteLength':len(buf)}]}
 used=set(g.get('extensionsUsed',[]))&{'KHR_texture_transform'}
 if used:H['extensionsUsed']=sorted(used)
 js=json.dumps(H,separators=(',',':')).encode();js+=b' '*(-len(js)%4);buf+=b'\0'*(-len(buf)%4);data=b'glTF'+struct.pack('<II',2,28+len(js)+len(buf))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf;f=E/(id+'.glb');f.write_bytes(data)
 result=dict(id=id,sourceKey=key,source=meta,notes=description,sha256=sha(data),bytes=len(data),triangles=sum(q['triangles'] for q in components),metricSize=(dim*scale).round(6).tolist(),components=components,sourceMaps=fact)
 models[id]=result;print(id,result['triangles'],len(data),result['metricSize'],flush=True)
 return result
pack('crt','hoshino-crt',description='Artist-modelled actual PBR 1990s-style CRT, native source metric scale, all original glass and molded plastic geometry. Screen is deliberately off, not a UI overlay.')
pack('rack','hoshino-stock-rack',metric=[1.00,1.95,.37],dup=lambda q:'low.003' in q['name'],description='Original modular metal rack and source support bracket/shelf geometry, one original upper module duplicated, native 3 boards + 1 matching board, calibrated 1m width x1.95m height x.37m depth.')
pack('shipping','hoshino-shipping-carton',description='Actual 3dhdscan scanned cardboard shipping carton, optimized source-index geometry with original scan texture; actual packing/storage, not claimed branded film.')
pack('parcel','hoshino-parcel',description='Actual tblunden photogrammetric parcel with source color, normal and ORM; natural source metric scale, no recolor.')
def cardboard(nodes):return [q for q in nodes if q[3].get('material')==2][:4]
pack('cabinet-alt','hoshino-archive-carton',selection=cardboard,metric=lambda v:v*(.265/v[2]),description='The first real source cardboard storage box (body, lid and front label components) extracted from artist-designed loaded archival cabinet; ordinary cartons, no fictional brand or exact Japanese labeling.')
def lighting(nodes):return [q for q in nodes if q[2].startswith(('FluorescendTubes','Tips_','Neon_Tubes','Base_','Hangs_','Screws_','Aluminium_Base','Sides_'))]
pack('light-single','hoshino-twin-fluorescent',selection=lighting,metric=lambda v:v*.01,description='Artist-built exact twin tubes, metal reflector, housing, caps and sockets; converted centimeter unit to metre, omitted long hanging cables/clips for flush ceiling. Real source tubes off in daylight, no fake emissive or post effect. Clearcoat mapped to ordinary matte/metal PBR.')
if 'nec-keyboard' in allmeta:
 pack('nec-keyboard','hoshino-nec-keyboard',rot=np.array([[0,0,1],[0,1,0],[-1,0,0]]),metric=lambda v:v*(.46/v[0]),description='Japanese NEC PC-8801 (1981-era) genuine artist photogrammetry from 246 photos, source UV/color retained; older kept terminal keyboard. Reoriented long axis to X, matte physical material rather than original unlit scan.')
(E/'provenance.json').write_text(json.dumps(models,ensure_ascii=False,indent=2)+'\n')
idx={m['sourceKey']:m['source']for m in models.values()};(R/'source-index.json').write_text(json.dumps(idx,ensure_ascii=False,indent=2)+'\n')
for k,m in idx.items():
 f=src/m['metadataFile'];q=json.load(open(f))
 # Store author's asset properties, public page, exact license and source receipt only.
 (R/'metadata'/(k+'.json')).write_text(json.dumps({k:q[k] for k in ['uid','name','description','viewerUrl','isDownloadable','license','user','faceCount','vertexCount','publishedAt','tags']if k in q},ensure_ascii=False,indent=2)+'\n')
