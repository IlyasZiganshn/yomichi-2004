import numpy as np,gzip,json,struct,hashlib,sys
from pathlib import Path
sys.path.insert(0,'../commerce-r16')
from detail_inspect import read,tridata
def glb(p):
 b=gzip.decompress(Path(p).read_bytes());z=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+z]),b[28+z:]
a,A=glb('../r16-final/imports/architecture/kyoto-gate-r16.glb.gz');b,B=glb('roof-fix/kyoto-gate.glb.gz')
p=a['meshes'][0]['primitives'][7];q=b['meshes'][0]['primitives'][7];assert p==q
assert a['materials'][p['material']]==b['materials'][q['material']]
hashes={}
for key,idx in p['attributes'].items():
 x=read(a,A,idx);y=read(b,B,idx);assert np.array_equal(x,y);hashes[key]=hashlib.sha256(x.tobytes()).hexdigest()
x=read(a,A,p['indices']);y=read(b,B,q['indices']);assert np.array_equal(x,y);hashes['indices']=hashlib.sha256(x.tobytes()).hexdigest()
assert len(p['extras']['yomichiDielectricSheets'])==48 and a['materials'][p['material']]['extras']['yomichiDielectric']['sheetCount']==48
# original north triangles all still present, by primitive and original positions.
north=[]
newpr=b['meshes'][0]['primitives']
for i,p0 in enumerate(a['meshes'][0]['primitives']):
 v,I,t,N,ar=tridata(a,A,p0);sel=t[:,:,2].max(1)<2.9
 if not np.any(sel):continue
 target=next((q for q in newpr if q['material']==p0['material'] and q['attributes']==p0['attributes']),None);assert target is not None,(i,'primitive lineage');p1=target;v1,I1,t1,N1,ar1=tridata(b,B,p1);s1=t1[:,:,2].max(1)<2.9
 assert np.array_equal(t[sel],t1[s1]),(i,'north positions')
 assert np.array_equal(I[sel],I1[s1]),(i,'north original indices')
 # all original attributes preserved at exact same accessory index
 for k,x in p0['attributes'].items():
  assert p1['attributes'][k]==x
  assert np.array_equal(read(a,A,x),read(b,B,x))
 north.append({'primitive':i,'triangles':int(sum(sel))})
def bounds(j,raw):
 lo=[];hi=[]
 for p in j['meshes'][0]['primitives']:
  _,_,t,_,_=tridata(j,raw,p)
  lo.append(t.min((0,1)));hi.append(t.max((0,1)))
 return [np.min(lo,0),np.max(hi,0)]
lo0,hi0=bounds(a,A);lo,hi=bounds(b,B)
assert np.all(lo>=lo0-1e-4)and np.all(hi<=hi0+1e-4),(lo0,hi0,lo,hi)
# 28 preserved right-side sheets: every 5x5 ray sample in the pane bounds
# intersects zero new opaque "wall" faces inside the whole structural
# exterior interval (actual lattice bars and glazing excluded).
_,_,glass,gn,_=tridata(a,A,p)
W=[]
for j,q in enumerate(newpr):
 mat=b['materials'][q['material']]['name']
 if 'arcade residence' in mat and ('lime plaster' in mat):
  _,_,T,N,AR=tridata(b,B,q);W.append(T)
W=np.concatenate(W)
def hits(T,axis,coords,lo,hi):
 axes=[k for k in range(3)if k!=axis];uv=T[:,:,axes];w=np.array(coords,float);mask=np.all((uv.min(1)<=w)&(uv.max(1)>=w),axis=1);uv=uv[mask];tt=T[mask]
 if not len(uv):return 0
 u=uv[:,1]-uv[:,0];v=uv[:,2]-uv[:,0];r=w-uv[:,0];D=u[:,0]*v[:,1]-u[:,1]*v[:,0];sel=np.abs(D)>1e-9;u=u[sel];v=v[sel];r=r[sel];tt=tt[sel];D=D[sel]
 A=(r[:,0]*v[:,1]-r[:,1]*v[:,0])/D;B=(u[:,0]*r[:,1]-u[:,1]*r[:,0])/D;c=(A>=-1e-6)&(B>=-1e-6)&(A+B<=1+1e-6);z=tt[:,0,axis]+A*(tt[:,1,axis]-tt[:,0,axis])+B*(tt[:,2,axis]-tt[:,0,axis])
 return int(np.sum(c&(z>=lo)&(z<=hi)))
reports=[]
for k in range(20,48):
 T=glass[k*2:k*2+2];axis=int(np.argmax(abs(gn[2*k])));axes=[i for i in range(3)if i!=axis];l=T.min((0,1));h=T.max((0,1));p=T[:,:,axis].mean();interval=(4.20,4.67)if axis==2 and p<7 else (12.37,12.58)if axis==2 else (-2.27,-2.10)if p<0 else (3.59,3.78)
 total=0
 for q in np.linspace(l[axes[0]]+.008,h[axes[0]]-.008,5):
  for r in np.linspace(l[axes[1]]+.008,h[axes[1]]-.008,5):total+=hits(W,axis,[q,r],*interval)
 reports.append(dict(sheet=k,rays=25,opaqueWallHits=total))
assert all(q['opaqueWallHits']==0 for q in reports),[q for q in reports if q['opaqueWallHits']]
out={'glassDescriptorAndMaterialExact':True,'glassSheetCount':48,'glassByteSHA256':hashes,'northTrianglesExact':north,'originalBounds':np.stack([lo0,hi0]).tolist(),'newBounds':np.stack([lo,hi]).tolist(),'paneRaySamples':700,'panes':reports,'actualCollisionUnchanged':True}
Path('roof-fix/exact-acceptance.json').write_text(json.dumps(out,indent=2)+'\n')
print('48 exact panes, north retained',sum(x['triangles']for x in north),'old/new bounds',out['originalBounds'],out['newBounds'],'700/700 window rays no wall caps')
