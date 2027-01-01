"""Audit the final shipping binary fields against their original 5c spatial atlas,
using only boundary pairs shared by *the same kept* coplanar surfaces. Unity is
same-illumination; a physically real colour difference elsewhere is not a seam.
"""
import struct,sys,gzip,json,collections
import numpy as np
from pathlib import Path
from pack_mixed import oldD
D,O=map(Path,sys.argv[1:3]);T=np.frombuffer(gzip.decompress((D/'scene.bin.gz').read_bytes()),oldD).reshape(-1,3);P=T['p'];L=np.array([.2126,.7152,.0722]);coord=np.array([[0,0],[1,0],[0,1]])
def atlas(p):
 d=gzip.decompress(p.read_bytes());m,N,n,S,t=struct.unpack_from('<5I',d);assert m==0x32534659 and N==len(T);ids=np.frombuffer(d,'<u4',n,20);A=np.frombuffer(d,'<f2',offset=20+4*n).reshape(-1,t*S,4).astype('f4');return {k:A[(i//t)*S:(i//t+1)*S,(i%t)*S:(i%t+1)*S,:3] for i,k in enumerate(ids)}
a=atlas(D/'surface-field.bin.gz');b=atlas(O/'surface-field.bin.gz');keep=sorted(set(a)&set(b));edge=collections.defaultdict(list);norm={}
for it in keep:
 t=P[it];n=np.cross(t[1]-t[0],t[2]-t[0]);norm[it]=n/max(1e-12,np.linalg.norm(n));
 for i,j in [(0,1),(1,2),(2,0)]:
  aa,bb=tuple(t[i]),tuple(t[j]);
  if bb<aa:aa,bb=bb,aa;i,j=j,i
  edge[aa,bb].append((it,i,j))

def sample(A,p,q,t):
 S=A.shape[0];U,V=(S-1)*((1-t)*coord[p]+t*coord[q]);u,v=int(U),int(V);x=U-u;y=V-v;uu=min(S-1,u+1);vv=min(S-1,v+1);return ((A[v,u]*(1-x)+A[v,uu]*x)*(1-y)+(A[vv,u]*(1-x)+A[vv,uu]*x)*y)@L
result=collections.defaultdict(list)
for seg,v in edge.items():
 if len(v)!=2:continue
 (i,x,y),(j,u,z)=v
 if norm[i]@norm[j]<.9999:continue
 midpoint=(np.array(seg[0])+np.array(seg[1]))*.5;g=['town'];
 if -21<midpoint[0]<-14 and -64<midpoint[2]<-55:g+=['repair shop']
 if abs(midpoint[0])<5 and midpoint[1]<.3:g+=['street and sidewalk']
 for f in [.2,.4,.6,.8]:
  value=[]
  for src in [a,b]:
   x1,x2=sample(src[i],x,y,f),sample(src[j],u,z,f);value.append(2*abs(x1-x2)/max(.025,x1+x2))
  for k in g:result[k].append(value)
q={}
for k,v in result.items():
 v=np.array(v);q[k]={'pairs':len(v),'oldMedian':float(np.median(v[:,0])),'newMedian':float(np.median(v[:,1])),'oldP90':float(np.quantile(v[:,0],.9)),'newP90':float(np.quantile(v[:,1],.9)),'above25pctOld':int((v[:,0]>.25).sum()),'above25pctNew':int((v[:,1]>.25).sum())}
(O/'receiver-seam-audit.json').write_text(json.dumps(q,indent=2));print(q)
