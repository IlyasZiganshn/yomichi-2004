"""Exact front-sight ray depth and first-hit interpolated geometric/shading normal audit."""
import json,sys
from pathlib import Path
import numpy as np
P=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(P/'authoring'));from model_parts import MGLB
def metric(path):
 raw=MGLB(path);T=[];N=[];M=[]
 for q in raw.meshes():
  mat=raw.j['materials'][q['m']]['name'];t=q['P'][q['I']];n=q['N'][q['I']];r=(t[:,:,1].max(1)>.42)&(t[:,:,1].min(1)<2.23)&(t[:,:,2].max(1)>-.12)&(t[:,:,2].min(1)<.115)&(((t[:,:,0].max(1)>-4.117)&(t[:,:,0].min(1)<-3.67))|((t[:,:,0].max(1)>.18)&(t[:,:,0].min(1)<.628)))
  if r.any():T.append(t[r]);N.append(n[r]);M.extend([mat]*r.sum())
 T=np.concatenate(T);N=np.concatenate(N);A=T[:,0];B=T[:,1]-A;C=T[:,2]-A;u0=T.min(1);u1=T.max(1);e=np.cross(B,C);nz=e[:,2]/np.maximum(np.linalg.norm(e,axis=1),1e-8);d=np.array([0,0,-1.]);v=np.cross(np.broadcast_to(d,B.shape),C);D=(v*B).sum(1);iD=np.divide(1,D,out=np.full(len(D),np.nan),where=abs(D)>1e-10);m=np.asarray(M,dtype=object);counts={'samples':0,'pierVisible':0,'firstWithin8mmOfAnother':0,'firstWithin1p8mmOfAnother':0,'nearGrazingShadingNormalNzBelowPoint4':0,'nearGrazingGeometryNzBelowPoint4':0}
 for a,b in [(-4.112,-3.672),(.187,.624)]:
  for x in np.linspace(a,b,65):
   xx=(u0[:,0]<=x+1e-6)&(u1[:,0]>=x-1e-6)
   for y in np.linspace(.44,2.20,151):
    ix=np.flatnonzero(xx&(u0[:,1]<=y+1e-6)&(u1[:,1]>=y-1e-6));p=np.array([x,y,.25]);counts['samples']+=1;s=p-A[ix];h=np.cross(s,B[ix]);u=(v[ix]*s).sum(1)*iD[ix];w=(h@d)*iD[ix];t=(C[ix]*h).sum(1)*iD[ix];ok=np.flatnonzero((u>=-1e-6)&(w>=-1e-6)&(u+w<=1.000001)&(t>.001)&(t<.39))
    if not len(ok):continue
    jj=ok[np.argsort(t[ok])];k=jj[0];q=ix[k];n=(1-u[k]-w[k])*N[q,0]+u[k]*N[q,1]+w[k]*N[q,2];n/=max(np.linalg.norm(n),1e-12)
    if 'cu_'not in str(m[q]) and 'patina transfer'not in str(m[q]):continue
    counts['pierVisible']+=1;counts['nearGrazingShadingNormalNzBelowPoint4']+=bool(n[2]<.4);counts['nearGrazingGeometryNzBelowPoint4']+=bool(nz[q]<.4)
    t2=t[jj];t2=t2[t2-t[k]>1e-5]
    if len(t2):counts['firstWithin8mmOfAnother']+=bool(t2[0]-t[k]<.008);counts['firstWithin1p8mmOfAnother']+=bool(t2[0]-t[k]<.0018)
 return counts
out={'before':metric(sys.argv[1]),'after':metric(sys.argv[2])};Path(sys.argv[3]).write_text(json.dumps(out,indent=2));print(out)
