"""Independent exact source probe support and epsilon-continuity proof.
No browser, no asset modification. Shader math in double with actual FP16
range captures, actual SH grid reconstructed exactly as shipping shader."""
from pathlib import Path
import json,gzip,numpy as np,hashlib,sys,math,time
S=Path(sys.argv[1]);O=Path(sys.argv[2]);O.mkdir(parents=True,exist_ok=True)
d=json.load(open(S/'imports/irradiance.json'));p=np.asarray(d['positions'],float);C=np.asarray(d['sh9'],float).reshape(-1,9,3);np0=len(p);lo=np.array([-32,-2,-82.]);dims=np.array([53,10,66]);cell=np.array([2.,2.,2.]);delta=np.linalg.norm(cell*.5);margin=.25;eps=1e-5;L=np.array([.2126,.7152,.0722]);hi=lo+dims*cell
zg,yg,xg=np.meshgrid(np.arange(dims[2]),np.arange(dims[1]),np.arange(dims[0]),indexing='ij');grid=np.stack((xg,yg,zg),-1).reshape(-1,3);centers=lo+(grid+.5)*cell
pair=np.sum(abs(p[:,None,:]-p[None,:,:])*cell,axis=2);cand=np.full((len(centers),24),-1,np.int32);counts=[];old=np.empty((len(centers),4),np.int32)
for first in range(0,len(centers),512):
 P=centers[first:first+512];dd=((P[:,None,:]-p[None,:,:])**2).sum(2);r=np.sqrt(dd)
 for k,(q,v) in enumerate(zip(dd,r)):
  order=np.argsort(q,kind='stable');old[first+k]=order[:4];near=np.flatnonzero(v<=v[order[4]]+2*delta+margin+eps)
  dif=q[near,None]-q[None,near]-pair[np.ix_(near,near)]-margin*(v[near,None]+v[None,near]+2*delta)
  keep=near[(dif>eps).sum(1)<5];keep=keep[np.argsort(q[keep],kind='stable')];assert 5<=len(keep)<=24
  counts.append(len(keep));cand[first+k,:len(keep)]=keep
rad=gzip.decompress((S/'imports'/d['radiance']['bin']).read_bytes());W,H=d['radiance']['levels'][0];A=np.frombuffer(rad,'<f2',count=np0*W*H*4).reshape(np0,H,W,4)[...,3].astype(float)
# EXACT source shTexture grid 32x24 and legacy floor preserved in base overlay.
sw,sh=32,24;lat=((np.arange(sh)+.5)/sh-.5)*np.pi;phi=((np.arange(sw)+.5)/sw-.5)*2*np.pi;X=np.cos(lat)[:,None]*np.cos(phi)[None,:];Y=np.broadcast_to(np.sin(lat)[:,None],X.shape);Z=np.cos(lat)[:,None]*np.sin(phi)[None,:]
basis=np.stack([np.full_like(X,.28209479),.48860251*Y,.48860251*Z,.48860251*X,1.09254843*X*Y,1.09254843*Y*Z,.31539157*(3*Z*Z-1),1.09254843*X*Z,.54627422*(X*X-Y*Y)],axis=-1)
SH=np.maximum(.001,np.einsum('hwk,pkc->phwc',basis,C)).astype('<f2').astype(float)
def cell_id(S):
 q=np.clip(np.floor((S-lo)/cell).astype(int),0,dims-1);return (q[:,2]*dims[1]+q[:,1])*dims[0]+q[:,0]
def smooth(a):a=np.clip(a,0,1);return a*a*(3-2*a)
def latlong(d):return (np.arctan2(d[...,2],d[...,0])/(2*np.pi)+.5)%1,np.arcsin(np.clip(d[...,1],-1,1))/np.pi+.5
def bilinear(T,ids,u,v):
 h,w=T.shape[1:3];x=u*w-.5;y=v*h-.5;i=np.floor(x).astype(int);j=np.floor(y).astype(int);fx=x-i;fy=y-j;i0=i%w;i1=(i+1)%w;j0=np.clip(j,0,h-1);j1=np.clip(j+1,0,h-1);i=np.maximum(ids,0)
 if T.ndim==4:fx=fx[...,None];fy=fy[...,None]
 return (T[i,j0,i0]*(1-fx)+T[i,j0,i1]*fx)*(1-fy)+(T[i,j1,i0]*(1-fx)+T[i,j1,i1]*fx)*fy
