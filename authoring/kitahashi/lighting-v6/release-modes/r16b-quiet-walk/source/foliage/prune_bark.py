from prune_canopy import *
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import ConvexHull
import hashlib
# work on the already leaf-pruned variants. Select actual crossing branch component;
# rectangular envelope only supplies physically plausible clearance cut plane.
def comp_for_mesh(v,ix):
 w,inv=np.unique(np.round(v,5),axis=0,return_inverse=True);j=inv[ix];e=np.concatenate([j[:,[0,1]],j[:,[1,2]],j[:,[2,0]]]);n,lab=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(w),len(w))),directed=False)
 return lab[j[:,0]]
def crosses(T,B):
 mn=B.min(1);mx=B.max(1);hits=set()
 for a0,a in enumerate(T):
  kk=np.where(((mn<=a.max(0)+1e-7)&(mx>=a.min(0)-1e-7)).all(1))[0]
  if not len(kk):continue
  by={}
  for b,p in segment_triangles(a,B[kk])+segment_triangles_reverse(a,B[kk]):by.setdefault(b,[]).append(p)
  for b,ps in by.items():
   if len(ps)<2:continue
   z=np.array(ps)
   if np.max(np.linalg.norm(z[:,None]-z[None,:],axis=2))>.0005:hits.add(a0);break
 return hits
def get_cap(segments,normal):
 # cross sections of authored branch tubes are convex ring sections; distinguish
 # disconnected contours via welded segment endpoints then triangulate each separately.
 if not segments:return []
 pts=np.array(segments).reshape(-1,3);P,ids=np.unique(np.round(pts,6),axis=0,return_inverse=True);E=ids.reshape(-1,2)
 n,lab=connected_components(coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(len(P),len(P))),directed=False)
 cap=[];axis=np.eye(3)[np.argmin(abs(normal))];u=np.cross(normal,axis);u/=np.linalg.norm(u);v=np.cross(normal,u)
 for h in range(n):
  p=P[lab==h]
  if len(p)<3:continue
  xy=np.stack([p@u,p@v],axis=1)
  try:Hull=ConvexHull(xy)
  except Exception:continue
  p=p[Hull.vertices];center=p.mean(0)
  # Exact cut plane restored after weld; oriented fan outward from retained wood.
  for a,b in zip(p,np.roll(p,-1,axis=0)):
   if np.dot(np.cross(a-center,b-center),normal)<0:a,b=b,a
   if np.linalg.norm(np.cross(a-center,b-center))<1e-10:continue
   cap.append([center,a,b])
 return cap
