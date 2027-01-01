from pathlib import Path
import numpy as np,gzip,json,struct,sys,math
def survey(raw,kit):
 names=json.loads((kit/'manifests/names.json').read_text());ids=np.frombuffer(gzip.decompress((kit/'manifests/ids.u16.gz').read_bytes()),'<u2');dt=np.dtype([('p','<f4',3),('n','i1',3),('f','i1'),('uv','<f4',2),('c','u1',3),('m','u1')]);vv=np.frombuffer(gzip.decompress((raw/'scene.bin.gz').read_bytes()),dt).reshape(-1,3);v=vv['p'];f=vv['f'][:,0];sel=(f!=-1)&(v.min(1)[:,1]<.18)&(v.max(1)[:,1]>-.14)&(v.max(1)[:,0]>-5.7)&(v.min(1)[:,0]<5.7)&(v.max(1)[:,2]>-23)&(v.min(1)[:,2]<22);t=v[sel];I=ids[sel];a=t[:,0];u=t[:,1]-a;d=t[:,2]-a;den=u[:,0]*d[:,2]-u[:,2]*d[:,0];den[abs(den)<1e-10]=np.nan

 def surface(x,z):
  X=x-a[:,0];Z=z-a[:,2];s=(X*d[:,2]-Z*d[:,0])/den;r=(u[:,0]*Z-u[:,2]*X)/den;y=a[:,1]+s*u[:,1]+r*d[:,1];keep=(s>=0)&(r>=0)&(r+s<=1)&(y<.18)&(y>-.14);ret=sorted([(round(float(Y),6),names[j])for Y,j in zip(y[keep],I[keep])],reverse=True);return ret
 return surface