def field(P,N,mode):
 S=np.clip(P,lo,hi);idx=cell_id(S);I=cand[idx] if mode=='new' else old[idx];valid=I>=0;J=np.maximum(I,0);cd=p[J];q=P[:,None,:]-cd;r2=np.maximum(.03,(q*q).sum(2));r=np.sqrt(r2);di=q/r[...,None];u,v=latlong(di);limit=bilinear(A,J,u,v);ep=np.clip(.14+.075*r,.2,.68);open=1-smooth((r-limit-ep)/.6);hemi=np.clip(.5-.5*(di*N[:,None,:]).sum(2),.1,1)
 if mode=='new':
  dist=np.linalg.norm(S[:,None,:]-cd,axis=-1);dist=np.where(valid,dist,np.inf);k=np.partition(dist,4,axis=1)[:,4];radius=k+margin;span=np.maximum(.999*margin,radius-dist.min(1));shape=smooth((radius[:,None]-dist)/span[:,None])
 else:shape=smooth(1-r2/(r2.max(1)[:,None]+2.25))
 a=hemi*shape/(.7+r2)*valid;visible=(a*open).sum(1);a*=1+smooth((visible-.001)/.024)[:,None]*(-.98+.98*open);assert (a.sum(1)>0).all();a/=a.sum(1)[:,None];u,v=latlong(N);E=bilinear(SH,J,u[:,None],v[:,None]);return (a[...,None]*E).sum(1), (a>0).sum(1)
# Full grid interior face centers +/- epsilon. Verify no missing physical
# support vs all 160 probes, plus continuous radiance on these boundaries.
points=[];axis=[]
for ax in range(3):
 keep=grid[:,ax]<dims[ax]-1;P=centers[keep].copy();P[:,ax]+=cell[ax]*.5;points.append(P);axis.extend([ax]*len(P))
P=np.concatenate(points);axis=np.asarray(axis);B=np.zeros_like(P);B[np.arange(len(P)),axis]=1.;N=np.tile([.01,.9999,-.0087],(len(P),1));N[axis==1]=[.994,.1,.03];N[axis==2]=[.04,.12,.992];N/=np.linalg.norm(N,axis=1)[:,None]
e=1e-5;before=P-e*B;after=P+e*B;oldj=[];newj=[];olda=[];newa=[];active=[];checked=0;miss=0
def support_check(P):
 global checked,miss
 R=np.clip(P,lo,hi);dist=np.linalg.norm(R[:,None,:]-p[None,:,:],axis=-1);r5=np.partition(dist,4,axis=1)[:,4];act=dist<r5[:,None]+margin;ii=cand[cell_id(R)];covered=(ii[:,:,None]==np.arange(np0)[None,None,:]).any(1);miss+=int(np.sum(act&~covered));checked+=len(P);assert np.all(covered[act])
for i in range(0,len(P),512):
 sl=slice(i,i+512);a=before[sl];b=after[sl];n=N[sl];support_check(a);support_check(b)
 A0,_=field(a,n,'old');B0,_=field(b,n,'old');A1,c1=field(a,n,'new');B1,c2=field(b,n,'new')
 oa=abs((A0-B0)@L);na=abs((A1-B1)@L);oldj.extend((oa/np.maximum(.001,np.maximum(A0@L,B0@L))).tolist());newj.extend((na/np.maximum(.001,np.maximum(A1@L,B1@L))).tolist());olda.extend(oa.tolist());newa.extend(na.tolist());active.extend(c1.tolist()+c2.tolist())