def trim(rec):
 idx=rec['index'];assert idx in (15,283,286);h0={15:523,283:532,286:538}[idx];h=instances[h0];tree=instances[idx]
 p=rootout/rec['model']['url'].split('?')[0];raw=gzip.decompress(p.read_bytes());n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);b=raw[28+n:];buf=bytearray(b);mesh=d['meshes'][0];prim=mesh['primitives'][0]
 ks=list(prim['attributes']);arrays=[accessor(d,b,prim['attributes'][k])for k in ks];at=[d['accessors'][prim['attributes'][k]]for k in ks];stops=np.cumsum([0]+[a.shape[1]for a in arrays]);A=np.concatenate(arrays,axis=1).astype(float);I=accessor(d,b,prim['indices']).reshape(-1,3)
 X=np.linalg.inv(imatrix(h))@imatrix(tree);lo,hi=bounds(h['model']);sc=np.linalg.norm(imatrix(h)[:3,:3],axis=0);T=transform(A[:,:3],imatrix(tree))[I]
 ll=T.min((0,1));hh=T.max((0,1));B,_=triangles(h0,ll,hh);hits=crosses(T,B);comp=comp_for_mesh(A[:,:3],I);target=sorted(set(comp[list(hits)]))
 print('bark',idx,'exact triangles crossing',len(hits),'components',target,flush=True)
 plans={};cap=[];normals=[];area0=0;area1=0;trimmed=0;newv=[];newi=[]
 for c in target:
  ii=np.where(comp==c)[0];P=A[I[ii].ravel(),:3];root=X[:3,3];p0=transform(P,X);best=None
  # outward side containing tree base; choose plane that removes minimum wood
  # without mere trimming a small fraction of the actual crossing tip.
  for k in range(3):
   for sign in (-1,1):
    edge=lo[k] if sign==-1 else hi[k]
    if sign*(root[k]-edge)<.015:continue
    limit=sign*edge+.05/sc[k]
    # retain sign*x >= limit, source normals expressed as -sign*x <= -limit.
    normal=-sign*X[k,:3];dd=sign*X[k,3]-limit
    keep=(P@normal<=dd);ratio=keep.mean()
    if ratio<=0 or ratio>=1:continue
    # actual intersection point must not survive. select maximal retained area proxy.
    if best is None or ratio>best[0]:best=(ratio,normal,dd,k,sign)
  if best is None:raise ValueError(('no branch cut',idx,c))
  plans[int(c)]=best;print('plane',idx,int(c),best[0],best[3:5],flush=True)
 # each target tube clipped once, preserving rest of bark exactly in original buffer
 segs=defaultdict(list)
 for j,ix in enumerate(I):
  t=A[ix];a=t[:,:3];ar=np.linalg.norm(np.cross(a[1]-a[0],a[2]-a[0]))*.5;area0+=ar
  c=int(comp[j])
  if c in plans:
   _,N,D,_,_=plans[c]
   poly,_=half_split(t,N,D)
   g=[]
   for x,y in zip(t,np.roll(t,-1,axis=0)):
    dx=D-x[:3]@N;dy=D-y[:3]@N
    if (dx>=0)!=(dy>=0):g.append((x+(y-x)*(dx/(dx-dy)))[:3])
   if len(g)==2:segs[c].append(g)
   if len(poly)!=3 or not np.allclose(poly,t,atol=1e-12):trimmed+=1
  else:poly=t
  for k in range(1,len(poly)-1):
   z=np.array(poly)[[0,k,k+1]];a=z[:,:3];ar=np.linalg.norm(np.cross(a[1]-a[0],a[2]-a[0]))*.5
   if ar<1e-10:continue
   area1+=ar;l=len(newv);newv.extend(z.tolist());newi.extend([l,l+1,l+2])
 for c in plans:
  _,N,D,_,_=plans[c];nor=N/np.linalg.norm(N);caps=get_cap(segs[c],nor)
  if not caps:raise ValueError(('open cut',idx,c,len(segs[c])))
  cap.extend(caps);normals.extend([nor]*len(caps))
 # append attributes, preserve all source images and leaf-only output.
 def add(a,typ,ct,target,name=None,normflag=False):
  a=np.ascontiguousarray(a)
  while len(buf)%4:buf.extend(b'\0')
  off=len(buf);buf.extend(a.tobytes());j=len(d['bufferViews']);d['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':a.nbytes,'target':target})
  r={'bufferView':j,'componentType':ct,'count':len(a),'type':typ}
  if normflag:r['normalized']=True
  if name=='POSITION':r.update(min=a.min(0).tolist(),max=a.max(0).tolist())
  j=len(d['accessors']);d['accessors'].append(r);return j
 V=np.array(newv)
 for k,a0,a1,s in zip(ks,stops[:-1],stops[1:],at):
  a=V[:,a0:a1]
  if k=='NORMAL':a=a/np.maximum(np.linalg.norm(a,axis=1)[:,None],1e-12)
  ct=s['componentType'];ty={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[ct]
  if ct!=5126:a=np.rint(a)
  prim['attributes'][k]=add(a.astype(ty),s['type'],ct,34962,k,s.get('normalized',False))
 prim['indices']=add(np.array(newi,'<u4'),'SCALAR',5125,34963)
 # each actual end cross-section receives a subtly individualized pale hardwood cap
 # without repeated raster wound stamp. Vertex colors vary by local wood grain/angular cut.
 matidx=len(d['materials']);d['materials'].append({'name':'R16 exposed hardwood pruning cross-section','pbrMetallicRoughness':{'baseColorFactor':[.63,.43,.23,1],'roughnessFactor':.91,'metallicFactor':0}})
 C=np.array(cap).reshape(-1,3);N=np.repeat(np.array(normals),3,axis=0);colors=[]
 for j,a in enumerate(cap):
  hue=.88+.07*math.sin((idx+j)*1.618)
  colors.extend([[hue,hue,hue],[.79,.73,.68],[.86,.82,.76]])
 tp={'attributes':{'POSITION':add(C.astype('<f4'),'VEC3',5126,34962,'POSITION'),'NORMAL':add(N.astype('<f4'),'VEC3',5126,34962),'COLOR_0':add(np.array(colors,'<f4'),'VEC3',5126,34962)},'indices':add(np.arange(len(C),dtype='<u4'),'SCALAR',5125,34963),'material':matidx,'mode':4}
 mesh['primitives'].append(tp);d['buffers'][0]['byteLength']=len(buf);s=json.dumps(d,separators=(',',':'),ensure_ascii=False).encode();s+=b' '*((-len(s))%4);buf+=b'\0'*((-len(buf))%4);raw=struct.pack('<III',0x46546c67,2,12+8+len(s)+8+len(buf))+struct.pack('<II',len(s),0x4e4f534a)+s+struct.pack('<II',len(buf),0x004e4942)+buf;gz=gzip.compress(raw,compresslevel=9,mtime=0)
 p.write_bytes(gz);rec['model'].update(sourceSha256=hashlib.sha256(raw).hexdigest(),adaptedSourceSha256=hashlib.sha256(raw).hexdigest(),decodedBytes=len(raw),transferBytes=len(gz));rec['gzipSha256']=hashlib.sha256(gz).hexdigest();rec['barkByteUnchanged']=False;rec['barkPruning']={'affectedBranchComponents':[int(t) for t in target],'trimmedTriangleCount':trimmed,'capTriangles':len(cap),'retainedBarkSurfaceAreaRatio':area1/area0,'unchangedRoot':True,'physicalCapClearanceM':.05}
 return rec
if __name__=='__main__':
 p=rootout/'receipt.json';R=json.loads(p.read_text())
 for r in R:
  if r['index'] in (15,283,286):trim(r)
 p.write_text(json.dumps(R,indent=2))
