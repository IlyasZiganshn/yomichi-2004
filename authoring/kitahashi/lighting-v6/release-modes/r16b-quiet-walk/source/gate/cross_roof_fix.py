"""Cross-owner audit of the exact right/south generated mesh in the actual R16
world frame; static scene and nearby imported triangle geometry. Candidate
same-facing coplanar pairs >1 mm², plane tolerance 0.15mm."""
import sys,json,gzip,struct,math,itertools
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
sys.path.insert(0,'../commerce-r16')
from detail_inspect import tridata
ROOT=Path('../r16-b');D=json.load(open(ROOT/'imports/placements.json'));M={q['id']:q for q in D['models']}
def glb(p):
 b=gzip.decompress(Path(p).read_bytes());z=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+z]),b[28+z:]
def rot_quat(q):
 x,y,z,w=q;return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def rowM(q):
 if 'matrix' in q:return np.array(q['matrix']).reshape(4,4).T
 if 'quaternion'in q:r=rot_quat(q['quaternion'])
 elif 'rotation'in q:r=rot_quat(q['rotation'])
 else:
  y=q.get('yaw',0);r=np.array([[math.cos(y),0,math.sin(y)],[0,1,0],[-math.sin(y),0,math.cos(y)]])
 s=q.get('scale',[1,1,1]);s=[s]*3 if isinstance(s,(int,float)) else s;r=r@np.diag(s)
 m=np.eye(4);m[:3,:3]=r;m[:3,3]=q.get('position',q.get('translation',[0,0,0]));return m
def transform(t,m):return t@m[:3,:3].T+m[:3,3]
r=json.load(open('roof-fix/receipt.json'));G,B=glb('roof-fix/kyoto-gate.glb.gz');newset={a['primitive'] for a in r['components']}
NEW=[];NID=[]
for i,p in enumerate(G['meshes'][0]['primitives']):
 if i not in newset or G['materials'][p['material']].get('alphaMode','OPAQUE')!='OPAQUE':continue
 _,_,t,n,A=tridata(G,B,p);t=t[A>1e-9]+np.array([17.395,0,23.74]);NEW.append(t);NID.extend([(i,k,G['materials'][p['material']]['name']) for k in np.where(A>1e-9)[0]])
NEW=np.concatenate(NEW);lo=NEW.min((0,1))-.01;hi=NEW.max((0,1))+.01
OTH=[];OID=[];owners=Counter()
def add(t,ids,owner):
 mask=np.all((t.min(1)<=hi)&(t.max(1)>=lo),axis=1)
 if mask.any():OTH.append(t[mask]);OID.extend([(owner,*ids[i])for i in np.where(mask)[0]]);owners[owner]+=int(sum(mask))
# Original world, source static triangles near candidate.
raw=gzip.decompress((ROOT/'scene.bin.gz').read_bytes());W=json.load(open(ROOT/'world.json'));t=np.ndarray((W['tris']*3,3),dtype='<f4',buffer=raw,strides=(28,4)).reshape(-1,3,3).astype('f8')
mask=np.all((t.min(1)<=hi)&(t.max(1)>=lo),axis=1);ii=np.where(mask)[0];OTH.append(t[mask]);OID.extend([('static-world',int(k),'legacy static')for k in ii]);owners['static-world']+=len(ii)
# all nearby imported models; conservative placement prefilter 22 m from target,
# then exact transformed triangle AABB. Hierarchical transforms handled.
cache={}
for k,ins in enumerate(D['instances']):
 if ins['model']=='arch-kyoto-gate':continue
 pos=np.array(ins['position'])
 if np.any(pos<lo-22)or np.any(pos>hi+22):continue
 rid=ins['model'];model=M[rid];file=ROOT/'imports'/model['url'].split('?')[0]
 if rid not in cache:
  j,b=glb(file);cache[rid]=(j,b)
 else:j,b=cache[rid]
 stack=[(idx,rowM(ins))for idx in j['scenes'][j.get('scene',0)]['nodes']]
 while stack:
  ni,m0=stack.pop();node=j['nodes'][ni];m=m0@rowM(node)
  for c in node.get('children',[]):stack.append((c,m))
  if 'mesh' not in node:continue
  mi=node['mesh']
  for pi,p in enumerate(j['meshes'][mi]['primitives']):
   mt=j.get('materials',[{}])[p.get('material',0)]
   if mt.get('alphaMode','OPAQUE')!='OPAQUE':continue
   _,I,t,N,A=tridata(j,b,p)
   t=transform(t,m)
   valid=A>1e-9
   add(t[valid],[(pi,int(b),mt.get('name',''))for b in np.where(valid)[0]],rid+' / '+str(k))
