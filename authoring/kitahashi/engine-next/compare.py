#!/usr/bin/env python3
import argparse,json
from pathlib import Path
from PIL import Image
import numpy as np
a=argparse.ArgumentParser();a.add_argument('reference',type=Path);a.add_argument('test',type=Path);x=a.parse_args()
r=json.loads((x.reference/'report.json').read_text());t=json.loads((x.test/'report.json').read_text());tests={v['name']:v for v in t['captures']}
summary=[]
for p in r['captures']:
 k=p['name'];assert k in tests,'missing view '+k
 A=np.asarray(Image.open(x.reference/(k+'.png')).convert('RGB'),dtype=np.int16)
 B=np.asarray(Image.open(x.test/(k+'.png')).convert('RGB'),dtype=np.int16)
 assert A.shape==B.shape
 d=np.abs(A-B);q=d.max(axis=2); pix=int((q>0).sum());nz=int((q>2).sum())
 row={'view':k,'dimensions':list(A.shape[:2][::-1]),'differentPixels':pix,'fraction':pix/q.size,'over2':nz,'max':int(q.max()),'meanRGB':float(d.mean()),'referenceSeconds':p['captureSeconds'],'testSeconds':tests[k]['captureSeconds']}
 for v,prefix in [(p,'reference'),(tests[k],'test')]:
  diag=v['diagnostics'];row[prefix+'Triangles']=diag['imports']['visibleTriangles']+diag['visibleTris'];row[prefix+'DrawCalls']=diag['imports']['drawCalls'];row[prefix+'Mirror']=diag.get('mirrors');row[prefix+'Timing']=diag.get('frameTiming')
 summary.append(row)
result={'reference':r['mode'],'test':t['mode'],'exact':all(v['differentPixels']==0 for v in summary),'nearExact':all(v['max']<=2 or v['over2']<5 for v in summary),'referenceOrdinary':{k:r.get('ordinary',{}).get(k) for k in ['seconds','movement','frames']},'testOrdinary':{k:t.get('ordinary',{}).get(k) for k in ['seconds','movement','frames']},'views':summary}
print(json.dumps(result,indent=1))
