"""Source-kit seams. Remove only overlapping polygons on the exact same oriented physical plane, from one of two adjacent single instances.
All material families and both original source UV channels retained; no module is moved or truncated outside its genuinely repeated part."""
from pathlib import Path
import numpy as np,json,struct,copy,hashlib
from modelio import GLB
D=Path(__file__).resolve().parents[1];B=D.parent/'source-v6/authoring/kitahashi/assets/infra';O=D/'pack/arcade-seams';O.mkdir(exist_ok=True);sha=lambda b:hashlib.sha256(b).hexdigest()
orig={'kitahashi-gate':[18.2,.045,23.95],'arcade-entry':[20.05,.045,23.95],'arcade-span':[24.54,.045,23.95]};scale=np.array([1,.73,1])
def edge(a,b,c):return (b[0]-a[0])*(c[...,1]-a[1])-(b[1]-a[1])*(c[...,0]-a[0])
def area(poly,axes):
 if len(poly)<3:return 0.
 q=poly[:,axes];v=np.roll(q,-1,axis=0);return abs(np.sum(q[:,0]*v[:,1]-v[:,0]*q[:,1]))*.5
def split(poly,a,b,sign,axes):
 vi=[];vo=[]
 for x,y in zip(poly,np.roll(poly,-1,axis=0)):
  d=edge(a,b,x[axes])*sign;e=edge(a,b,y[axes])*sign
  if d>=-1e-11:vi.append(x)
  if d<=1e-11:vo.append(x)
  if d>1e-11 and e<-1e-11 or d<-1e-11 and e>1e-11:
   z=x+(y-x)*(d/(d-e));vi.append(z);vo.append(z)
 return np.array(vi),np.array(vo)
def diff(poly,t,axes):
 sign=np.sign(edge(t[0],t[1],t[2]));outside=[];q=poly
 for u,v in zip(t,np.roll(t,-1,axis=0)):
  if len(q)<3:break
  q,out=split(q,u,v,sign,axes)
  if len(out)>=3 and area(out,axes)>1e-12:outside.append(out)
 if len(q)<3 or area(q,axes)<1e-12:return [poly],0.
 return outside,area(q,axes)
def save(j,b,p):
 b+=b'\0'*(-len(b)%4);j['buffers'][0]['byteLength']=len(b);a=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode();a+=b' '*(-len(a)%4);p.write_bytes(struct.pack('<4sII',b'glTF',2,len(a)+len(b)+28)+struct.pack('<I4s',len(a),b'JSON')+a+struct.pack('<I4s',len(b),b'BIN\0')+b)
def fam(g,q):return g.j['materials'][q['material']]['name'].split('_')[-1]
def mesh(g,q,key):
 P=g.attr(q['attributes']['POSITION']).astype('f8')*scale+orig[key];I=g.attr(q['indices']).reshape(-1,3);T=P[I];n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);nn=np.linalg.norm(n,axis=1);n/=np.maximum(nn[:,None],1e-12);return T,n
