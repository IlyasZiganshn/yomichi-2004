import gzip,json,struct,sys,collections,itertools
import numpy as np
from pathlib import Path
def glb(p):
 data=gzip.decompress(Path(p).read_bytes()) if str(p).endswith('.gz') else Path(p).read_bytes();n=struct.unpack_from('<I',data,12)[0];return json.loads(data[20:20+n]),data[28+n:]
def load(p):
 d,buf=glb(p); rows=[]
 def acc(i):
  a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];cnt={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']];dt={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']];o=v.get('byteOffset',0)+a.get('byteOffset',0);return np.frombuffer(buf,dt,count=a['count']*cnt,offset=o).reshape(-1,cnt)
 for pi,pr in enumerate(d['meshes'][0]['primitives']):
  a=pr['attributes'];p=acc(a['POSITION']);u=acc(a['TEXCOORD_0']);ids=acc(pr['indices']).reshape(-1,3);n=acc(a['NORMAL']);
  for ti,ix in enumerate(ids):rows.append((pi,ti,d['materials'][pr['material']]['name'],p[ix].astype(float),u[ix].astype(float),n[ix].astype(float)))
 return d,rows
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def intersect(a,b):
 for i in range(3):
  p,q=b[i],b[(i+1)%3];edge=q-p;out=[]
  if not len(a):return 0.
  for j in range(len(a)):
   u,v=a[j-1],a[j];du=cross(edge,u-p);dv=cross(edge,v-p)
   if (du>=-1e-11)!=(dv>=-1e-11):out.append(u+(v-u)*du/(du-dv))
   if dv>=-1e-11:out.append(v)
  a=np.array(out)
 return abs(sum(cross(a[i-1],a[i]) for i in range(len(a))))*.5 if len(a)>2 else 0.
def audit(p):
 d,rows=load(p);grp=collections.defaultdict(list);deg=0;uvbad=0;badn=0
 for i,(_,_,m,a,u,n) in enumerate(rows):
  k=np.cross(a[1]-a[0],a[2]-a[0]);ln=np.linalg.norm(k)
  if ln<1e-10:deg+=1;continue
  if abs(cross(u[1]-u[0],u[2]-u[0]))<1e-10:uvbad+=1
  if np.any(abs(np.linalg.norm(n,axis=1)-1)>1e-4):badn+=1
  k/=ln;dist=float(np.dot(k,a[0]));key=tuple(np.round(np.r_[k,dist],4));ax=np.argmax(abs(k));y=np.delete(a,ax,axis=1)
  if cross(y[1]-y[0],y[2]-y[0])<0:y=y[::-1].copy()
  grp[key].append((i,y,y.min(0),y.max(0),abs(k[ax])))
 hits=[]
 for g,items in grp.items():
  items.sort(key=lambda z:z[2][0])
  for i,(a,ap,al,ah,n) in enumerate(items):
   for b,bp,bl,bh,n2 in items[i+1:]:
    if bl[0]>=ah[0]-1e-7:break
    if min(ah[1],bh[1])-max(al[1],bl[1])<=1e-7:continue
    z=intersect(ap,bp)/n
    if z>1.e-6:hits.append((z, rows[a][:3],rows[b][:3],rows[a][3].tolist(),rows[b][3].tolist()))
 print(p,'tri',len(rows),'deg',deg,'UV',uvbad,'norm',badn,'overlap',len(hits),'area',sum(x[0] for x in hits),flush=True)
 hits.sort(reverse=True)
 print(json.dumps(hits[:40],indent=1))
 return {'triangles':len(rows),'degenerate':deg,'uvCollapsed':uvbad,'normalInvalid':badn,'positiveAreaSameFacingOverlaps':len(hits),'overlapArea':sum(x[0] for x in hits),'examples':hits[:40]}
if __name__=='__main__':
 p=sys.argv[1];a=audit(p);Path(sys.argv[2]).write_text(json.dumps(a,indent=2))