# compare exact coplanarity of new vs nearby other owners
OTH=np.concatenate(OTH);N=np.cross(OTH[:,1]-OTH[:,0],OTH[:,2]-OTH[:,0]);N=N/np.maximum(1e-12,np.linalg.norm(N,axis=1))[:,None]
n0=np.cross(NEW[:,1]-NEW[:,0],NEW[:,2]-NEW[:,0]);n0=n0/np.maximum(1e-12,np.linalg.norm(n0,axis=1))[:,None]
mn=OTH.min(1);mx=OTH.max(1);mn0=NEW.min(1);mx0=NEW.max(1);bins=defaultdict(list);step=.35
def keys(a,b):
 i=np.floor((a-.0002)/step).astype(int);j=np.floor((b+.0002)/step).astype(int);return itertools.product(*(range(i[k],j[k]+1)for k in range(3)))
for k in range(len(OTH)):
 for q in keys(mn[k],mx[k]):bins[q].append(k)
def area(A,B):
 def c(a,b):return a[0]*b[1]-a[1]*b[0]
 if c(B[1]-B[0],B[2]-B[0])<0:B=B[::-1]
 P=np.array(A)
 for k in range(3):
  a=B[k];v=B[(k+1)%3]-a;out=[]
  for i in range(len(P)):
   q=P[i];r=P[(i+1)%len(P)];s=c(v,q-a);t=c(v,r-a)
   if s>=-1e-10:out.append(q)
   if (s>1e-10 and t< -1e-10)or(s< -1e-10 and t>1e-10):out.append(q+(r-q)*s/(s-t))
  if len(out)<3:return 0.
  P=np.array(out)
 return abs(sum(c(P[i],P[(i+1)%len(P)])for i in range(len(P))))*.5
cand=0;over=[]
for i,t in enumerate(NEW):
 n=n0[i];s=set()
 for q in keys(mn0[i],mx0[i]):s.update(bins[q])
 if not s:continue
 ii=np.array(list(s),int);ii=ii[np.all((mx[ii]>=mn0[i]-.00015)&(mn[ii]<=mx0[i]+.00015),axis=1)]
 if not len(ii):continue
 ii=ii[N[ii]@n>.99999]
 if not len(ii):continue
 ii=ii[np.max(abs(np.einsum('ijk,k->ij',OTH[ii]-t[0],n)),axis=1)<.00015];cand+=len(ii)
 if not len(ii):continue
 axis=int(np.argmax(abs(n)));axes=[j for j in range(3)if j!=axis]
 for j in ii:
  A=area(t[:,axes],OTH[j][:,axes])/max(abs(n[axis]),1e-12)
  if A>1e-6:over.append(dict(a=NID[i],b=OID[j],area=A,worldA=t.tolist()))
out=dict(newOpaque=len(NEW),nearOtherOpaque=len(OTH),owners=dict(owners),nearCoplanarCandidates=cand,positiveAreaPairs=len(over),examples=over)
Path('roof-fix/cross-placement.json').write_text(json.dumps(out,indent=2,default=lambda z:z.item())+'\n')
print('Cross-owner',len(NEW),len(OTH),cand,'positive',len(over),Counter(q['b'][0]for q in over))
