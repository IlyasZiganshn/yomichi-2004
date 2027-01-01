import json,numpy as np
from pathlib import Path
j=json.load(open('south-r20/junction8-source-crossings.json'));g=json.load(open('south-r20/junction8-grade-receipt.json'))
r=np.memmap('r20-bake/night/mixed.f32','<f4','r').reshape(-1,12);edges=[]
for name,q in g.items():
 t=np.array(q['surfaceGrid'])
 for side in [0,-1]:
  for a,b in zip(t[:-1,side],t[1:,side]):edges.append((name,side,a,b))
a=np.array([e[2]for e in edges]);b=np.array([e[3]for e in edges]);ab=b-a;d=ab[:,[0,2]]
res=[]
for q in j['strictPairs']:
 if q['newSurface']!='return' or q['sourceUpNormal']>.7:continue
 p=np.array(q['center']);t=np.clip(np.sum((p[[0,2]]-a[:,[0,2]])*d,axis=1)/np.sum(d*d,axis=1),0,1);H=a+t[:,None]*ab;i=np.argmin(np.linalg.norm(H[:,[0,2]]-p[[0,2]],axis=1));edge=H[i];dist=float(np.linalg.norm(edge[[0,2]]-p[[0,2]]));old=r[q['sourcePackedTri'],:9].reshape(3,3)
 result=dict(q,route=edges[i][0],side=edges[i][1],sourceBounds=[old.min(0).tolist(),old.max(0).tolist()],edgeHeight=float(edge[1]),heightBelowEdgeM=float(edge[1]-p[1]),horizontalGapM=dist)
 res.append(result)
print('side joins',len(res),'maxHorizontalGap',max(x['horizontalGapM']for x in res),'minimumBelowNewEdge',min(x['heightBelowEdgeM']for x in res),'maxSourceY',max(x['sourceBounds'][1][1]for x in res))
print([(q['sourcePackedTri'],round(q['heightBelowEdgeM'],4),round(q['lengthM'],4))for q in res])
Path('south-r20/return-contact-audit8.json').write_text(json.dumps({'sourceInput':j['sourceCaptureInputDigest'],'contacts':res,'classification':'existing low curb crossing under engineered road top, forming side-to-curb joints. No source top crossing. Actual render inspection still required for joint seam and drainage.'},indent=2))
