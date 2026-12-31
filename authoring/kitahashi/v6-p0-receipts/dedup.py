"""Index-only correction of proven redundant faces. Every unmodified vertex/image/material byte remains exact.
No approximation, spatial or texture changes; differing normals or UVs, winding, material are not removed."""
import json,struct,hashlib,gzip,numpy as np,sys,collections,copy
from pathlib import Path
from modelio import GLB
D=Path(__file__).resolve().parents[1];RAW=Path(sys.argv[1]);OUT=D/'pack'/'index-clean';OUT.mkdir(exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
def glbbytes(j,buf):
 sj=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode();sj+=b' '*(-len(sj)%4);buf+=b'\0'*(-len(buf)%4);j['buffers'][0]['byteLength']=len(buf)
 sj=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode();sj+=b' '*(-len(sj)%4)
 return struct.pack('<4sII',b'glTF',2,len(sj)+len(buf)+28)+struct.pack('<I4s',len(sj),b'JSON')+sj+struct.pack('<I4s',len(buf),b'BIN\0')+buf
def original(url):
 f=RAW/'assets'/url
 if f.exists():return f
 arc=next(a for a in json.loads((RAW/'source-archive/manifest.json').read_text())['sources'] if a['target']=='assets/'+url);f=D/'source'/Path(url).name
 if not f.exists():f.write_bytes(gzip.decompress(b''.join((RAW/v['file']).read_bytes()for v in arc['archiveParts'])))
 assert sha(f.read_bytes())==arc['sha256'];return f
def check(p,buf,g):
 j=copy.deepcopy(g.j);stats=[];allBefore=allAfter=0
 for mesh in j['meshes']:
  for q in mesh['primitives']:
   if q.get('mode',4)!=4 or 'indices'not in q:continue
   a=q['attributes'];I=g.attr(q['indices']).reshape(-1,3);P=g.attr(a['POSITION']);T=P[I].astype('f8');nr=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);area=np.linalg.norm(nr,axis=1);valid=area>0;ids=np.nonzero(valid)[0]
   allBefore+=len(T);keep=valid.copy();numZero=int((~valid).sum())
   # Candidate key quantization only; validate exact sub-micrometre geometry + all surface attributes before removing anything.
   t=T[ids];key=np.rint(t*10000).astype(np.int64);k=np.lexsort((key[:,:,2],key[:,:,1],key[:,:,0]),axis=1);key=np.take_along_axis(key,k[:,:,None],axis=1).reshape(-1,9);sort=np.lexsort(key.T[::-1]);z=key[sort];matches=np.where((z[1:]==z[:-1]).all(1))[0];dups=0
   pp=np.take_along_axis(t,k[:,:,None],axis=1);attr=[]
   for name,num in a.items():
    if name=='POSITION':continue
    vals=g.attr(num)[I[ids]].astype('f8');attr.append((name,np.take_along_axis(vals,k[:,:,None],axis=1)))
   # Verify whole triangles; source attributes are bitwise identical (normal float tolerance 1e-6; UV 1e-6, no wrap assumptions).
   for i in matches:
    u,v=sort[i],sort[i+1];l,r=ids[u],ids[v]
    if nr[l]@nr[r]<=0 or np.max(abs(pp[u]-pp[v]))>5e-7:continue
    if any(np.max(abs(vals[u]-vals[v]))>1e-6 for name,vals in attr):continue
    if keep[r]:keep[r]=False;dups+=1
   # A same-key chain could remove an already removed face. Require every removed nonzero triangle to have an equivalent retained survivor.
   # Restore anything without actual retained equivalence, including different UV seams or partially coincident attributes.
   if dups:
    spans=np.r_[0,np.where(~(z[1:]==z[:-1]).all(1))[0]+1,len(z)]
    for a0,b0 in zip(spans[:-1],spans[1:]):
     if b0-a0<2:continue
     ix=sort[a0:b0];good=[v for v in ix if keep[ids[v]]]
     for v in ix:
      r=ids[v]
      if keep[r]:continue
      if not any(nr[ids[u]]@nr[r]>0 and np.max(abs(pp[u]-pp[v]))<=5e-7 and all(np.max(abs(vals[u]-vals[v]))<=1e-6 for _,vals in attr) for u in good):
       keep[r]=True;dups-=1;good.append(v)
   new=I[keep];allAfter+=len(new)
   if keep.all():continue
   orig=j['accessors'][q['indices']];typ={5121:'u1',5123:'<u2',5125:'<u4'}[orig['componentType']];new=new.astype(typ);buf+=b'\0'*(-len(buf)%4);off=len(buf);b=new.tobytes();buf+=b;bv=len(j['bufferViews']);j['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(b),'target':34963});idx=len(j['accessors']);j['accessors'].append({'bufferView':bv,'componentType':orig['componentType'],'count':int(new.size),'type':'SCALAR'});q['indices']=idx
   stats.append({'material':j['materials'][q.get('material',0)].get('name'),'before':len(T),'after':len(new),'zero_area':numZero,'surface_identical_duplicate':dups})
 return j,buf,stats,allBefore,allAfter
aud=json.loads((D/'verification/architecture-exact-audit.json').read_text());out=[]
for model in aud['models']:
 if not any(model[k]for k in ['same_geometry_same_winding_material','degenerate']):continue
 url=model['file'].removesuffix('.gz');f=original(url);g=GLB(f);raw=g.blob;args=check(f,bytes(raw),g);j,b,s,before,after=args
 if not s:continue
 assert b[:len(raw)]==raw
 dest=OUT/f.name;dest.write_bytes(glbbytes(j,b));ng=GLB(dest)
 # Exact prior accessors, bufferViews, image bytes, PBR and vertex accessors: no re-encoding.
 assert ng.blob[:len(g.blob)]==g.blob and ng.j['materials']==g.j['materials'] and ng.j.get('textures')==g.j.get('textures') and ng.j.get('images')==g.j.get('images') and ng.j['accessors'][:len(g.j['accessors'])]==g.j['accessors']
 assert all(o['attributes']==n['attributes']for om,nm in zip(g.j['meshes'],ng.j['meshes'])for o,n in zip(om['primitives'],nm['primitives']))
 assert after==sum(len(ng.attr(q['indices']))//3 for m in ng.j['meshes']for q in m['primitives']if q.get('mode',4)==4 and 'indices'in q)
 out.append(dict(id=model['id'],target='assets/'+url,file=dest.name,original_sha256=sha(f.read_bytes()),sha256=sha(dest.read_bytes()),bytes=dest.stat().st_size,before=before,after=after,removed=before-after,details=s,unchanged_vertex_texture_material_bytes=True))
 print(model['id'],before,after,'removed',before-after,s,flush=True)
(D/'pack/index-clean.json').write_text(json.dumps(dict(models=out,triangles_removed=sum(q['removed']for q in out),algorithm='identical POSITION within <=0.5µm; identical other indexed attributes <=1e-6; same winding and same primitive; exact zero-area; verifies any duplicate against retained equivalent'),indent=2,ensure_ascii=False))
