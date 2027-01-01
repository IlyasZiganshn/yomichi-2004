"""Compile measured mixed-scene range/radiance into roughness-matched reflections.
Usage: python install_transport.py path-to-bake final-web-build [--samples 128]
The GGX convolution is local to each capture. Base-level A stores ray depth and
is used for visibility-aware diffuse interpolation and parallax reconstruction.
"""
from pathlib import Path
import argparse,gzip,hashlib,json,math,shutil,struct
import numpy as np
def gz(b):return gzip.compress(b,compresslevel=6,mtime=0)
def samples(n):
 i=np.arange(n,dtype=np.uint32);a=np.zeros(n,dtype=np.float64);j=i.copy()
 for k in range(32):a+=((j>>k)&1)*2.**(-k-1)
 return (i+.5)/n,np.mod(a+.5/n,1)
def directions(w,h):
 xx,yy=np.meshgrid((np.arange(w)+.5)/w,(np.arange(h)+.5)/h)
 phi=(xx.ravel()-.5)*2*np.pi;lat=(yy.ravel()-.5)*np.pi
 return np.stack([np.cos(lat)*np.cos(phi),np.sin(lat),np.cos(lat)*np.sin(phi)],-1)
def filt(A, rough, width, height, ns):
 sites,H,W,_=A.shape;R=directions(width,height);up=np.broadcast_to([0.,1.,0.],R.shape);T=np.cross(up,R);T/=np.maximum(np.linalg.norm(T,axis=1,keepdims=True),.00001);B=np.cross(R,T)
 u,v=samples(ns);a2=rough**4;cw=np.sqrt((1-v)/(1+(a2-1)*v));sw=np.sqrt(np.maximum(0,1-cw*cw));p=2*np.pi*u
 nh=(sw*np.cos(p))[None,:,None]*T[:,None,:]+(sw*np.sin(p))[None,:,None]*B[:,None,:]+cw[None,:,None]*R[:,None,:]
 L=2*cw[None,:,None]*nh-R[:,None,:];nl=np.maximum(0,(L*R[:,None,:]).sum(-1));wt=nl/np.maximum(1.e-8,nl.sum(1,keepdims=True))
 # Bilinear area sample on the lat/long capture, wrapping across +X seam.
 fx=((np.arctan2(L[...,2],L[...,0])/(2*np.pi)+.5)%1)*W-.5
 fy=np.clip((np.arcsin(np.clip(L[...,1],-1,1))/np.pi+.5)*H-.5,0,H-1)
 x=np.floor(fx).astype(np.int32);y=np.floor(fy).astype(np.int32);wx=fx-x;wy=fy-y
 def off(dx,dy):return (np.minimum(H-1,y+dy)*W+(x+dx)%W)
 flat=A[...,:3].reshape(sites,-1,3);out=np.zeros((sites,len(R),4),np.float32)
 for i in range(sites):
  for j,k,c in [(0,0,(1-wx)*(1-wy)),(1,0,wx*(1-wy)),(0,1,(1-wx)*wy),(1,1,wx*wy)]:
   out[i,:,:3]+=np.einsum('xsd,xs->xd',flat[i][off(j,k)],(wt*c).astype(np.float32))
 out[:,:,-1]=1
 return out.reshape(sites,height,width,4)
def run(b,d,ns):
 inp=b/'reflections.bin.gz';out=d/'imports';I=json.loads((b/'irradiance.json').read_text());J=json.loads((b/'reflections.json').read_text());assert J['positions']==I['positions'] and 1<len(I['positions'])<=252
 A=np.frombuffer(gzip.decompress(inp.read_bytes()),'<f2').reshape(-1,J['height'],J['width'],4).astype(np.float32)
 assert len(A)==len(I['positions']) and np.all(np.isfinite(A)) and A.min()>=0
 H,W=A.shape[1:3];raw=bytearray();dims=[];levelCount=1+int(math.log2(max(W,H)))
 for i in range(levelCount):
  u,v=max(1,W>>i),max(1,H>>i);r=i/(levelCount-1)
  level=A if i==0 else filt(A,r,u,v,ns);dims.append([u,v]);raw.extend(level.astype('<f2').tobytes())
 name='district-specular.bin.gz';out.mkdir(parents=True,exist_ok=True);(out/name).write_bytes(gz(raw));I['version']=2;I['radiance']={'bin':name,'levels':dims,'encoding':'RGBA16F: scene-linear GGX; base A metres','shSiteLayout':'shared','samplesPerRoughTexel':ns,'sourceSha256':hashlib.sha256(inp.read_bytes()).hexdigest(),'sha256':hashlib.sha256((out/name).read_bytes()).hexdigest()}
 (out/'irradiance.json').write_text(json.dumps(I,ensure_ascii=False,separators=(',',':'))+'\n')
 print('Installed measured diffuse + GGX captures:',len(I['positions']),'sites, mips',dims,'roughness convolution',ns,'rays/texel;',len(raw),'raw bytes;', (out/name).stat().st_size,'transferred bytes.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('bake',type=Path);p.add_argument('dist',type=Path);p.add_argument('--samples',type=int,default=128);a=p.parse_args();assert a.samples>=16;run(a.bake,a.dist,a.samples)
