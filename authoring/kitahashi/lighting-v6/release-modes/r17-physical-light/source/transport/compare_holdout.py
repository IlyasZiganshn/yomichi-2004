import json,gzip,hashlib
from pathlib import Path
import numpy as np
p=Path('r16-gi/holdout-day');ids=json.load(open(p/'holdout-indices.json'));old=json.load(open('r16-gi/site/imports/irradiance.json'));N=len(ids);W,H=64,32
A=np.fromfile(p/'holdout-radiance.f32','<f4').reshape(N,H,W,4);assert np.isfinite(A).all() and A.min()>=0 and A.max()<65504
blob=gzip.decompress(Path('r16-gi/site/imports/district-specular.bin.gz').read_bytes());B=np.frombuffer(blob,'<f2',count=len(old['positions'])*H*W*4).reshape(len(old['positions']),H,W,4).astype(np.float32)[ids]
Y,X=np.indices((H,W));lat=((Y+.5)/H-.5)*np.pi;phi=((X+.5)/W-.5)*2*np.pi;dx,dy,dz=np.cos(lat)*np.cos(phi),np.sin(lat),np.cos(lat)*np.sin(phi);om=2*np.pi/W*(np.sin(((Y+1)/H-.5)*np.pi)-np.sin((Y/H-.5)*np.pi))
def basis(dx,dy,dz):
 return np.stack([np.full_like(dx,.2820947918),.4886025119*dy,.4886025119*dz,.4886025119*dx,1.092548431*dx*dy,1.092548431*dy*dz,.3153915653*(3*dz*dz-1),1.092548431*dx*dz,.5462742153*(dx*dx-dy*dy)],-1)
# EXACT historic Yomichi Lambert SH9 projection.
sh=np.einsum('ij,nic->njc',basis(dx,dy,dz).reshape(-1,9)*om.reshape(-1,1)*np.array([1]+[2/3]*3+[1/4]*5),A[:,:,:,:3].reshape(N,-1,3))
normals=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],float)
normnames=['east','west','up','down','south','north'];bb=basis(normals[:,0],normals[:,1],normals[:,2]);oldsh=np.array(old['sh9']).reshape(-1,9,3)[ids]
newE=np.maximum(.001,np.einsum('mi,nic->nmc',bb,sh));oldE=np.maximum(.001,np.einsum('mi,nic->nmc',bb,oldsh));lum=np.array([.2126,.7152,.0722]);nl=newE@lum;ol=oldE@lum;ratio=nl/np.maximum(1e-5,ol)
q=np.stack([dx,dy,dz],-1);direct=np.einsum('myx,nyxc->nmc',np.maximum(0,np.einsum('mi,yxi->myx',normals,q))*om/np.pi,A[:,:,:,:3]);oldDir=np.einsum('myx,nyxc->nmc',np.maximum(0,np.einsum('mi,yxi->myx',normals,q))*om/np.pi,B[:,:,:,:3]);delta=abs(newE-direct)
R=A[:,:,:,3];OR=B[:,:,:,3];newLum=A[:,:,:,:3]@lum;oldLum=B[:,:,:,:3]@lum
report=[]
for j,i in enumerate(ids):
 report.append({'siteIndex':i,'sitePosition':old['positions'][i],'ambientLumaOld':dict(zip(normnames,ol[j].round(6).tolist())),'ambientLumaNew':dict(zip(normnames,nl[j].round(6).tolist())),'ratiosNewOverOld':dict(zip(normnames,ratio[j].round(3).tolist())),'upLumaRatio':float(ratio[j,2]),'northFacingFacadeLumaRatio':float(ratio[j,5]),'medianRangeOldM':float(np.median(OR[j])),'medianRangeNewM':float(np.median(R[j])),'nearOpaqueRangeFracOld':float((OR[j]<.17).mean()),'nearOpaqueRangeFracNew':float((R[j]<.17).mean()),'visibleSkyOld':float(np.sum((OR[j]>399)*om)/(4*np.pi)),'visibleSkyNew':float(np.sum((R[j]>399)*om)/(4*np.pi)),'directionTexelsRangeChangedGt0_5m':int((abs(R[j]-OR[j])>.5).sum()),'directionTexelsRadianceMeanOld':float(np.sum(oldLum[j]*om)/(4*np.pi)),'directionTexelsRadianceMeanNew':float(np.sum(newLum[j]*om)/(4*np.pi))})
summ={'scope':'Day private R16 snapshot, before pending corrected west/gate/tree geometry changes; physically matched source capture candidate, not final release. Old distributed R9 probe/SH field vs new full-material exact-source geometry holdout. Not a rendered visual A/B.','sites':N,'spp':64,'W':W,'H':H,'primaryPaths':N*W*H*64,'traceSeconds':36.761,'directionRangeChangedGt0_5m':int((abs(R-OR)>.5).sum()),'totalDirectionTexels':N*W*H,'medianAbsRelativeAmbientChange':float(np.median(abs(ratio-1))),'medianRatioAmbient':float(np.median(ratio)),'ambientCardinalRatiosMinMax':[float(ratio.min()),float(ratio.max())],'SHApproxAbsP95':float(np.quantile(delta,.95)),'maxRawRadiance':float(A[:,:,:,:3].max()),'nearSiteBlockers':[x['siteIndex']for x in report if x['nearOpaqueRangeFracNew']>.28],'actualOldFieldSHA256':hashlib.sha256(Path('r16-gi/site/imports/district-specular.bin.gz').read_bytes()).hexdigest(),'captureInputDigest':json.load(open(p/'capture-input.json'))['inputDigest'],'perSite':report}
(p/'holdout-comparison.json').write_text(json.dumps(summ,indent=2))
print({k:v for k,v in summ.items()if k!='perSite'})
for x in report:print(x['siteIndex'],x['sitePosition'],'up',round(x['upLumaRatio'],2),'north-facing',round(x['northFacingFacadeLumaRatio'],2),'near',round(x['nearOpaqueRangeFracNew'],3),'range change',x['directionTexelsRangeChangedGt0_5m'])
