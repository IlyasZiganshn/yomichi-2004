from tri_cross import *
import hashlib,copy
from collections import defaultdict
rootout=Path('architect-10/cross/pruned');(rootout/'nature').mkdir(parents=True,exist_ok=True)
rows=json.loads(Path('architect-10/cross/masked-alpha.json').read_text())
groups=defaultdict(list)
for r in rows:
 if r['pairsWithOpaqueSamples']:groups[r['b']].append(r['a'])
# Exact source local model envelope: subtract only its occupied reservation in world,
# never shift/stomp original trees, never remove whole leaf cards when partially outside.
# Add 12mm clearance in world along each local axis, no global fog or paint.
def half_split(poly,normal,limit,inside=True):
 out=[];bad=[]
 if len(poly)<3:return out,bad
 x=poly[-1];dx=limit-x[:3]@normal
 for y in poly:
  dy=limit-y[:3]@normal
  if (dx>=0)!=(dy>=0):
   z=x+(y-x)*(dx/(dx-dy));out.append(z);bad.append(z)
  (out if dy>=0 else bad).append(y)
  x,dx=y,dy
 return out,bad
def subtract(poly,planes):
 rem=poly;outside=[]
 for n,d in planes:
  rem,bad=half_split(rem,n,d)
  if len(bad)>=3:outside.append(bad)
  if len(rem)<3:return outside
 return outside # rem fully inside forbidden volume
# local leaf coordinates -> architectural local model coords
def reservation(treeidx,houseidx):
 a=instances[treeidx];h=instances[houseidx]
 x=np.linalg.inv(imatrix(h))@imatrix(a);lo,hi=bounds(h['model']);sc=np.linalg.norm(imatrix(h)[:3,:3],axis=0)
 # Physically retained outside source envelope; trim local reservation only.
 lo=lo-.012/sc;hi=hi+.012/sc;planes=[]
 for k in range(3):
  planes.append((x[k,:3],hi[k]-x[k,3]));planes.append((-x[k,:3],-lo[k]+x[k,3]))
 return planes, x,lo,hi
def patch(idx,houseids):
 i=instances[idx];mid=i['model'];d,b=read(mid);q=copy.deepcopy(d);buf=bytearray(b);oldbark=[];newbark=[];stats=[]
 reservations=[reservation(idx,j)for j in houseids]
 def add(a,typ,ct,target,name=None,normflag=False):
  a=np.ascontiguousarray(a)
  while len(buf)%4:buf.extend(b'\0')
  off=len(buf);buf.extend(a.tobytes());j=len(q['bufferViews']);q['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':a.nbytes,'target':target})
  p={'bufferView':j,'componentType':ct,'count':len(a),'type':typ}
  if normflag:p['normalized']=True
  if name=='POSITION':p.update(min=a.min(0).tolist(),max=a.max(0).tolist())
  j=len(q['accessors']);q['accessors'].append(p);return j
 for mesh in q['meshes']:
  for prim in mesh['primitives']:
   mat=q['materials'][prim['material']]
   if mat.get('alphaMode')!='MASK':
    # bark byte-identical by retaining old accessors + binary buffer
    oldbark.append(prim['attributes'].copy());continue
   ks=list(prim['attributes']);assert ks[0]=='POSITION'
   arrays=[accessor(d,b,prim['attributes'][k])for k in ks]
   at=[d['accessors'][prim['attributes'][k]]for k in ks]
   stops=np.cumsum([0]+[a.shape[1]for a in arrays]);A=np.concatenate(arrays,axis=1).astype(float);I=accessor(d,b,prim['indices']).reshape(-1,3)
   newv=[];newi=[];oldarea=0;keeparea=0;cut=0;unaffected=0
   for ix in I:
    t=A[ix];P=t[:,:3];area=np.linalg.norm(np.cross(P[1]-P[0],P[2]-P[0]))*.5;oldarea+=area
    polys=[t]
    affected=False
    for planes,x,lo,hi in reservations:
     p=transform(P,x)
     if (p.max(0)<lo).any() or (p.min(0)>hi).any():continue
     # Do not split unaffected triangles against exterior planes.
     inter=t
     for n,z in planes:
      inter,_=half_split(inter,n,z)
      if len(inter)<3:break
     if len(inter)<3:continue
     affected=True
     polys=[u for poly in polys for u in subtract(poly,planes)]
    if affected:cut+=1
    else:unaffected+=1
    for poly in polys:
     poly=np.array(poly)
     for j in range(1,len(poly)-1):
      z=poly[[0,j,j+1]];P=z[:,:3];ar=np.linalg.norm(np.cross(P[1]-P[0],P[2]-P[0]))*.5
      if ar<=1e-10:continue
      keeparea+=ar;k=len(newv);newv.extend(z.tolist());newi.extend([k,k+1,k+2])
   V=np.array(newv)
   for k,a0,a1,s in zip(ks,stops[:-1],stops[1:],at):
    a=V[:,a0:a1]
    if k=='NORMAL':a=a/np.maximum(np.linalg.norm(a,axis=1)[:,None],1e-12)
    ct=s['componentType'];ty={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[ct]
    if ct!=5126:a=np.rint(a)
    prim['attributes'][k]=add(a.astype(ty),s['type'],ct,34962,k,s.get('normalized',False))
   prim['indices']=add(np.array(newi,'<u4'),'SCALAR',5125,34963)
   stats.append({'leafTrianglesBefore':len(I),'leafTrianglesAfter':len(newi)//3,'originalTrianglesOutsideUntouched':unaffected,'originalTrianglesClipped':cut,'canopyCardAreaBeforeM2Local':float(oldarea),'canopyCardAreaAfterM2Local':float(keeparea),'areaRetainedRatio':float(keeparea/max(oldarea,1e-10))})
 assert bytes(buf[:len(b)])==bytes(b)
 q['buffers'][0]['byteLength']=len(buf);q['asset'].setdefault('extras',{})['r16CanopyPrunedInstance']=idx
 s=json.dumps(q,separators=(',',':'),ensure_ascii=False).encode();s+=b' '*((-len(s))%4);buf+=b'\0'*((-len(buf))%4)
 raw=struct.pack('<III',0x46546c67,2,12+8+len(s)+8+len(buf))+struct.pack('<II',len(s),0x4e4f534a)+s+struct.pack('<II',len(buf),0x004e4942)+buf;gz=gzip.compress(raw,compresslevel=9,mtime=0)
 new=mid+'-pruned-i'+str(idx);url='nature/'+new+'.glb.gz';(rootout/url).write_bytes(gz)
 rec=dict(models[mid]);rec.update(id=new,url=url+'?v=r16',sourceSha256=hashlib.sha256(raw).hexdigest(),adaptedSourceSha256=hashlib.sha256(raw).hexdigest(),decodedBytes=len(raw),transferBytes=len(gz));rec.pop('embeddedFallbackSourceSha256',None)
 # prove bark primitive descriptors untouched
 nb=[p['attributes'] for m in q['meshes']for p in m['primitives'] if q['materials'][p['material']].get('alphaMode')!='MASK'];assert nb==oldbark
 return {'index':idx,'oldId':mid,'newId':new,'unchangedTransform':{k:v for k,v in i.items()if k!='model'},'obstructingBuildingIndices':houseids,'model':rec,'stats':stats,'barkByteUnchanged':True,'gzipSha256':hashlib.sha256(gz).hexdigest()}
if __name__=='__main__':
 out=[]
 for idx,hs in groups.items():
  rec=patch(idx,hs);out.append(rec);print(idx,rec['stats'],flush=True)
 (rootout/'receipt.json').write_text(json.dumps(out,indent=2))
