import numpy as np
import struct,json,gzip,sys
from pathlib import Path
OUT=Path('out')
def read(path):
 raw=path.read_bytes()
 n=struct.unpack_from('<I',raw,12)[0]
 d=json.loads(raw[20:20+n]);buf=raw[28+n:]
 def a(k):
  x=d['accessors'][k];v=d['bufferViews'][x['bufferView']]
  D={5126:'<f4',5125:'<u4'}[x['componentType']]
  size={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[x['type']]
  r=np.frombuffer(buf,dtype=D,count=x['count']*size,offset=v.get('byteOffset',0)+x.get('byteOffset',0))
  return r.reshape((-1,size))
 return raw,d,a
from collections import defaultdict
def area(p):
 if len(p)<3:return 0
 p=np.asarray(p);return .5*abs(np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1)))
def clip(p,q):
 def cross(a,b):return a[0]*b[1]-a[1]*b[0]
 if sum(cross(q[k],q[(k+1)%3]) for k in range(3))<0:q=q[::-1]
 l=list(p)
 for i in range(3):
  a=q[i];v=q[(i+1)%3]-a;out=[]
  if not l:return 0
  x=l[-1];sx=cross(v,x-a)
  for y in l:
   sy=cross(v,y-a)
   if (sx>=-1e-9)!=(sy>=-1e-9):out.append(x+(y-x)*sx/(sx-sy))
   if sy>=-1e-9:out.append(y)
   x,sx=y,sy
  l=out
 return area(l)
def audit(path):
 raw,d,a=read(path);T=[];M=[];UV=[];normerr=0;tangerr=0;invalidUV=0
 for p in d['meshes'][0]['primitives']:
  ix=a(p['indices']).reshape(-1,3);q=a(p['attributes']['POSITION'])[ix].astype(float);u=a(p['attributes']['TEXCOORD_0'])[ix].astype(float) if 'TEXCOORD_0' in p['attributes'] else None;ns=a(p['attributes']['NORMAL']).astype(float)
  normerr+=int(np.sum(abs(np.linalg.norm(ns,axis=1)-1)>1e-4))
  if 'TANGENT'in p['attributes']:
   tt=a(p['attributes']['TANGENT']).astype(float);tangerr+=int(np.sum(abs(np.linalg.norm(tt[:,:3],axis=1)-1)>1e-4)+np.sum(abs(np.sum(tt[:,:3]*ns,axis=1))>1e-4))
  uvarea=np.ones(len(q))
  if u is not None:
   x,y=u[:,1]-u[:,0],u[:,2]-u[:,0];uvarea=abs(x[:,0]*y[:,1]-x[:,1]*y[:,0])*.5
  invalidUV+=int(np.sum(uvarea<1e-10));T.extend(q);M.extend([p['material']]*len(q));UV.extend(uvarea)
 t=np.array(T);mat=np.array(M);cr=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);ar=np.linalg.norm(cr,axis=1)*.5;n=cr/np.maximum(1e-15,2*ar[:,None]);groups=defaultdict(list)
 for i in range(len(t)):
  p=float(n[i]@t[i,0]);key=tuple(np.rint(n[i]*1e5).astype(int))+ (round(p,4),);groups[key].append(i)
 pairs=[]
 for key,ii in groups.items():
  if len(ii)<2:continue
  ax=int(np.argmax(abs(n[ii[0]])));axs=[i for i in range(3)if i!=ax];q=t[ii][:,:,axs];mins=q.min(1);maxs=q.max(1);order=np.argsort(mins[:,0])
  for u,j in enumerate(order):
   js=order[u+1:np.searchsorted(mins[order,0],maxs[j,0]-1e-7,side='right')]
   js=js[(mins[js,1]<maxs[j,1]-1e-7)&(maxs[js,1]>mins[j,1]+1e-7)]
   for k in js:
    a0,b0=ii[j],ii[k]
    if False:continue
    if np.max(abs((t[b0]-t[a0,0])@n[a0]))>1e-5:continue
    over=clip(q[j],q[k])/abs(n[a0,ax])
    if over>1e-6:
     pairs.append({'a':int(a0),'b':int(b0),'materialA':d['materials'][mat[a0]]['name'],'materialB':d['materials'][mat[b0]]['name'],'area':float(over),'center':t[a0].mean(0).tolist()})
 pairs.sort(key=lambda r:r['area'],reverse=True)
 r={'file':path.name,'triangles':len(t),'geometryDegenerate':int(np.sum(ar<1e-10)),'collapsedUV':invalidUV,'normalErrors':normerr,'tangentErrors':tangerr,'crossMaterialSameFacingCoplanarCount':len(pairs),'area':sum(p['area']for p in pairs),'pairs':pairs[:100]}
 (OUT/(path.stem+'-all-overlap.json')).write_text(json.dumps(r,indent=2));print({k:v for k,v in r.items()if k!='pairs'},flush=True);print(pairs[:3],flush=True)
 return r
if __name__=='__main__':
 paths=[OUT/x for x in sys.argv[1:]] if len(sys.argv)>1 else sorted((OUT/'architecture').glob('*.glb'));r=[audit(p)for p in paths];(OUT/'audit-all-overlap.json').write_text(json.dumps(r,indent=2))
