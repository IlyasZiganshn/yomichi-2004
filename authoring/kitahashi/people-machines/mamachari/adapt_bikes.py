"""Extract actual MCK/MCR meshes, remap source materials, normals, UV and image bytes.
No generated geometry, surface recolouring, bike scaling or replacement spokes. Source
coordinates are Y-up, complete bikes are recentered using their original wheel contacts.
"""
from pathlib import Path
import collections,copy,json,struct,hashlib,sys
import numpy as np
R=Path(__file__).resolve().parent;E=R/'export';E.mkdir(exist_ok=True)
b=(R/'bikes-source.glb').read_bytes();s=json.loads((R/'source.json').read_text());assert hashlib.sha256(b).hexdigest()==s['sha256'];n=struct.unpack_from('<I',b,12)[0];orig=json.loads(b[20:20+n]);raw=memoryview(b)[28+n:];D={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4};T={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1',5122:'<i2',5120:'i1'}
def arr(index):
 a=orig['accessors'][index];v=orig['bufferViews'][a['bufferView']];t=np.dtype(T[a['componentType']]);d=D[a['type']];return np.ndarray((a['count'],d),t,buffer=raw,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',d*t.itemsize),t.itemsize))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def package(key,pre,desc):
 out=E/(key+'.glb');sel=[o for o in orig['nodes']if o['name'].startswith(pre+'_')];assert 80<=len(sel)<=112
 assert all(not any(q in a for q in ('matrix','translation','rotation','scale','children')) for a in sel)
 gr=collections.defaultdict(list);tyres=[]
 for a in sel:
  for pr in orig['meshes'][a['mesh']]['primitives']:
   attrs=pr['attributes'];pos=arr(attrs['POSITION']);g=pr['material'];normal=arr(attrs['NORMAL']);uv=arr(attrs['TEXCOORD_0']);ind=arr(pr['indices']).ravel();gr[g].append((a['name'],pos,normal,uv,ind))
   if a['name'].endswith(('RearTyre','FrontTyre')):tyres.append((a['name'],(pos.max(0)+pos.min(0))/2,pos.min(0)))
 assert len(tyres)==2;ctr=(tyres[0][1]+tyres[1][1])/2;ctr[1]=min(t[2][1]for t in tyres)
 buf=bytearray();views=[];acc=[];materials=[];meshes=[];textures=[];images=[];txmap={};immap={}
 def view(body,target=None,stride=None):
  while len(buf)%4:buf.append(0)
  off=len(buf);buf.extend(body);v={'buffer':0,'byteOffset':off,'byteLength':len(body)}
  if target:v['target']=target
  if stride:v['byteStride']=stride
  views.append(v);return len(views)-1
 def put(a,typ,k,arity,target,normalized=False,mm=False,stride=None):
  v=view(np.ascontiguousarray(a,dtype=np.dtype(T[k])).tobytes(),target,stride)
  x={'bufferView':v,'count':len(a),'componentType':k,'type':typ}
  if normalized:x['normalized']=True
  if mm:x.update(min=a[:,:arity].min(0).tolist(),max=a[:,:arity].max(0).tolist())
  acc.append(x);return len(acc)-1
 def tex(ref):
  old=ref['index']
  if old not in txmap:
   a=copy.deepcopy(orig['textures'][old]);im=a['source']
   if im not in immap:
    ii=copy.deepcopy(orig['images'][im]);v=orig['bufferViews'][ii['bufferView']];st=v.get('byteOffset',0);ii['bufferView']=view(raw[st:st+v['byteLength']]);immap[im]=len(images);images.append(ii)
   a['source']=immap[im];txmap[old]=len(textures);textures.append(a)
  ref['index']=txmap[old]
 names=[];bounds=[];tri=0
 for mid,parts in sorted(gr.items()):
  m=copy.deepcopy(orig['materials'][mid]);pbr=m.get('pbrMetallicRoughness',{})
  for v in (m,pbr):
   for k,x in v.items():
    if k.endswith('Texture') and isinstance(x,dict)and 'index'in x:tex(x)
  materials.append(m);ps=[];ns=[];us=[];inds=[];cnt=0
  for name,P,N,U,I in parts:
   names.append(name);ps.append(P-ctr);ns.append(N);us.append(U);inds.append(I.astype('u4')+cnt);cnt+=len(P)
  P=np.concatenate(ps);N=np.concatenate(ns);U=np.concatenate(us);I=np.concatenate(inds);tri+=len(I)//3;bounds.append([P.min(0),P.max(0)])
  po=np.pad(np.rint(P*8192).astype('<i2'),((0,0),(0,1)));norm=np.pad(np.rint(np.clip(N,-1,1)*127).astype('i1'),((0,0),(0,1)))
  i0=put(po,'VEC3',5122,3,34962,mm=True,stride=8);nn=put(norm,'VEC3',5120,3,34962,True,stride=4)
  if U.max()<=1 and U.min()>=0:ui=put(np.rint(U*65535).astype('<u2'),'VEC2',5123,2,34962,True)
  else:ui=put(U,'VEC2',5126,2,34962)
  ii=put(I,'SCALAR',5123 if cnt<65536 else 5125,1,34963);meshes.append({'attributes':{'POSITION':i0,'NORMAL':nn,'TEXCOORD_0':ui},'indices':ii,'material':len(materials)-1})
 lo=np.min([a[0]for a in bounds],0);hi=np.max([a[1]for a in bounds],0)
 h={'asset':{'version':'2.0','generator':'Yomichi source-preserving mamachari adapter','extras':{'title':desc,'author':s['creator'],'source':s['sourcePage'],'license':s['license'],'sourceBuildSHA256':s['sha256'],'components':names}},'extensionsUsed':['KHR_mesh_quantization'],'extensionsRequired':['KHR_mesh_quantization'],'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':desc,'mesh':0,'scale':[1/8192]*3}],'meshes':[{'name':desc,'primitives':meshes}],'materials':materials,'textures':textures,'images':images,'samplers':copy.deepcopy(orig['samplers']),'accessors':acc,'bufferViews':views,'buffers':[{'byteLength':len(buf)}]}
 js=json.dumps(h,separators=(',',':'),ensure_ascii=False).encode();js+=b' '*(-len(js)%4);buf+=b'\0'*(-len(buf)%4);out.write_bytes(b'glTF'+struct.pack('<II',2,28+len(js)+len(buf))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
 z=dict(id=key,title=desc,upstreamVariant=pre,dimensionsMeters=[round(float(x),5)for x in (hi-lo)],minMeters=lo.round(6).tolist(),maxMeters=hi.round(6).tolist(),ground=float(ctr[1]),wheelbaseMeters=round(float(np.linalg.norm((tyres[0][1]-tyres[1][1])[[0,2]])),6),sourceParts=len(sel),outputPrimitives=len(meshes),sourceAndOutputTriangles=tri,sourceMaps=len(images),adaptedSHA256=sha(out),bytes=out.stat().st_size)
 print(z);return z
def main():
 facts=[package('mamachari-child','MCK','Aki family city bicycle | child seat'),package('mamachari-carrier','MCR','Aki shopping city bicycle | rear basket')];(E/'mamachari-provenance.json').write_text(json.dumps({'source':s,'adaptations':'Selected two source-authored variants; removed all other variants/studio; centred using actual tyre contacts; joined parts per source PBR material and quantized to 0.122 mm. Original UV, stock geometry, full albedo/normal/ambient-occlusion/roughness/metallic image bytes retained, no fake 2D spokes.','assets':facts},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
