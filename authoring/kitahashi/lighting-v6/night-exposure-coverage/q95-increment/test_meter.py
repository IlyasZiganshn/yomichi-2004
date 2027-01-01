#!/usr/bin/env python3
"""Numerical camera-policy sanity, not visual acceptance. Synthetic compositions use
exact measured sky background and actual declared lamp radiance, approximate road E/pi
from source audit. No new source lights or sky geometry."""
import gzip,json,math
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent.parent;R=D/'v6-r7-night-pages';p=json.load(open(R/'lighting-profile.json'));base=p['camera']['baseEV'];lo,hi=p['camera']['histMin'],p['camera']['histMax'];N=128;evmin,evmax=p['camera']['minEV'],p['camera']['maxEV'];j=json.load(open(R/'sky-display.json'));S=np.frombuffer(gzip.decompress((R/'sky-display.bin.gz').read_bytes()),'<f2').reshape(-1,4);Y=S[:,:3].astype(float)@np.array([.2126,.7152,.0722]);sky=float(np.median(Y));lamp=next(x for x in p['emissiveOverrides']if x['modelId']=='suzuran-light');lampY=float(np.array(lamp['emissionRGB'])@np.array([.2126,.7152,.0722])*p['radianceScale']);
def hist(a,w,loQ,hiQ,q1,q2):
 b=np.clip(np.floor((a-lo)*N/(hi-lo)),0,N-1).astype(int);h=np.bincount(b,weights=w,minlength=N);m=np.bincount(b,weights=w*a,minlength=N);total=h.sum();cum=0.;means=[];ws=[];ret=[hi,hi];found=[False,False];
 for i in range(N):
  a0=cum;cum+=h[i];v=m[i]/h[i]if h[i]>1e-8 else lo+(i+.5)*(hi-lo)/N;weight=max(0,min(cum,total*hiQ)-max(a0,total*loQ));means.append(v);ws.append(weight)
  for j,k in enumerate([q1,q2]):
   if not found[j] and cum>=total*k:ret[j]=v;found[j]=True
 return float(np.average(means,weights=ws))if sum(ws)>1e-6 else -base,*ret

def old(y,a):
 l=np.log2(np.clip(y,2**lo,2**hi));m,q92,q99=hist(l,np.ones_like(l),.15,.82,.92,.99);ideal=math.log2(.18)-m;return max(evmin,min(base+4.5,base+.82*(ideal-base),math.log2(2.45)-q92,math.log2(9)-q99))
def new(y,a):
 l=np.log2(np.clip(y,2**lo,2**hi));g=a.astype(float);s=1-g;skylog=float(np.average(np.minimum(l,-base+1.5),weights=s))if s.sum() else -base;skyEV=max(evmin,min(evmax,base+math.log2(.018)+.5,math.log2(.018)-skylog));m,q90,q95=hist(l,g,.15,.85,.90,.95);geomEV=min(math.log2(.18)-m,math.log2(.80)-q90,math.log2(4.)-q95,skyEV)if g.sum()else skyEV;t=np.clip((s.mean()-.55)/(.90-.55),0,1);t=t*t*(3-2*t);return float(np.clip(geomEV*(1-t)+skyEV*t,evmin,evmax))
def yOld(x):k=.48;s=max(x-k,0);return x if x<=k else k+s/(1+s/(1-k))
def disp(y,e):v=yOld(y*2**e);return round(255*(12.92*v if v<=.0031308 else 1.055*v**(1/2.4)-.055))
r=[]
for name,a,y in [('entire-sky',np.zeros(165),np.full(165,sky)),('sky-with-two-peripheral-fixtures',np.r_[np.zeros(163),[1,1]],np.r_[np.full(163,sky),[lampY,lampY]]),('lit-street-with-sky',np.r_[np.zeros(35),np.ones(130)],np.r_[np.full(35,sky),np.geomspace(.005,.4,127),np.full(3,lampY)]),('lamp-gaze',np.r_[np.zeros(70),np.ones(95)],np.r_[np.full(70,sky),np.geomspace(.001,.2,82),np.full(13,lampY)])]:
 e0,e1=old(y,a),new(y,a);r.append({'case':name,'skyFraction':float((1-a).mean()),'oldTargetEV':e0,'newTargetEV':e1,'oldSky8':disp(sky,e0),'newSky8':disp(sky,e1),'oldRoadY0038':disp(.038,e0),'newRoadY0038':disp(.038,e1),'oldLamp8':disp(lampY,e0),'newLamp8':disp(lampY,e1)})
 out={'status':'SYNTHETIC_POLICY_CHECK_ONLY','sourceMeasuredMedianSkySceneY':sky,'sourceActualSuzuranLampSceneY':lampY,'scenarios':r,'note':'Compositions are synthetic numerical stress tests, not inferred actual screenshots. Geometry luminances exemplify a physically plausible actual scene range; disclosed. No browser/walking claim.'};
print(json.dumps(out,indent=2));(D/'night-exposure-v6'/'meter-numeric-proof-v2.json').write_text(json.dumps(out,indent=2)+'\n')
