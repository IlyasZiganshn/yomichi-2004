"""Integrate the static local incident RGB environment over GGX; integrate a 2-D directional-hemispherical Smith GGX response.
Input: raw linear four-channel native probe.f32, 128 x 64 lat-long / layer; exact point ordering in glossy-points.txt.
The HDR environment contains NO direct solar disk; direct sun is treated separately in the fragment shader. No texture boost/gamma."""
import argparse,gzip,math,struct,pathlib,numpy as np
ap=argparse.ArgumentParser();ap.add_argument('source');ap.add_argument('output');ap.add_argument('--samples',type=int,default=96);a=ap.parse_args()
D=pathlib.Path(a.output); D.mkdir(parents=True,exist_ok=True)
E=np.fromfile(a.source,'<f4').reshape(-1,64,128,4)[...,:3]; assert len(E) in (22,34,43,51) and np.isfinite(E).all() and (E>=0).all()
W,H=32,16; n=a.samples; levels=np.linspace(.32,.98,5); LUT=96
def lowdisc(n):
 k=np.arange(n,dtype='u4'); rev=np.zeros(n,dtype='u4')
 for _ in range(32):rev=(rev<<1)|(k&1);k>>=1
 return (np.arange(n)+.5)/n, rev.astype('f8')/2**32
u,v=lowdisc(n);cphi=np.cos(2*np.pi*v);sphi=np.sin(2*np.pi*v)
x,y=np.meshgrid((np.arange(W)+.5)/W,(np.arange(H)+.5)/H);lat=(y.ravel()-.5)*np.pi;lon=(x.ravel()-.5)*2*np.pi
N=np.stack([np.cos(lon)*np.cos(lat),np.sin(lat),np.sin(lon)*np.cos(lat)],axis=-1);T=np.stack([-np.sin(lon),np.zeros(len(lon)),np.cos(lon)],axis=-1);B=np.cross(N,T)
out=np.ones((len(E),len(levels),H,W,4),'<f2')
for l,r in enumerate(levels):
 aa=r**4;ct=np.sqrt((1-u)/(1+(aa-1)*u));st=np.sqrt(1-ct*ct)
 Hvec=N[:,None]*ct[None,:,None]+(T[:,None]*cphi[None,:,None]+B[:,None]*sphi[None,:,None])*st[None,:,None];L=Hvec*(2*ct[None,:,None])-N[:,None]
 wt=np.maximum(2*ct*ct-1,0);wt/=wt.sum()
 fx=(np.arctan2(L[...,2],L[...,0])/(2*np.pi)+.5)*128-.5;fy=(np.arcsin(np.clip(L[...,1],-1,1))/np.pi+.5)*64-.5;i=np.floor(fx).astype(int);j=np.floor(fy).astype(int);f=fx-i;g=fy-j
 for p,env in enumerate(E):
  a0=env[j.clip(0,63),i%128]*(1-f[...,None])+env[j.clip(0,63),(i+1)%128]*f[...,None];a1=env[(j+1).clip(0,63),i%128]*(1-f[...,None])+env[(j+1).clip(0,63),(i+1)%128]*f[...,None]
  out[p,l,...,:3]=((a0*(1-g[...,None])+a1*g[...,None])*wt[None,:,None]).sum(axis=1).reshape(H,W,3)
# different independent angular integral for Fresnel basis A (F0) + B (grazing limit), no material-specific bias.
u,v=lowdisc(512);phi=2*np.pi*v;nv=((np.arange(LUT)+.5)/LUT)[:,None];sv=np.sqrt(1-nv*nv);tab=np.empty((LUT,LUT,2),'<f2')
for k,r in enumerate((np.arange(LUT)+.5)/LUT):
 aa=r**4;ct=np.sqrt((1-u)/(1+(aa-1)*u));hx=np.sqrt(1-ct*ct)*np.cos(phi);vh=np.maximum(0,sv*hx+nv*ct);nl=np.maximum(2*vh*ct-nv,0);smith=lambda x:2*x/np.maximum(1e-12,x+np.sqrt(aa+(1-aa)*x*x));G=smith(nv)*smith(nl)*vh/(nv*ct)
 Fc=(1-vh)**5;tab[k,:,0]=((1-Fc)*G).mean(axis=1);tab[k,:,1]=(Fc*G).mean(axis=1)
assert np.isfinite(out).all() and np.isfinite(tab).all() and tab.min()>=0 and (tab.sum(axis=-1)<1.075).all()
def save(nm,buf):
 with (D/nm).open('wb')as f:
  with gzip.GzipFile(fileobj=f,mode='wb',mtime=0,compresslevel=7)as z:z.write(buf)
save('rough-ibl.bin.gz',struct.pack('<IIII',0x31474959,W,H,len(E)*len(levels))+out.tobytes());save('dc-ggx.bin.gz',struct.pack('<III',0x31434759,LUT,LUT)+tab.tobytes())
print('GGX integration',len(E),len(levels),W,H,n,'directions; LUT 96x96×512 samples; weights at 18/90°:',tab[76,[8,92]].astype(float).tolist(),'bytes=',(D/'rough-ibl.bin.gz').stat().st_size,(D/'dc-ggx.bin.gz').stat().st_size)