def correct(prev,key,families):
 oldfile=B/(key+'.glb');basefile=(O/(prev+'.glb'))if (O/(prev+'.glb')).exists()else B/(prev+'.glb');g=GLB(oldfile);A=GLB(basefile);j=copy.deepcopy(g.j);buf=bytes(g.blob);changes=[]
 assert len(g.j['meshes'])==len(g.j['nodes'])==1 and len(A.j['meshes'])==len(A.j['nodes'])==1
 def append(arr,typ,target,ctype=5126,limits=False):
  nonlocal buf
  x=np.ascontiguousarray(arr,dtype={5126:'<f4',5125:'<u4'}[ctype]);buf+=b'\0'*(-len(buf)%4);p=len(buf);b=x.tobytes();buf+=b;bv=len(j['bufferViews']);j['bufferViews'].append(dict(buffer=0,byteOffset=p,byteLength=len(b),target=target));q=dict(bufferView=bv,componentType=ctype,type=typ,count=len(x)); 
  if limits:q.update(min=x.min(0).tolist(),max=x.max(0).tolist())
  i=len(j['accessors']);j['accessors'].append(q);return i
 for i,q in enumerate(g.j['meshes'][0]['primitives']):
  f=fam(g,q)
  if f not in families:continue
  prevq=[a for a in A.j['meshes'][0]['primitives']if fam(A,a)==f];assert len(prevq)==1
  AT,AN=mesh(A,prevq[0],prev);al=AT.min(1);ah=AT.max(1)
  P=g.attr(q['attributes']['POSITION']).astype('f8');I=g.attr(q['indices']).reshape(-1,3);T=(P*scale+orig[key])[I];N=g.attr(q['attributes']['NORMAL']).astype('f8');U=g.attr(q['attributes']['TEXCOORD_0']).astype('f8');U1=g.attr(q['attributes']['TEXCOORD_1']).astype('f8')
  V=np.concatenate((P*scale+orig[key],N,U,U1),axis=1);verts=[];index=[];log=[]
  for ii,t in enumerate(T):
   qv=V[I[ii]];n=np.cross(t[1]-t[0],t[2]-t[0]);a=np.linalg.norm(n);n/=max(1e-12,a)
   ax=int(np.argmax(abs(n)));axes=[v for v in range(3)if v!=ax];scaleArea=1/max(abs(n[ax]),1e-12)
   near=((al<=t.max(0)+.00015)&(ah>=t.min(0)-.00015)).all(1)&((AN@n)>.99995)&(np.max(abs(np.einsum('ijk,ik->ij',t[None,:,:]-AT[:,0,None,:],AN)),axis=1)<.00013)
   if not near.any():index.append(I[ii].tolist());continue
   regions=[qv];removed=[]
   for k in np.flatnonzero(near):
    rest=[];z=0
    for poly in regions:
     r0,v=diff(poly,AT[k][:,axes],axes);rest+=r0;z+=v
    if z>1e-12:removed.append([int(k),z*scaleArea])
    regions=rest
    if not regions:break
   if not removed:index.append(I[ii].tolist());continue
   before=area(qv,axes)*scaleArea;after=sum(area(r,axes)*scaleArea for r in regions);assert abs(before-after-sum(v for k,v in removed))<max(1e-9,before*1e-6)
   log.append({'source_face':ii,'area_before':before,'area_after':after,'overlap_removed_m2':before-after,'covered_by_retained_prior_triangles':removed})
   for r in regions:
    for z in range(1,len(r)-1):
     p=r[[0,z,z+1]]
     if area(p,axes)<1e-11:continue
     off=len(P)+len(verts);verts.extend(p);index.append([off,off+1,off+2])
  if not log:continue
  V2=np.array(verts).reshape(-1,10);newP=np.concatenate((P,(V2[:,:3]-orig[key])/scale));nn=V2[:,3:6];nn/=np.maximum(np.linalg.norm(nn,axis=1)[:,None],1e-10);newN=np.concatenate((N,nn));newU=np.concatenate((U,V2[:,6:8]));newU1=np.concatenate((U1,V2[:,8:10]));dst=j['meshes'][0]['primitives'][i];dst['attributes']={'POSITION':append(newP,'VEC3',34962,limits=True),'NORMAL':append(newN,'VEC3',34962),'TEXCOORD_0':append(newU,'VEC2',34962),'TEXCOORD_1':append(newU1,'VEC2',34962)};dst['indices']=append(np.array(index).ravel(),'SCALAR',34963,5125)
  changes.append({'material':g.j['materials'][q['material']]['name'],'triangles_before':len(I),'triangles_after':len(index),'clipped_source_faces':len(log),'overlap_removed_m2':sum(r['overlap_removed_m2']for r in log),'details':log})
 dest=O/(key+'.glb');save(j,buf,dest);Q=GLB(dest);assert Q.blob[:len(g.blob)]==g.blob and Q.j['materials']==g.j['materials'] and Q.j['images']==g.j['images']
 r={'target':'assets/infra/'+key+'.glb','source_sha256':sha(oldfile.read_bytes()),'sha256':sha(dest.read_bytes()),'bytes':dest.stat().st_size,'retained_neighbour':prev,'retained_neighbour_sha256':sha(basefile.read_bytes()),'total_overlap_removed_m2':sum(z['overlap_removed_m2']for z in changes),'changes':changes,'proof':'Cropped only areas coplanar <=0.13mm with same-facing physical same-family source geometry. Retained previous module completely. Original PBR and UV0/UV1 exact; new boundary vertices barycentric interpolate both actual source UV maps. Positions of all physical module silhouettes/doors/passage unchanged.'};print(key,r['total_overlap_removed_m2'],[(x['material'],x['clipped_source_faces'])for x in changes],r['sha256'],flush=True);return r
out=[correct('kitahashi-gate','arcade-entry',{'ivory','red'}),correct('arcade-entry','arcade-span',{'galv','ivory','red','alu'})]
(O/'receipt.json').write_text(json.dumps(out,indent=2,ensure_ascii=False))
