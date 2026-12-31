"""Source-plane diagonal exact screenshot rays, no mutation. Candidate rays
are then verified for real visibility against native BVH and independently traced."""
from pathlib import Path
import argparse,gzip,json,sys,math,hashlib
import numpy as np
from PIL import Image
p=argparse.ArgumentParser()
for k in ['source','charts','runtime','qa','out']:p.add_argument(k,type=Path)
a=p.parse_args();sys.path[:0]=[str(a.source.resolve()/'authoring/kitahashi/contact-atlas'),str(a.source.resolve()/'authoring/kitahashi/native')]
import chart_common as C
from chart_bake import footprint,L
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
O=a.out;assert not O.exists();O.mkdir()
layout=json.loads((a.charts/'chart-layout.json').read_text());tex=np.fromfile(a.charts/'texel-map.bin','<i4').reshape(2,layout['height'],layout['width']);m=json.loads((a.runtime/'imports/contact-atlas.json').read_text());A=np.frombuffer(gzip.decompress((a.runtime/'imports/contact-atlas.bin.gz').read_bytes()),'<f2').reshape(*tex.shape,4)
assert sha(a.runtime/'imports/contact-atlas.json')=='4872e713ab20072662261a345d89de6a0a54b29f548ee483827b1ec0b76908df'
report=json.loads((a.qa/'report.json').read_text());q=next(q for q in report['photos'] if q['file']=='desktop-match-Komatsu-open-shop-P-720.png');assert q['trustedNativeP'] and sha(a.qa/q['file'])==q['sha256']
im=np.asarray(Image.open(a.qa/q['file']).convert('RGB'));H,W=im.shape[:2];eye=np.array(q['actualBefore']['eye']);fw=np.array(q['actualBefore']['fw']);fw/=np.linalg.norm(fw);right=np.cross(fw,[0,1,0]);right/=np.linalg.norm(right);up=np.cross(right,fw);tf=math.tan(math.radians(33))
charts=[layout['charts'][i]for i in range(42,46)]
def project(P):
 d=np.asarray(P)-eye;return [W*.5*(1+(d@right)/(d@fw)/(tf*W/H)),H*.5*(1-(d@up)/(d@fw)/tf)]
edge=charts[0]['triangles'][0]['P'];endpoints=[project(edge[0]),project(edge[2])]
# projected line between T-junction split triangles; use known visible frame
# y ranges, then exact plane intersection with triangle polygon inclusion.
print('Projected diagonal endpoints',endpoints,flush=True)
def ray(x,y):
 d=fw+right*((2*(x+.5)/W-1)*tf*W/H)+up*((1-2*(y+.5)/H)*tf);return d/np.linalg.norm(d)
def bary(P,T):
 e=T[1:]-T[0];uv=np.linalg.solve(e@e.T,e@(P-T[0]));return np.array([1-uv.sum(),*uv])
rows=[];pair=0
for y in range(8,95,6):
 aa,bb=endpoints;xc=aa[0]+(y-aa[1])*(bb[0]-aa[0])/(bb[1]-aa[1])
 for delta in [4,9,16]:
  pts=[]
  for x in [int(round(xc-delta)),int(round(xc+delta))]:
   if not 0<=x<W or not 0<=y<H:continue
   d=ray(x,y);dist=(2.9799997806549072-eye[1])/d[1];P=eye+d*dist
   if dist<0 or dist>12:continue
   hits=[]
   for c in charts:
    for t in c['triangles']:
     b=bary(P,np.asarray(t['P']))
     if b.min()>=-1e-6:hits.append((c,t,b))
   if len(hits)!=1:continue
   c,t,b=hits[0];f=footprint(c,0,P,tex);ids,w,loc=f;rgba=w@A[tuple(loc.T)].astype(float)
   pts.append({'pair':pair,'pixel':[x,y],'p':P.tolist(),'ng':t['G'],'ns':(b@np.array(t['N'])).tolist(),'face':t['face'],'chart':c['id'],'oldContactAlpha':float(rgba[3]),'oldPremultLuma':float(rgba[:3]@L),'photoRGB':im[y,x].tolist(),'photoLuma':float(im[y,x]@L),'material':t['material'],'geomNormal':t['G'],'actualDistance':float(dist)})
  if len(pts)==2 and pts[0]['chart']!=pts[1]['chart']:
   rows.extend(pts);pair+=1
assert len(rows)>=20
np.array([(eye,r['p'],r['face'])for r in rows],dtype=C.VIS).tofile(O/'visibility.jobs')
np.array([(r['p'],r['ng'],r['ns'],r['face'])for r in rows],dtype=C.JOB).tofile(O/'witness.jobs')
(O/'receiver-witness.json').write_bytes(C.enc({'photoSHA256':q['sha256'],'nativeInputDigest':m['inputDigest'],'chartReceiptSHA256':m['chartReceiptSHA256'],'exactSourceCeilingY':2.9799997806549072,'projectedDiagonal':endpoints,'rows':rows}))
for i in [42,43,44,45]:
 rr=[r for r in rows if r['chart']==i]
 if rr:print(i,len(rr),'alpha median',np.median([r['oldContactAlpha']for r in rr]),'photo luma median',np.median([r['photoLuma']for r in rr]))
