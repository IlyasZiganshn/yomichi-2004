"""Renew all retained native/rail optical captures without changing a runtime ABI.
The original light-array indices have meaning in the legacy shaders. This adapter
traces the new mixed geometry and measured sky at those exact spatial sites, then
rebuilds the old sharp/rough and rail reflection assets in their original order.
No geometry change, variable-tint trick, or substitute screenshot.
"""
from pathlib import Path
import argparse,json,gzip,struct,hashlib,math,time,subprocess,os
import numpy as np
from geometry_lock import optical_lock
NATIVE=Path(__file__).resolve().parent;ROOT=NATIVE.parents[2]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def gz(p,b):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(b,compresslevel=6,mtime=0))
def select(dist):
 j=json.loads((dist/'probe.json').read_text());assert j['width']==128 and j['height']==64 and len(j['positions'])==32
 points=np.loadtxt(ROOT/'native/glossy-points-district.txt',dtype='f8').reshape(-1,3);assert points.shape==(51,3)
 q=np.asarray(j['positions']);sharp=[int(np.argmin(np.linalg.norm(points-x,axis=1))) for x in q];assert np.max(np.linalg.norm(points[sharp]-q,axis=1))<.000001 and len(set(sharp))==32
 # The train's own ABI already stores its exact physical sequence of knots.
 r=gzip.decompress((dist/'rolling/rail-field.bin.gz').read_bytes());m,w,h,k=struct.unpack_from('<4I',r);assert (m,w,h,k)==(0x314c5259,64,32,40) and len(r)==16+4*k+w*h*k*6*8
 knots=np.frombuffer(r,dtype='<f4',count=k,offset=16).astype(float);assert np.all(np.diff(knots)>0) and knots[0]==-175 and knots[-1]==175
 def rail(s):
  q=max(0,abs(s)-34);a=min(q/150,math.radians(55));b=max(0,q-150*math.radians(55));sign=1 if s>=0 else -1;return (s if not q else sign*(34+150*math.sin(a)+b*math.cos(a)),2.52,-29.95+sign*(150*(1-math.cos(a))+b*math.sin(a)))
 railpts=np.array([rail(s)for s in knots]);return np.vstack([points,railpts]),sharp,knots,j

def lowdiscs(n):
 k=np.arange(n,dtype='u4');rev=np.zeros(n,dtype='u4');a=k.copy()
 for _ in range(32):rev=(rev<<1)|(a&1);a>>=1
 return (k+.5)/n,rev.astype(float)/2**32

def convolution(A,rough,W,H,samples):
 # Input 128x64 raw lat-long and exact previously generated directions. Return
 # the original rough-ibl convention, preserving the order .32,.485,...,.98
 # and rail .08,.30,.53,.76,.99 then diffuse at layer 5. GGX weights are split
 # sum (view along dominant reflection), diffuse is a true cosine hemisphere.
 srcH,srcW=A.shape[1:3];X,Y=np.meshgrid((np.arange(W)+.5)/W,(np.arange(H)+.5)/H);lon=(X.ravel()-.5)*2*np.pi;lat=(Y.ravel()-.5)*np.pi
 N=np.stack([np.cos(lat)*np.cos(lon),np.sin(lat),np.cos(lat)*np.sin(lon)],axis=-1);T=np.stack([-np.sin(lon),np.zeros(len(lon)),np.cos(lon)],axis=-1);B=np.cross(N,T);u,v=lowdiscs(samples);phi=v*2*np.pi;c=np.cos(phi);s=np.sin(phi);X=T[:,None]*c[None,:,None]+B[:,None]*s[None,:,None]
 if rough is not None:
  ct=np.sqrt((1-u)/(1+(rough**4-1)*u));st=np.sqrt(1-ct**2);h=N[:,None]*ct[None,:,None]+X*st[None,:,None];directions=2*h*ct[None,:,None]-N[:,None];weights=np.maximum(2*ct*ct-1,0);weights/=weights.sum()
 else:directions=N[:,None]*np.sqrt(1-u)[None,:,None]+X*np.sqrt(u)[None,:,None];weights=np.full(len(u),1/len(u))
 fx=((np.arctan2(directions[:,:,2],directions[:,:,0])/(2*np.pi)+.5)%1)*srcW-.5;fy=np.clip((np.arcsin(np.clip(directions[:,:,1],-1,1))/np.pi+.5)*srcH-.5,0,srcH-1);xx=np.floor(fx).astype('i4');yy=np.floor(fy).astype('i4');wx=(fx-xx).astype('f4');wy=(fy-yy).astype('f4');weight=weights.astype('f4')[None,:,None];result=np.ones((len(A),H,W,4),dtype='<f2')
 hi=np.minimum(srcH-1,yy+1);ix=xx%srcW;jx=(xx+1)%srcW
 for i,a in enumerate(A):
  v=a[yy,ix,:3]*(1-wx[:,:,None])+a[yy,jx,:3]*wx[:,:,None];p=a[hi,ix,:3]*(1-wx[:,:,None])+a[hi,jx,:3]*wx[:,:,None];c=v*(1-wy[:,:,None])+p*wy[:,:,None];result[i,:,:,:3]=(c*weight).sum(axis=1).reshape(H,W,3)
 return result

