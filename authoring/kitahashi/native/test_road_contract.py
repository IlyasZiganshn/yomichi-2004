"""Non-rendered cross-language proof: actual source texels and metric positions.
Uses independent shader-equation implementation, not a copied native output.
GPU fwidth/mip AA is intentionally excluded; native uses .012m edge floor LOD0.
"""
from pathlib import Path
import argparse,hashlib,json,subprocess,time
import numpy as np
from PIL import Image
from road_optical import MAPS,stage,pack

def norm(x):return x/max(1e-30,np.linalg.norm(x))
def srgb(a):return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def step(lo,hi,x):t=np.clip((x-lo)/(hi-lo),0,1);return t*t*(3-2*t)
def lerp(a,b,t):return a*(1-t)+b*t

def sample(im,u,v,s):
 h,w=im.shape[:2];x=u*w-.5;y=v*h-.5;i=int(np.floor(x));j=int(np.floor(y));f=x-i;g=y-j;T=im[[j%h,j%h,(j+1)%h,(j+1)%h],[i%w,(i+1)%w,i%w,(i+1)%w]]
 if s:T=srgb(T)
 return np.array([(1-f)*(1-g),f*(1-g),(1-f)*g,f*g])@T

def oracle(P,N,maps):
 age=sample(maps[4],np.clip((P[0]+23)/46,.0005,.9995),np.clip((P[2]+76)/112,.0005,.9995),False);road=np.array([P[0],-P[2]]);u4=road*.25+[.17,.56];u3=np.array([[.986,-.167],[.167,.986]])@road/3+[.23,.33];edge=(age[0]-.5)*1.5;fx=.012;cut=1-step(-fx,fx,edge);seal=1-step(.008,.018+fx,abs(edge));N=norm(N);N=N if N[1]>=0 else -N;T=norm(np.array([1,0,0])-N*N[0]);B=norm(np.cross(N,T))
 def look(u,v):
  c4=sample(maps[0],*u,True);c3=sample(maps[1],*v,True);n4=sample(maps[2],*u,False);n3=sample(maps[3],*v,False);b=np.array([[.986,.167],[-.167,.986]])@(n3[:2]*2-1);micro=lerp(n4[:2]*2-1,b,age[1])*.88;dry=lerp(c4*.72,c3*.95,age[1])*lerp(.90,1.10,age[2]);no=norm(T*micro[0]+B*micro[1]+N*np.sqrt(max(.12,1-micro@micro)));return dry,no,lerp(n4[2],n3[2],age[1])
 dry,nA,rough=look(u4,u3);pat,nB,rb=look(u4+[.439,.237],u3+[.271,.613]);pat*=.88;D=lerp(dry,pat,cut);D=lerp(D,D*.72,seal*.60);return np.r_[D,norm(lerp(nA,nB,cut)),np.clip(lerp(lerp(rough,rb,cut),.53,seal),.32,.98)],cut

def main():
 p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args();O=a.out.resolve();O.mkdir(parents=True,exist_ok=True);D=Path(__file__).resolve().parent;temp=O/'source-fixture';temp.mkdir(exist_ok=True);receipt=stage(temp,D.parent/'engine'/'road');r=pack(temp,O,lambda p:p.read_bytes());maps=[np.array(Image.open(temp/'materials'/'road'/k).convert('RGB'),dtype='f8')/255 for k in MAPS];rng=np.random.default_rng(204);positions=[]
 # Dense metric road center plus random slopes, and direct points through real
 # civil-patch contours, selected from the measured distance field image.
 xy=rng.uniform([-4,-72],[4,18],size=(160,2));valid=np.argwhere(abs(maps[4][:,:,0]-.5)<.04);choice=valid[np.linspace(0,len(valid)-1,min(80,len(valid))).astype(int)];uv=choice[:,[1,0]]+.5;xy=np.concatenate([xy,uv/1024*[46,112]+[-23,-76]])
 for n,(x,z) in enumerate(xy):g=norm(np.array([rng.uniform(-.1,.1),1,rng.uniform(-.1,.1)]));positions.append(np.r_[[x,.023,z],g])
 pts=np.asarray(positions);np.savetxt(O/'metric-points.txt',pts,fmt='%.9f');subprocess.run(['c++','-O2','-std=c++17','-pthread',D/'validate_road.cpp','-o',O/'validate-road'],check=True);actual=np.loadtxt(subprocess.check_output([str(O/'validate-road'),str(O/'road-optical.bin'),str(O/'metric-points.txt')],text=True).splitlines());expected=np.array([oracle(x[:3],x[3:],maps)[0]for x in pts]);patch=np.array([oracle(x[:3],x[3:],maps)[1]for x in pts]);err=abs(actual-expected);# float32 metric coordinate rounding across high-frequency image unavoidable; tolerance tight and reported.
 assert np.max(err)<.0015 and np.max(abs(np.linalg.norm(actual[:,3:6],axis=1)-1))<1e-5 and (patch>.95).any()and(patch<.05).any();j={'sourceReceipt':receipt,'nativeWireSHA256':r['nativeWireSHA256'],'testPoints':len(pts),'inPatch':int((patch>.95).sum()),'outPatch':int((patch<.05).sum()),'edgeTransitions':int(((patch>.05)&(patch<.95)).sum()),'maxColorAbsError':float(err[:,:3].max()),'maxNormalAbsError':float(err[:,3:6].max()),'maxRoughnessAbsError':float(err[:,6].max()),'screenDerivativePolicy':'Native no framebuffer derivatives; exact base physical seam floor and LOD0 texel decode.'};(O/'road-proof.json').write_text(json.dumps(j,indent=2));print(j)
if __name__=='__main__':main()
