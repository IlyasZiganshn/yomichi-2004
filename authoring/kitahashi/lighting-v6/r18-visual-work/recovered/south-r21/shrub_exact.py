import numpy as np,json,collections
from pathlib import Path
exec(Path('south-r20/source_exact_cross3.py').read_text().split("p=Path('south-r20/")[0])
p=json.load(open('south-r20/shrub-relocation.json'));s0,s1=p['sourceTriangleRange'];d=np.array(p['delta'])
source=np.memmap('r20-bake/night/mixed.f32','<f4','r').reshape(-1,12);A=np.array(source[s0:s1,:9]).reshape(-1,3,3).astype(float)+d;lo=A.min((0,1))-.001;hi=A.max((0,1))+.001;B=[];idx=[]
for start in range(0,len(source),100000):
 t=np.array(source[start:start+100000,:9]).reshape(-1,3,3);k=np.where(((t.min(1)<=hi)&(t.max(1)>=lo)).all(1))[0];k=k[((k+start)<s0)|((k+start)>=s1)]
 if len(k):B.append(t[k]);idx.extend((k+start).tolist())
B=np.concatenate(B).astype(float);mn=B.min(1);mx=B.max(1);idx=np.array(idx);raw=[]
for i,a in enumerate(A):
 k=np.flatnonzero(((mn<=a.max(0))&(mx>=a.min(0))).all(1))
 if not len(k):continue
 by={}
 for j,x in segment_triangles(a,B[k])+segment_triangles_reverse(a,B[k]):by.setdefault(j,[]).append(x)
 for j,x in by.items():
  if len(x)<2:continue
  t=np.array(x);l=float(np.linalg.norm(t[:,None]-t[None,:],axis=2).max())
  if l<.0005:continue
  raw.append({'shrubTriangle':i,'sourcePackedTri':int(idx[k[j]]),'intersectionLengthM':l,'center':t.mean(0).tolist()})
print('actual remaining candidate source triangles',len(B),'pairs',len(raw));print(raw[:15])
Path('south-r20/shrub-relocation-crossings.json').write_text(json.dumps({'placement':p,'exactSourceBroadCandidateTriangles':len(B),'strictPairs':raw,'note':'root/soil intersection below planting surface is intentional; any above-grade interpenetration requires review'},indent=2))
