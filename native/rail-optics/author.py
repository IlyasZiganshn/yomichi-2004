"""Rail-only directional irradiance / GGX prefilter + per-side / roof solar visibility. Does not allocate any slots or replace a probe in the main street."""
from pathlib import Path
import argparse,subprocess,os,json,hashlib,math,gzip,struct
import numpy as np
A=argparse.ArgumentParser();A.add_argument('build',type=Path);A.add_argument('bake',type=Path);A.add_argument('dest',type=Path);a=A.parse_args();B=a.build.resolve();Q=a.bake.resolve();O=a.dest.resolve();O.mkdir(exist_ok=True,parents=True);P=Path(__file__).resolve().parent;T=P.parent;soup=B/'bake-input.f32'
srcSha=hashlib.sha256(soup.read_bytes()).hexdigest();assert srcSha==json.loads((B/'world.json').read_text())['sourceSha'];R=150
def pose(s):
 u=max(0,abs(s)-34);ang=min(u/R,math.radians(55));b=max(0,u-R*math.radians(55));sg=1 if s>=0 else -1
 return ((s if not u else sg*(34+R*math.sin(ang)+b*math.cos(ang))),2.52,-29.95+sg*(R*(1-math.cos(ang))+b*math.sin(ang)))
# Tighter spacing precisely across canopy transitions and both portal mouths; sight clipping occurs much further along the continuous track.
knots=[-175,-138,-100,-80,-68,-62,-59,-57,-55,-54,-53,-52,-50,-47,-42,-34,-24,-14,-6,0,6,14,24,34,40,44,47,49,50,51,53,55,58,62,69,80,100,122,146,175]
np.savetxt(O/'rail-knots.txt',np.array([pose(s) for s in knots]),fmt='%.8f')
def run(args,env=None):subprocess.run(list(map(str,args)),env=env,check=True)
run(['g++','-std=c++17','-O3','-pthread',P/'sun.cpp','-o',O/'sun']);run([O/'sun',soup,B/'optics.bin',T/'day-sky.bin',O/'rail-sun-volume.raw'])
def gz(p,buf):
 with p.open('wb') as f:
  with gzip.GzipFile(fileobj=f,filename='',mode='wb',mtime=0,compresslevel=6)as g:g.write(buf)
gz(O/'rail-sun-volume.bin.gz',(O/'rail-sun-volume.raw').read_bytes())
field=Q/'light.f32'
import time
for _ in range(720):
 if field.exists() and field.stat().st_size==soup.stat().st_size//2 and (Q/'bake.json').exists():break
 time.sleep(1)
assert field.exists() and field.stat().st_size==soup.stat().st_size//2 and (Q/'bake.json').exists()
run([T/'transport','probes',soup,B/'optics.bin',T/'day-sky.bin',O/'rail-captures.f32',field,O/'rail-knots.txt',128,64,8,5],env=dict(os.environ,YOMI_REFERENCE_MAPS=str(Q/'materials')))
E=np.fromfile(O/'rail-captures.f32','<f4').reshape(len(knots),64,128,4)[...,:3];W,H,K=64,32,96;lev=[.08,.30,.53,.76,.99]
def seq(n):
 i=np.arange(n,dtype='u4');rev=np.zeros(n,dtype='u4')
 for _ in range(32):rev=rev*2+(i&1);i>>=1
 return (np.arange(n)+.5)/n,rev.astype('f8')/2**32
x,y=np.meshgrid((np.arange(W)+.5)/W,(np.arange(H)+.5)/H);l=(x.ravel()-.5)*2*np.pi;b=(y.ravel()-.5)*np.pi;N=np.stack([np.cos(l)*np.cos(b),np.sin(b),np.sin(l)*np.cos(b)],axis=-1);T1=np.stack([-np.sin(l),l*0,np.cos(l)],axis=-1);T2=np.cross(N,T1);V=np.ones((len(E),6,H,W,4),'<f2')
for j,rough in enumerate(lev+[None]):
 u,v=seq(K if rough!=None else 256);phi=v*2*np.pi;X=T1[:,None]*np.cos(phi)[None,:,None]+T2[:,None]*np.sin(phi)[None,:,None]
 if rough!=None:
  co=np.sqrt((1-u)/(1+(rough**4-1)*u));h=N[:,None]*co[None,:,None]+X*np.sqrt(1-co**2)[None,:,None];L=2*h*co[None,:,None]-N[:,None];wt=np.maximum(2*co**2-1,0);wt/=wt.sum()
 else:co=np.sqrt(1-u);L=N[:,None]*co[None,:,None]+X*np.sqrt(u)[None,:,None];wt=np.ones_like(u)/len(u)
 fx=(np.arctan2(L[...,2],L[...,0])/(2*np.pi)+.5)*128-.5;fy=(np.arcsin(np.clip(L[...,1],-1,1))/np.pi+.5)*64-.5;i=np.floor(fx).astype(int);h=np.floor(fy).astype(int);f=(fx-i).astype('f4')[...,None];g=(fy-h).astype('f4')[...,None];lo=h.clip(0,63);hi=(h+1).clip(0,63);left=i%128;right=(i+1)%128
 for k,im in enumerate(E):
  top=im[lo,left]*(1-f)+im[lo,right]*f;bot=im[hi,left]*(1-f)+im[hi,right]*f;V[k,j,...,:3]=((top*(1-g)+bot*g)*wt.astype('f4')[None,:,None]).sum(axis=1).reshape(H,W,3)
assert np.isfinite(V).all() and V.shape[0]*V.shape[1]<256;gz(O/'rail-field.bin.gz',struct.pack('<4I',0x314c5259,W,H,len(knots))+np.asarray(knots,'<f4').tobytes()+V.tobytes())
Y=V[:,5,:,:,:3].astype('f4')@np.array([.2126,.7152,.0722]);sun=np.frombuffer((O/'rail-sun-volume.raw').read_bytes()[16:],'u1').reshape(13,11,701)/255
m={'geometry':srcSha,'hfovSkySource':'96×48 physically normalized angular daylight; no copied image','knots':knots,'samplesPerProbeTexel':8,'sourceProbeResolution':[128,64],'ggxSamples':96,'diffuseSamples':256,'width':W,'height':H,'layers':V.shape[0]*6,'sUnlit':{str(s):float(sun[:,:,int((s+175)*2)].mean()) for s in [-170,-100,-79,-71,-63,-50,-36,0,36,48,58,64,70,79,100,170]},'meanHemiWithoutSun':dict(zip(knots,(float(v.mean()) for v in Y))),'hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in O.glob('*.bin.gz')}}
(O/'rail-light-report.json').write_text(json.dumps(m,indent=2));print(json.dumps(m['sUnlit']),[p.stat().st_size for p in O.glob('*.bin.gz')],flush=True)