def pack(dist,cap,out,A,pts,ids,knots,j,spp,ggx,cos,timeInfo):
 A=np.asarray(A);assert A.shape==(91,64,128,4) and np.isfinite(A).all() and A.min()>=0 and A[...,:3].max()<65504
 sharp=A[ids].copy();sharp[:,:,:,3]=np.clip(sharp[:,:,:,3],.018,128);gz(out/'probe.bin.gz',sharp.astype('<f2').tobytes());j=dict(j);j['format']='linear RGBA16F; alpha = first opaque range in metres, 128=far/unhit in this legacy ABI';(out/'probe.json').write_text(json.dumps(j,separators=(',',':')))
 roughs=np.linspace(.32,.98,5);R=np.stack([convolution(A[:51],r,32,16,ggx) for r in roughs],axis=1);assert R.shape==(51,5,16,32,4);gz(out/'rough-ibl.bin.gz',struct.pack('<4I',0x31474959,32,16,51*5)+R.astype('<f2').tobytes())
 rs=[.08,.30,.53,.76,.99,None];Q=np.stack([convolution(A[51:],r,64,32,ggx if r is not None else cos)for r in rs],axis=1);assert Q.shape==(40,6,32,64,4);gz(out/'rolling/rail-field.bin.gz',struct.pack('<4I',0x314c5259,64,32,len(knots))+knots.astype('<f4').tobytes()+Q.astype('<f2').tobytes());v=(out/'rail-sun.raw').read_bytes();assert struct.unpack_from('<4I',v)==(0x31565259,701,11,13) and len(v)==16+701*11*13;gz(out/'rolling/rail-sun-volume.bin.gz',v)
 old7=np.frombuffer(gzip.decompress((dist/'probe.bin.gz').read_bytes()),'<f2').reshape(32,64,128,4);changed=float(np.mean(np.abs(old7[:,:,:,:3].astype('f4')-sharp[:,:,:,:3])))
 opt=json.loads((cap/'optical-lock.json').read_text());q=json.loads((cap/'capture-report.json').read_text());sun=np.frombuffer(v,'u1',offset=16).reshape(13,11,701);light=Q[:,5,:,:,:3].astype('f4')@np.array([.2126,.7152,.0722]);files=['probe.json','probe.bin.gz','rough-ibl.bin.gz','rolling/rail-field.bin.gz','rolling/rail-sun-volume.bin.gz'];scout=np.loadtxt(out/'site-scout.txt').reshape(-1,3);risk=[{'legacySiteId':i,'pos':pts[i].tolist(),'medianRange':float(scout[i,0]),'fractionNear17cm':float(scout[i,1])}for i in range(51)if scout[i,0]<.25 or scout[i,1]>.5]
 data={'nativeCaptureDigest':q['geometryDigest'],'canonicalGeometry':opt['canonicalGeometry'],'captureSkyHash':q['skyHash'],'lightingProfile':q.get('lightingProfile'),'technique':'four-bounce mixed scene with imported materials and actual opacity; same source optical field as district bake; preserve prior shader layer mapping and array dimensions','legacySharpLayerIds':ids,'legacyRoughSites':pts[:51].tolist(),'legacySharpSites':np.asarray(j['positions']).tolist(),'railKnots':knots.tolist(),'railSites':pts[51:].tolist(),'legacyProbePositionsNeedingVisualReview':risk,'probeTexelShape':[128,64],'legacyRoughShape':[32,16,255],'railEnvShape':[64,32,240],'railSunShape':[701,11,13],'samplesPerCaptureTexel':spp,'primaryPaths':int(len(A)*64*128*spp),'roughnessSamples':ggx,'cosineSamples':cos,'shadowSamplesPerPosition':timeInfo['sunSpp'],'skyAndRoomCaptureLinearAbsChange_Mean':changed,'DFG_Unchanged_GeometryIndependent':sha(dist/'dc-ggx.bin.gz'),'railDirectMeanAtChainage':{str(s):float(sun[:,:,int((s+175)*2)].mean()/255)for s in [-175,-100,-70,-50,0,50,70,100,175]},'railDiffuseMeanAtKnots':dict(zip(map(str,knots),map(float,light.mean((1,2))))),'seconds':timeInfo,'sha256':{f:sha(out/f)for f in files}}
 (out/'compat-report.json').write_text(json.dumps(data,indent=1));return data

