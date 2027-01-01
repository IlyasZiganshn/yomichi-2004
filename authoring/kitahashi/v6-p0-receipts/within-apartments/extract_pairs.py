from pathlib import Path
import numpy as np,json,subprocess,hashlib,sys
P=Path(__file__).resolve().parents[1];R=P.parent;D=R/'qa-v6/final-geometry-audit';T=np.dtype([('xyz','<f4',(3,3)),('owner','<u4'),('material','<u4'),('face','<u4'),('flags','<u4')]);doc=json.loads((D/'extraction.json').read_text());w=np.memmap(D/'world-triangles.bin',T,mode='r');exe=P/'QA/overlap-detail';subprocess.run(['g++','-std=c++17','-O3',str(R/'nature-v6-r3-proof/overlap_detail.cpp'),'-o',str(exe)],check=True);out=[];groups={}
for own in (2817,2823):
 A=w[w['owner']==own];assert len(A)>0;B=P/'QA'/f'owner-{own}.tri.bin';A.tofile(B);detail=P/'QA'/f'owner-{own}.pairs.tsv';r=P/'QA'/f'owner-{own}.groups.tsv';log=subprocess.run([str(exe),str(B),str(r),str(len(A)),str(detail)],capture_output=True,text=True,check=True).stderr;print(own,doc['owners'][own],log)
 for l in detail.read_text().splitlines():
  v=list(map(float,l.split()));i,j=map(int,v[:2]);a,b=A[i],A[j];ma=doc['materials'][int(a['material'])]['index'];mb=doc['materials'][int(b['material'])]['index'];base=lambda k:{10:1,13:6,11:4,12:5}.get(k,k);k=tuple(sorted((base(ma),base(mb))));f,g=sorted((int(a['face']),int(b['face'])));key=(f,g);kind=(k,v[4]>0);groups[kind]=groups.get(kind,0)+1
  if k not in ((0,7),(0,6),(1,6)):continue
  if any(not d['sourceFaces']==[f,g] for d in []):pass
  out.append(dict(owner=own,sourceFaces=[int(a['face']),int(b['face'])],materials=[ma,mb],baseMaterials=[base(ma),base(mb)],sameWinding=v[4]>0,exactAreaM2=v[2],nearAreaM2=v[3],signedPlaneSepWorldM=v[5:7],worldProjectionAxis=int(v[7]),worldPolygonUV=np.array(v[9:]).reshape(-1,2).tolist(),worldVertsA=a['xyz'].tolist(),worldVertsB=b['xyz'].tolist(),flags=[int(a['flags']),int(b['flags'])]))
(P/'QA/target-pairs.json').write_text(json.dumps(out,indent=2));print('target pairs',len(out));print(sorted(groups.items()))