# All centers + deterministic in-cell random position and source witness poses.
rng=np.random.default_rng(7127);Q=np.concatenate([centers,centers+rng.uniform(-1,1,centers.shape)*cell*.49,np.array([[18,2.81,22.675],[38,2.81,25.4],[-.1,2.556967213, -27.95],[14.5,2.81,25.4]])])
for i in range(0,len(Q),512):support_check(Q[i:i+512]);_,c=field(Q[i:i+512],np.tile([0,1,0],(len(Q[i:i+512]),1)),'new');active.extend(c.tolist())
# Actual screenshot source ground poses, locate each crossed axis-aligned
# grid plane at same source terrain segment. Epsilon test same world normal.
w=json.load(open('qa-v6/night-live-r7/road-source-audit.json'));pairs=[]
for name in set(x['view']for x in w['samples']):
 for col in set(x['pixel'][0]for x in w['samples']):
  r=sorted([x for x in w['samples']if x['view']==name and x['pixel'][0]==col and x['model']=='district-road'],key=lambda x:x['pixel'][1])
  for a,b in zip(r,r[1:]):
   P0=np.asarray(a['pos']);P1=np.asarray(b['pos']);n=np.asarray(a['geomNormal']);P0+=n*.08;P1+=n*.08
   for ax in (0,2):
    if abs(P1[ax]-P0[ax])<1e-10:continue
    for coord in lo[ax]+np.arange(1,dims[ax])*cell[ax]:
     t=(coord-P0[ax])/(P1[ax]-P0[ax])
     if not 0<t<1:continue
     x=P0+t*(P1-P0);dir=np.zeros(3);dir[ax]=e;pt=np.array([x-dir,x+dir]);nn=np.array([n,n]);oo,_=field(pt,nn,'old');ne,cc=field(pt,nn,'new');ol=oo@L;nl=ne@L
     pairs.append(dict(view=name,pixels=[a['pixel'],b['pixel']],axis=ax,coordinate=float(coord),point=x.tolist(),oldLuma=ol.tolist(),newLuma=nl.tolist(),oldRatio=float(max(ol)/max(1e-9,min(ol))),newRatio=float(max(nl)/max(1e-9,min(nl))),active=cc.tolist()))
q=lambda x:[float(y)for y in np.quantile(x,[.5,.9,.99,1])];pairs.sort(key=lambda x:x['oldRatio'],reverse=True)
receipt={'status':'PASS','sourceInputDigest':d['inputDigest'],'sceneSHA256':hashlib.sha256((S/'imports/irradiance.json').read_bytes()).hexdigest(),'captureSHA256':hashlib.sha256((S/'imports'/d['radiance']['bin']).read_bytes()).hexdigest(),'scope':'Actual source SH and FP16 depth capture, current floor=.001 unchanged; complete shared-grid-face-center ±10µm boundary proof on all 3 axes with normals varied plus random/center/all-support brute force, actual screenshot ground geometry positions. This is numerical, no browser/pixel visual acceptance.','cellCount':len(centers),'candidateSlotsMax':max(counts),'candidateQuantilesMedianP90P99Max':q(counts),'supportCheckedPositions':checked,'missedPhysicalSupportSites':miss,'activeSitesMedianP90P99Max':q(active),'boundaryPairs':len(P),'oldRelativeJumpMedianP90P99Max':q(oldj),'newRelativeJumpMedianP90P99Max':q(newj),'oldAbsJumpMedianP90P99Max':q(olda),'newAbsJumpMedianP90P99Max':q(newa),'actualRoadBoundaryPairs':len(pairs),'worstActualWitnessEdges':pairs[:12],'allActualWitnessEdges':pairs}
assert miss==0 and max(newj)<.02, max(newj)
(O/'continuous-grid-proof.json').write_text(json.dumps(receipt,indent=2));print(json.dumps({k:v for k,v in receipt.items() if k not in ('allActualWitnessEdges','worstActualWitnessEdges')},indent=2));print('worst witness',pairs[:2])
