"""Extract only watertight opaque rectangles from consecutive *real* GPU triangles. Source person-facing geometry remains unchanged."""
from pathlib import Path
import sys,json,gzip,numpy as np,hashlib,math
B=Path(sys.argv[1]);o=Path(sys.argv[2]);world=json.loads((B/'world.json').read_text());b=np.frombuffer(gzip.decompress((B/'scene.bin.gz').read_bytes()),np.dtype([('pos','<f4',3),('fl','i1',4),('uv','<f4',2),('rgba','u1',4)])).reshape(-1,3)
p=b['pos'];n=b['fl'][:,0];r=b['rgba'][:,0,3];width=np.linalg.norm(p[:,2]-p[:,0],axis=1);area=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)/2
potential=(n[:,3]!=1)&(n[:,3]!=2)&(area>1.5)&(abs(n[:,:3]).max(axis=1)==127)&(np.count_nonzero(n[:,:3],axis=1)==1)
out={};N=0
for i in np.flatnonzero(potential[:-1]&potential[1:]):
 if not(np.array_equal(n[i],n[i+1])and np.array_equal(p[i,0],p[i+1,0])and np.array_equal(p[i,2],p[i+1,1])):continue
 a=np.array([*p[i],p[i+1,2]]);h=np.argmax(abs(n[i,:3]));jj=[j for j in range(3)if j!=h];lo=a.min(0);hi=a.max(0);size=hi-lo
 if size[h]>1e-6 or min(size[jj])<1.3 or float(size[jj].prod())<4 or max(size[jj])>44 or a[:,1].max()<.50:continue
 corners={(float(v[jj[0]]),float(v[jj[1]]))for v in a}
 if len(corners)!=4 or any(x not in [lo[jj[0]],hi[jj[0]]] or y not in [lo[jj[1]],hi[jj[1]]]for x,y in corners):continue
 # Matching diagonals ensure the rectangular projection is filled by both submitted triangles (not two same-side triangles).
 if abs(float(area[i]+area[i+1]-size[jj].prod()))>1e-5*size[jj].prod():continue
 d01=np.abs(p[i,0,jj]-p[i,2,jj])
 if not np.allclose(d01,size[jj],rtol=1e-6,atol=1e-7):continue
 cr0=np.cross(p[i,1]-p[i,0],p[i,2]-p[i,0]);cr1=np.cross(p[i+1,1]-p[i+1,0],p[i+1,2]-p[i+1,0])
 if float(np.dot(cr0,cr1))<=0:continue
 N+=1;key=tuple(np.round(np.r_[lo,hi],4).astype(float));out[key]=[int(h),*[round(float(v),5)for v in lo],*[round(float(v),5)for v in hi]]
occ=list(out.values());o.write_text(json.dumps({'source':world['sourceSha'],'count':len(occ),'rectangles':occ},separators=(',',':')));print(N,len(occ))
