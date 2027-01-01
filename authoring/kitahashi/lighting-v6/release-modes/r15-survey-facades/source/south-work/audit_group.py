import gzip,json,struct,hashlib,sys
from pathlib import Path
import numpy as np

from collections import defaultdict
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def area(p):
 if len(p)<3:return 0.
 return .5*abs(sum(cross(p[k],p[(k+1)%len(p)]) for k in range(len(p))))
def overlap(p,q):
 # CCW clips.
 if sum(cross(q[k],q[(k+1)%len(q)]) for k in range(len(q)))<0:q=q[::-1]
 l=list(p)
 for i in range(3):
  a=q[i];v=q[(i+1)%3]-a
  out=[]
  if not l:return 0.
  x=l[-1];sx=cross(v,x-a)
  for y in l:
   sy=cross(v,y-a)
   if (sx>=-1e-9)!=(sy>=-1e-9):
    t=sx/(sx-sy) if sx!=sy else 0;out.append(x+(y-x)*t)
   if sy>=-1e-9:out.append(y)
   x,sx=y,sy
  l=out
 return area(l)

def read(raw):
 l=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+l]);buf=raw[l+28:]
 def a(i):
  x=d['accessors'][i];v=d['bufferViews'][x['bufferView']];dt=np.dtype({5126:'f4',5125:'u4',5123:'u2'}[x['componentType']]);n={'VEC3':3,'SCALAR':1,'VEC2':2,'VEC4':4}[x['type']];return np.ndarray((x['count'],n),dtype=dt,buffer=buf,offset=v.get('byteOffset',0)+x.get('byteOffset',0),strides=(v.get('byteStride',dt.itemsize*n),dt.itemsize)).copy()
 return d,a
model=sys.argv[1];old,a=read(gzip.decompress(Path('r13/imports/architecture/'+model+'.glb.gz').read_bytes()))
new,b=read(Path('south-work/out-shared/'+model+'.glb').read_bytes())
r=json.load(open('south-work/out-shared/'+model+'-receipt.json'));oldp=old['meshes'][0]['primitives'];newp=new['meshes'][0]['primitives'];atlas=next(p for p in oldp if old['materials'][p['material']]['name']=='Photogrammetric facade colour');oldp=[p for p in oldp if p is not atlas];N=len(oldp)
def corners(a,p,k):
 return a(p['attributes'][k])[a(p['indices']).reshape(-1,3)]
for i in range(N):
 assert all(np.array_equal(corners(a,oldp[i],k),corners(b,newp[i],k)) for k in ['POSITION','NORMAL','TEXCOORD_0'])
for p,(k,ii) in zip(newp[N:],[(k,v) for k,v in r['sourceFaceIndicesByMaterial'].items() if v]):
 for akey in ['POSITION','NORMAL']:
  assert np.array_equal(corners(a,atlas,akey)[ii],corners(b,p,akey))
uvs=0;alltris=[]
for p in newp:
 t=corners(b,p,'POSITION');uv=corners(b,p,'TEXCOORD_0');x,y=uv[:,1]-uv[:,0],uv[:,2]-uv[:,0];u=np.abs(x[:,0]*y[:,1]-x[:,1]*y[:,0])*.5;uvs+=int(np.count_nonzero(u<1e-10))
 for j,tri in enumerate(t):
  crossvec=np.cross(tri[1]-tri[0],tri[2]-tri[0]);norm=crossvec/np.linalg.norm(crossvec);alltris.append((p['material'],j,tri,norm))
# Detect cross material positive area coplanar same-facing pairs introduced only by split.
pairs=[]
for k,(mi,i,t,n) in enumerate(alltris):
 ax=np.argmax(abs(n));axs=[j for j in range(3) if j!=ax];p0=t[:,axs].astype(np.float64)
 if mi<len(old['materials']):continue
 for mj,j,s,m in alltris[k+1:]:
  if mi==mj or mj<len(old['materials']) or n@m<.999999:continue
  if np.max(abs((s-t[0])@n))>1e-5:continue
  if np.any(t.max(0)<s.min(0)-1e-5) or np.any(s.max(0)<t.min(0)-1e-5):continue
  ar=overlap(p0,s[:,axs].astype(np.float64))/abs(n[ax])
  if ar>1e-6:pairs.append([mi,i,mj,j,float(ar)])
report={'geometryCornerExact':True,'triangles':len(alltris),'newCollapsedUV':uvs,'splitCoplanarCrossMaterialPairs':pairs,'totalArea':sum(x[-1] for x in pairs)}
Path('south-work/out-shared/'+model+'-geometry-audit.json').write_text(json.dumps(report,indent=2));print(report)