def main():
 p=argparse.ArgumentParser();p.add_argument('dist',type=Path);p.add_argument('capture',type=Path);p.add_argument('out',type=Path);p.add_argument('--spp',type=int,default=24);p.add_argument('--ggx',type=int,default=128);p.add_argument('--cosine',type=int,default=256);p.add_argument('--solar',type=int,default=16);p.add_argument('--threads',type=int,default=3);a=p.parse_args();dist,cap,out=[x.resolve()for x in (a.dist,a.capture,a.out)];out.mkdir(exist_ok=True,parents=True);assert optical_lock(dist)['canonicalGeometry']==json.loads((cap/'optical-lock.json').read_text())['canonicalGeometry'],'Geometry/sky changed since the authoritative mixed-scene bake';pts,ids,knots,j=select(dist);assert len(pts)==91;np.savetxt(out/'compat-points.txt',pts,fmt='%.8f');exe=cap/'district-probes';assert exe.is_file();t=time.monotonic();subprocess.run(list(map(str,[exe,'--scout',cap/'mixed.f32',cap,cap/'capture-sky.bin',out/'compat-points.txt',out/'site-scout.txt'])),check=True);scoutSec=time.monotonic()-t;t=time.monotonic();subprocess.run(list(map(str,[exe,cap/'mixed.f32',cap,cap/'capture-sky.bin',out/'compat-points.txt',out/'compat.raw',128,64,a.spp,a.threads])),check=True);traceSec=time.monotonic()-t;t=time.monotonic();subprocess.run(['c++','-O3','-std=c++17','-pthread',NATIVE/'compat_sun.cpp','-o',out/'compat-sun'],check=True);subprocess.run(list(map(str,[out/'compat-sun',cap,out/'rail-sun.raw',a.solar,a.threads])),check=True);sunTime=time.monotonic()-t;t=time.monotonic();A=np.fromfile(out/'compat.raw','<f4').reshape(91,64,128,4);m=pack(dist,cap,out,A,pts,ids,knots,j,a.spp,a.ggx,a.cosine,{'siteScout':round(scoutSec,2),'trace':round(traceSec,2),'railSolar':round(sunTime,2),'sunSpp':a.solar});m['seconds']['convolveAndPack']=round(time.monotonic()-t,2);(out/'compat-report.json').write_text(json.dumps(m,indent=1));print('Renewed all 32 sharp, 255 rough, 240 train optical layers',m['primaryPaths'],'paths; durations',m['seconds'],'possible enclosed old sites',len(m['legacyProbePositionsNeedingVisualReview']))
if __name__=='__main__':main()
