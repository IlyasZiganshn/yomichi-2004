#!/usr/bin/env python3
"""Descriptive paired real ordinary screenshot metrics, not an image correction.
Camera samples must already be from the actual trusted browser reports. No
claim of universal visual acceptance; manual review of each pair is required.
"""
import argparse,json,math,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter,label
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
def rgb(p):return np.asarray(Image.open(p).convert('RGB'),dtype=np.float32)
def lum(a):return a@np.array([.2126,.7152,.0722],dtype=np.float32)
def stats(a):
 L=lum(a);return {'meanLuma':float(L.mean()),'medianLuma':float(np.median(L)),'p90Luma':float(np.percentile(L,90)),'p95Luma':float(np.percentile(L,95)),'p99Luma':float(np.percentile(L,99)),
 'anyChannel254Fraction':float(np.mean(np.max(a,axis=2)>=254)),'allChannels245Fraction':float(np.mean(np.min(a,axis=2)>=245)),'luma245Fraction':float(np.mean(L>=245)),'blackBelow4Fraction':float(np.mean(L<4))}
def crop(a,box):
 h,w=a.shape[:2];x0,y0,x1,y1=box;return a[round(y0*h):round(y1*h),round(x0*w):round(x1*w)]
def road(a):
 box=[.18,.56,.82,.94];a=crop(a,box);L=lum(a);ans={'roiXYXYFraction':box,**stats(a)}
 for axis,name in [(0,'verticalChange'),(1,'horizontalChange')]:
  d=np.abs(np.diff(L,axis=axis));m=(L[:-1,:]+L[1:,:])*.5 if axis==0 else (L[:,:-1]+L[:,1:])*.5
  r=d/np.maximum(m,16);ans[name]={'absoluteP95':float(np.percentile(d,95)),'absoluteP99':float(np.percentile(d,99)),'relativeP95':float(np.percentile(r,95)),'relativeP99':float(np.percentile(r,99)),'edgeFractionRelativeGT15Percent':float(np.mean(r>.15)),'longBandMeanMaxAbs':float(np.max(d.mean(axis=1 if axis==0 else 0)))}
 return ans
def pole(a,pitch,east):
 L=lum(a);h,w=L.shape;cx=w/2;cy=h/2-math.tan(math.pi/2-pitch)/math.tan(math.radians(66/2))*h/2;Y,X=np.mgrid[:h,:w];dx=X-cx;dy=Y-cy;r=np.hypot(dx,dy)
 mask=(r>14)&(r<110)&(Y>4)&(Y<h-4)&(X>4)&(X<w-4)
 if east:mask&=(X<cx+55) # keep overhead utility wires out of this statistic
 # Streaks aligned radially produce stronger tangential image gradients. Compact
 # spherical point sources should not produce a consistent polar anisotropy.
 gy,gx=np.gradient(gaussian_filter(L,.8));ux=dx/np.maximum(r,1);uy=dy/np.maximum(r,1);rg=(gx*ux+gy*uy)[mask];tg=(-gx*uy+gy*ux)[mask];anis=float(np.sum(tg*tg)/max(1e-8,np.sum(rg*rg)))
 hp=L-gaussian_filter(L,2.5);sel=(hp>max(.8,float(np.percentile(hp[mask],93))))&mask;labels,n=label(sel)
 elongated=[];compact=0
 for u in range(1,n+1):
  ys,xs=np.where(labels==u)
  if len(xs)<3:continue
  pts=np.c_[xs,ys];cov=np.cov(pts.T);vals=np.linalg.eigvalsh(cov)
  major=math.sqrt(max(0,float(vals[1])));minor=math.sqrt(max(0,float(vals[0])))
  if major>3 and major/max(.25,minor)>3:elongated.append({'pixels':len(xs),'majorRmsPx':major,'aspectRms':major/max(.25,minor)})
  elif major<3:compact+=1
 return {'zenithPixel':[cx,cy],'roiAnnulusPx':[14,110],'samplePixels':int(mask.sum()),'meanLuma':float(L[mask].mean()),'p99Luma':float(np.percentile(L[mask],99)),'tangentialToRadialGradientEnergy':anis,'thresholdedElongatedComponents':len(elongated),'longestRmsPx':max([x['majorRmsPx']for x in elongated],default=0.),'thresholdedCompactComponents':compact,
 'caution':'Descriptive proxy only, not an astronomical source-count or proof of star PSF. Excludes bright wires on east view.'}
def pairs(old,new,sky):
 o=load(old/'report.json');n=load(new/'report.json')
 assert o['passed'] and n['passed'];assert n['previousBrowserReportSHA256']==sha(old/'report.json')
 prev={s['file']:s for s in o['photos']};ans=[];images=[]
 for b in n['photos']:
  a=prev[b['file']];assert b['originalSHA256']==a['sha256']==sha(old/a['file']) and b['sha256']==sha(new/b['file'])
  x,y=rgb(old/a['file']),rgb(new/b['file']);assert x.shape==y.shape
  row={'file':b['file'],'oldSHA256':a['sha256'],'newSHA256':b['sha256'],'deltaVsOriginal':b['deltaVsOriginal'],'actualMeterSettling':b['meterSettling'],'old':stats(x),'new':stats(y)}
  if not sky and ('alley' in b['label'] or 'gate' in b['label']):row['pavementROI']={'old':road(x),'new':road(y)}
  if sky and 'open-sky' in b['file']:row['polarROI']={'old':pole(x,a['actual']['pitch'],'east' in b['file']),'new':pole(y,b['actual']['pitch'],'east' in b['file'])}
  ans.append(row);images.append((b['file'],old/a['file'],new/b['file']))
 return ans,images
def sheet(images,p):
 thumbW=300;rows=[];maxh=350
 for name,a,b in images:
  ia,ib=Image.open(a).convert('RGB'),Image.open(b).convert('RGB');ia.thumbnail((thumbW,maxh));ib.thumbnail((thumbW,maxh));rows.append((name,ia,ib))
 h=sum(max(a.height,b.height)+30 for _,a,b in rows)+26;can=Image.new('RGB',(thumbW*2+30,h),(23,26,27));d=ImageDraw.Draw(can);d.text((10,5),'OLD (left)       V2 actual (right)',fill='white');offset=26
 for name,a,b in rows:
  d.text((10,offset+3),name,fill='white');can.paste(a,(10,offset+23));can.paste(b,(thumbW+20,offset+23));offset+=max(a.height,b.height)+30
 can.save(p)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for k in ['old_main','new_main','old_sky','new_sky','out']:p.add_argument(k,type=Path)
 a=p.parse_args();a.out.mkdir(exist_ok=False,parents=True);main,mi=pairs(a.old_main,a.new_main,False);sky,si=pairs(a.old_sky,a.new_sky,True)
 r={'visualReviewRequired':True,'method':'Actual trusted ordinary same-target views, old settling shorter than new; no forced camera, clock, exposure or image adjustment. Metrics are not a universal defect detector.','ordinaryViews':main,'openSkyViews':sky}
 (a.out/'comparison.json').write_text(json.dumps(r,indent=2)+'\n');sheet(mi,a.out/'street-pairs.jpg');sheet(si,a.out/'sky-pairs.jpg');print(json.dumps(r,indent=2))
