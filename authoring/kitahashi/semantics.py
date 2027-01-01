"""Re-associate frozen public geometry with the actual named source quads.
No mutable triangle index assumptions: verify every transformed vertex against
the released right-handed binary before altering a previous object.
"""
import collections,json,gzip,struct,sys
from pathlib import Path
import numpy as np
def load(f):return json.load(gzip.open(f,'rt'))
def compile_index(src,pub,out):
 s=src/'sources';world=json.loads((pub/'world.json').read_text());records=load(s/'r21-scene.json.gz')['geo'];allnew=[];removed=set(['Context real crown mass placeholder'])
 for k in world['replacements']:
  j=load(s/(k+'.json.gz'));cut=set(j.get('removeObjects',[]));removed|=cut;allnew=[v for v in allnew if v[3]not in cut]+j.get('geo',[])
 records=[v for v in records if v[3]not in removed]+allnew;del allnew
 raw=np.frombuffer(gzip.decompress((pub/'scene.bin.gz').read_bytes()),dtype=np.dtype([('p','<f4',(3,)),('r','u1',(16,))])).reshape(-1,3)['p'];ids=np.empty(len(raw),dtype='<u2');names={};idx=0;batch=[];start=0
 def compare():
  chunk=np.array(batch,dtype='<f4')
  if not np.array_equal(chunk,raw[start:start+len(chunk)]):raise AssertionError('Source mismatch at vertex batch '+str(start))
 for vs,n,c,name,uv,r,*extra in records:
  if len(vs)!=4 or len(n)!=3:continue
  if name not in names:names[name]=len(names)
  for a,b,c in [(vs[0],vs[1],vs[2]),(vs[0],vs[2],vs[3])]:
   if a==b or a==c or b==c:continue
   dx,dy,dz=[b[k]-a[k] for k in range(3)];ex,ey,ez=[c[k]-a[k]for k in range(3)];nn=(dy*ez-dz*ey,dz*ex-dx*ez,dx*ey-dy*ex)
   if sum(v*v for v in nn)<1e-14:continue
   if sum(nn[k]*n[k]for k in range(3))<0:b,c=c,b
   batch.append([a,b,c]);ids[idx]=names[name];idx+=1
   if len(batch)==4096:compare();batch=[];start=idx
 if batch:compare()
 assert idx==len(raw);out.mkdir(parents=True,exist_ok=True);(out/'ids.u16.gz').write_bytes(gzip.compress(ids.tobytes(),mtime=0));(out/'names.json').write_text(json.dumps(list(names),ensure_ascii=False));print(len(raw),len(names),'checked canonical triangles')
if __name__=='__main__':compile_index(*map(Path,sys.argv[1:4]))
