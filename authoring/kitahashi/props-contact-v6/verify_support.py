"""Exact vertical contact witness using R2 world geometry and modified fence."""
from mesh_doc import *
from pathlib import Path
P=Path(__file__).resolve().parent;root=P.parent;R=root/'v6-r2-geometry/imports';pl=json.load(open(R/'placements.json'));mods={m['id']:m['url'] for m in pl['models']}
def support(points,T):
 UV=T[:,:,[0,2]];a=UV[:,0];b=UV[:,1]-a;c=UV[:,2]-a;d=b[:,0]*c[:,1]-b[:,1]*c[:,0];out=[]
 for x in points[:,[0,2]]:
  z=x-a;u=(z[:,0]*c[:,1]-z[:,1]*c[:,0])/np.where(abs(d)>1e-14,d,1);v=(b[:,0]*z[:,1]-b[:,1]*z[:,0])/np.where(abs(d)>1e-14,d,1);ok=(abs(d)>1e-14)&(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6);yy=T[:,0,1]+u*(T[:,1,1]-T[:,0,1])+v*(T[:,2,1]-T[:,0,1]);out.append(max(yy[ok]) if ok.any() else np.nan)
 return np.array(out)
dt=np.dtype([('xyz','<f4',(3,3)),('owner','<u4'),('material','<u4'),('face','<u4'),('flags','<u4')]);base=root/'architecture-v6/verification/r2-audit';W0=np.memmap(base/'world-triangles.bin',dtype=dt,mode='r');owners=json.load(open(base/'extraction.json'))['owners'];ground=[];bamboo={i for i,q in enumerate(owners) if q.get('model')=='garden-bamboo-screen'}
for k in range(0,len(W0),200000):
 q=W0[k:k+200000];v=q['xyz'];mask=(v[:,:,0].max(1)>=9)&(v[:,:,0].min(1)<=24)&(v[:,:,2].max(1)>=4)&(v[:,:,2].min(1)<=13)&(v[:,:,1].max(1)<.15)&(v[:,:,1].min(1)>-.15)&~np.isin(q['owner'],list(bamboo))&((q['flags']&3)==0);ground.append(v[mask])
G=np.concatenate(ground).astype('f8')
def tri(path):
 j,b=read(path);return np.concatenate([p[6] for p in prims(j,b)])
A=tri(R/mods['garden-bamboo-screen']);B=tri(P/'export/courtyard/bamboo-screen.glb');n,a=cross(A);sel=(n[:,1]<-.9999)&(A[:,:,1].max(1)<.04)
rows=[]
for i,q in enumerate(pl['instances']):
 if q['model']!='garden-bamboo-screen':continue
 M=inst(q);before=(A[sel]@M[:3,:3].T+M[:3,3]).reshape(-1,3);after=(B[sel]@M[:3,:3].T+M[:3,3]).reshape(-1,3)
 assert np.array_equal(before[:,[0,2]],after[:,[0,2]]) # position xz preserved
 G0=G[(G[:,:,0].max(1)>=before[:,0].min())&(G[:,:,0].min(1)<=before[:,0].max())&(G[:,:,2].max(1)>=before[:,2].min())&(G[:,:,2].min(1)<=before[:,2].max())];Y=support(before,G0);d0=before[:,1]-Y;d1=after[:,1]-Y
 assert not np.isnan(Y).any() and d1.max()<-.002,(i,float(d1.max()))
 rows.append({'instance':i,'samples':len(Y),'maxGapBeforeM':float(d0.max()),'maxGapAfterM':float(d1.max()),'minimumEmbeddingM':float(-d1.max()),'maxEmbeddingM':float(-d1.min())})
print('All fence cap support samples actually below ground:',len(rows)*rows[0]['samples'],'minimum embed',min(x['minimumEmbeddingM'] for x in rows))
(P/'verification/bamboo-support.json').write_text(json.dumps({'status':'PASS','source':'R2 exact opaque vertical support','instances':rows,'allXZIdentical':True},indent=2)+'\n')
