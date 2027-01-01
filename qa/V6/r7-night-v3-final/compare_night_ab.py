#!/usr/bin/env python3
"""Compare isolated real ordinary A/B evidence; descriptive only, no image edits."""
from compare_night_photos import *
from scipy.ndimage import gaussian_filter,label as cc_label
def edge(a,kind):
 box=[.06,.13,.94,.54]if kind=='gate'else[.06,.02,.94,.43]if kind=='alley-reverse'else[.10,.20,.9,.6]
 L=lum(crop(a,box));H=L-gaussian_filter(L,.85);delta=np.abs(H)
 m=(H>15)&(L>160);ids,n=cc_label(m);size=np.bincount(ids.ravel())[1:]
 return {'ROI':box,'lumaHighpassAbsMean':float(delta.mean()),'lumaHighpassP95':float(np.percentile(delta,95)),'highpassAbove12Fraction':float((delta>12).mean()),'tinyBrightComponents1to5px':int(((size>=1)&(size<=5)).sum()),'allBrightComponents':int(n)}
def pure(a):
 L=lum(a);h,w=L.shape;roi=[.035,.035,.565,.84];v=crop(a,roi);L=lum(v);hp=L-gaussian_filter(L,2.0);m=(hp>2.5);_,n=cc_label(m)
 return v,{'ROI':roi,'meanLuma':float(L.mean()),'p99Luma':float(np.percentile(L,99)),'compactHighpassComponents':n,'highpassP99':float(np.percentile(hp,99))}
def sheet(rows,fn):
 tw=235;maxh=275;prepared=[]
 for title,paths in rows:
  ims=[Image.open(p).convert('RGB')for p in paths]
  for i in ims:i.thumbnail((tw,maxh))
  prepared.append((title,ims))
 w=len(prepared[0][1])*(tw+8)+10;h=25+sum(30+max(i.height for i in ims)for _,ims in prepared);canvas=Image.new('RGB',(w,h),(22,24,25));d=ImageDraw.Draw(canvas);d.text((8,5),'V2 / shoulder / shoulder + AA'if len(prepared[0][1])==3 else'Shoulder / shoulder + AA live viewport',fill='white');y=25
 for title,ims in prepared:
  d.text((8,y+3),title,fill='white')
  for j,i in enumerate(ims):canvas.paste(i,(8+j*(tw+8),y+22))
  y+=30+max(i.height for i in ims)
 canvas.save(fn)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('out',type=Path);a=p.parse_args();S=a.run/'shoulder';A=a.run/'aa';s=load(S/'report.json');u=load(A/'report.json');assert s['passed']and u['passed'];a.out.mkdir(exist_ok=False,parents=True);rows=[];live=[];screens=[]
 for x,y in zip(s['photos'],u['photos']):
  assert x['label']==y['label'] and x['target']==y['target'];label=x['label'];base=Path(x['target']['oldFile']);sp=S/x['file'];ap=A/y['file'];assert sha(base)==x['target']['oldSha256']and sha(sp)==x['sha256']and sha(ap)==y['sha256']
  b,c,d=rgb(base),rgb(sp),rgb(ap);assert b.shape==c.shape==d.shape
  X=x['actualBeforeP'];Y=y['actualBeforeP'];same_uv=X['viewUV']==Y['viewUV'];pos=math.hypot(X['p']['x']-Y['p']['x'],X['p']['z']-Y['p']['z']);angles=[abs((X['p']['yaw']-Y['p']['yaw']+math.pi)%(2*math.pi)-math.pi),abs(X['pitch']-Y['pitch'])]
  r={'label':label,'sourceV2':str(base),'sameActiveViewUV':same_uv,'activeViewUV':[X['viewUV'],Y['viewUV']],'actualPoseABDelta':{'m':pos,'yawRad':angles[0],'pitchRad':angles[1]},'actualSubmittedMeterSeconds':[x['actualSubmittedMeterSeconds'],y['actualSubmittedMeterSeconds']],
     'ordinaryScreenAA':[X['screenAA'],Y['screenAA']],'ordinaryExposureOverride':[X['exposure'],Y['exposure']],'wholeFrame':{'v2':stats(b),'shoulder':stats(c),'aa':stats(d)}}
  if 'open-sky'in label:
   B,q=pure(b);C,v=pure(c);D,w=pure(d);delta=np.abs(C-D);r['pureSky']={'v2':q,'shoulder':v,'aa':w,'shoulderVsAADifference':{'meanAbsRGB':float(delta.mean()),'maxRGB':float(delta.max()),'fractionPixelsDifferent':float(np.any(delta>0,axis=-1).mean()),'fractionPixelsGt3':float(np.any(delta>3,axis=-1).mean())},'interpretation':'Only pixel identity when actual pose+active render UV match; otherwise this is a naturally sampled visual comparison.'}
  else:
   k=label[3:];r['geometryEdgeROI']={'v2':edge(b,k),'shoulder':edge(c,k),'aa':edge(d,k)}
   if 'alley'in label:r['pavementROI']={'v2':road(b),'shoulder':road(c),'aa':road(d)}
  rows.append(r);screens.append((label,[base,sp,ap]));live.append((label,[S/x['liveFile'],A/y['liveFile']]))
 report={'visualReviewRequired':True,'method':'Actual normal UI screenshots and native P; no query/forced state. No claim a high-pass metric alone proves alias-correction.','shoulderReportSHA256':sha(S/'report.json'),'aaReportSHA256':sha(A/'report.json'),'rows':rows}
 (a.out/'comparison.json').write_text(json.dumps(report,indent=2)+'\n');sheet(screens,a.out/'native-P-threeway.jpg');sheet(live,a.out/'actual-live-two-way.jpg');print(json.dumps(report,indent=2))
