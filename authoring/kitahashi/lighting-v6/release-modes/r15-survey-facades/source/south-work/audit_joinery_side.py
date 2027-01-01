import gzip,json,struct,hashlib
from pathlib import Path
import numpy as np
from collections import defaultdict
exec(open('south-work/audit_group.py').read().split('model=sys.argv')[0].replace('import gzip,json,struct,hashlib,sys',''))
base=Path('south-work/out-joinery-side')
old,a=read(gzip.decompress(Path('r13/imports/architecture/kyoto-south.glb.gz').read_bytes()))
new,b=read((base/'kyoto-south.glb').read_bytes());r=json.loads((base/'receipt.json').read_text())
oldp=old['meshes'][0]['primitives'];newp=new['meshes'][0]['primitives']
def corners(a,p,k):return a(p['attributes'][k])[a(p['indices']).reshape(-1,3)]
for i in range(3):
 ii=r['retainedNonAtlasSourceFaces'][str(oldp[i]['material'])]
 assert all(np.array_equal(corners(a,oldp[i],k)[ii],corners(b,newp[i],k)) for k in ['POSITION','NORMAL','TEXCOORD_0'])
N=3
for p,(k,ii) in zip(newp[N:],[(k,v) for k,v in r['sourceFaceIndicesByMaterial'].items() if v]):
 for ak in ['POSITION','NORMAL']:assert np.array_equal(corners(a,oldp[3],ak)[ii],corners(b,p,ak))
N+=sum(bool(x) for x in r['sourceFaceIndicesByMaterial'].values())
tris=[];material=[];newtri=[];uvs=0;deg=0
for i,p in enumerate(newp):
 t=corners(b,p,'POSITION').astype(np.float64);uv=corners(b,p,'TEXCOORD_0').astype(np.float64);x,y=uv[:,1]-uv[:,0],uv[:,2]-uv[:,0];u=np.abs(x[:,0]*y[:,1]-x[:,1]*y[:,0])*.5;uvs+=int(np.count_nonzero(u<1e-10))
 cr=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);ars=np.linalg.norm(cr,axis=1)*.5;deg+=int(np.count_nonzero(ars<1e-10))
 tris.extend(t);material.extend([p['material']]*len(t));newtri.extend([i>=N]*len(t))
tt=np.array(tris);mats=np.array(material);isnew=np.array(newtri);nn=np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]);nn/=np.linalg.norm(nn,axis=1,keepdims=True);mins=tt.min(1);maxs=tt.max(1)
pairs=[]
for i in range(len(tt)):
 ix=np.where(((nn[i+1:]@nn[i])>.999999)&np.all(mins[i+1:]<=maxs[i]+1e-5,axis=1)&np.all(maxs[i+1:]>=mins[i]-1e-5,axis=1)&(isnew[i+1:]|isnew[i]))[0]+i+1
 ax=np.argmax(abs(nn[i]));axs=[j for j in range(3) if j!=ax]
 for j in ix:
  if np.max(abs((tt[j]-tt[i,0])@nn[i]))>1e-5:continue
  ar=overlap(tt[i][:,axs],tt[j][:,axs])/abs(nn[i,ax])
  if ar>1e-6:pairs.append({'i':i,'j':int(j),'mi':new['materials'][mats[i]]['name'],'mj':new['materials'][mats[j]]['name'],'area':float(ar),'center':(tt[i].mean(0)+tt[j].mean(0)).tolist()})
pairs.sort(key=lambda x:x['area'],reverse=True)
oldall=np.concatenate([corners(a,p,'POSITION').reshape(-1,3) for p in oldp]);rpt={'retainedOriginalCornersExact':True,'oldBounds':[oldall.min(0).tolist(),oldall.max(0).tolist()],'newBounds':[tt.min((0,1)).tolist(),tt.max((0,1)).tolist()],'faces':len(tt),'newFaces':int(isnew.sum()),'geometryDegenerate':deg,'collapsedUV':uvs,'newSameFacingCoplanarPairs':len(pairs),'pairs':pairs}
(base/'geometry-audit.json').write_text(json.dumps(rpt,indent=2));print(json.dumps({k:v for k,v in rpt.items() if k!='pairs'}));print(pairs[:10])
