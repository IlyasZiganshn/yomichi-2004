"""Independent final array of all relocated real-source plants simultaneously; actual raw incoming V6 surrounding geometry,
exact root substrate, full finite triangle contact, exact projected route edges, measured physical collider tiles and views from trusted path lines."""
import os,sys,json,math,struct,subprocess,tempfile,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import binary_fill_holes,maximum_filter,distance_transform_edt
import fit_scene as F
P=F.P;out=Path(os.environ.get('YOMI_VERIFY_OUT',str(P/'QA/independent-final.json')));inputFit=F.args.out;src=json.loads(inputFit.read_text());rows=src['rows'];F.accepted=rows;F.retired={r['old']['landmark']for r in rows}
def clip(poly,h,sg):
 out=[]
 if not len(poly):return out
 for a,b in zip(poly,poly[1:]+poly[:1]):
  v=(a[1]-h)*sg;w=(b[1]-h)*sg
  if v>=0:out.append(a)
  if v*w<0:out.append(a+(b-a)*(v/(v-w)))
 return out
def polygons(t,lo,hi):
 A=[]
 for p in t[(t[:,:,1].max(1)>lo)&(t[:,:,1].min(1)<hi)]:
  q=clip(clip(list(p),lo,1),hi,-1)
  if len(q)>=2:A.append(np.array(q)[:,[0,2]])
 return A
def one(p,a,b):
 v=b-a;z=p-a;r=np.clip((z*v).sum(1)/np.maximum((v*v).sum(1),1e-20),0,1);return np.linalg.norm(z-r[:,None]*v,axis=1)
def cross(a,b):return a[:,0]*b[:,1]-a[:,1]*b[:,0]
def inside(point,pg):
 if len(pg)<3:return False
 A=pg;B=np.roll(pg,-1,axis=0);C=B-A;D=point-A;q=cross(C,D);return (np.all(q>=-1e-9)or np.all(q<=1e-9))and abs(sum(cross(A,B)))>1e-10
def min_route(poly):
 if not poly:return 99.
 A=np.concatenate(poly);B=np.concatenate([np.roll(p,-1,axis=0)for p in poly]);L=np.array([p.min(0)for p in poly]);H=np.array([p.max(0)for p in poly]);dist=1e10
 for path in F.routes:
  for c,d in zip(path,path[1:]):
   v=B-A;W=np.broadcast_to(d-c,v.shape);r=A-c;den=cross(W,v);den=np.where(abs(den)>1e-11,den,np.nan);s=cross(r,v)/den;t=cross(r,W)/den
   if ((s>=0)&(s<=1)&(t>=0)&(t<=1)).any():return 0.
   for q in (c,d):
    sel=np.flatnonzero(np.all(L<=q,axis=1)&np.all(H>=q,axis=1))
    if any(inside(q,poly[i])for i in sel):return 0.
   dist=min(dist,float(F.point_seg(A,c,d).min()),float(F.point_seg(B,c,d).min()),float(one(c,A,B).min()),float(one(d,A,B).min()))
 return dist
def rectangle_union(mask):
 result=[];mask=mask.copy()
 while mask.any():
  best=(0,0,0,0,0);h=np.zeros(mask.shape[1],int)
  for y,row in enumerate(mask):
   h=(h+1)*row;stk=[]
   for x,v in enumerate(np.r_[h,[0]]):
    a=x
    while stk and stk[-1][1]>v:
     a,n=stk.pop();area=n*(x-a)
     if area>best[0]:best=(area,a,y+1-n,x,y+1)
    if not stk or stk[-1][1]<v:stk.append((a,v))
  _,x,z,X,Z=best;result.append([x,z,X,Z]);mask[z:Z,x:X]=False
 return result
def colliders(wood,root,label,pot):
 lo=float(min(root[1]+.018,.08));hi=float(min(1.60,wood.max((0,1))[1]));assert hi>.24;poly=polygons(wood,lo,hi);pts=np.concatenate(poly);tile=.05;pix=20;origin=np.floor((pts.min(0)-.014)/tile)*tile;N=np.ceil((pts.max(0)+.014-origin)/tile).astype(int);im=Image.new('1',tuple(N*pix));d=ImageDraw.Draw(im)
 for p in poly:d.polygon(list(map(tuple,np.round((p-origin)*pix/tile).astype(int))),fill=1)
 src=binary_fill_holes(maximum_filter(np.asarray(im).astype('u1'),size=5)>0);mask=src.reshape(N[1],pix,N[0],pix).any(axis=(1,3));r=rectangle_union(mask);D=distance_transform_edt(~src).reshape(N[1],pix,N[0],pix).max(axis=(1,3))*tile/pix
 # Merge only where all of the replacement physical rectangle is within 8cm of actual projected solid geometry.
 while len(r)>1:
  best=None
  for i,a in enumerate(r):
   for j in range(i+1,len(r)):
    b=r[j];x=min(a[0],b[0]);z=min(a[1],b[1]);X=max(a[2],b[2]);Z=max(a[3],b[3])
    if D[z:Z,x:X].max()>.08:continue
    score=((X-x)*(Z-z),i,j,[x,z,X,Z])
    if best is None or score<best:best=score
  if best is None:break
  _,i,j,q=best;r.pop(j);r[i]=q
 sol=[];pol=[];cover=np.zeros(len(pts),bool)
 for i,(x,z,X,Z)in enumerate(r):
  cX,cZ=origin+tile*np.array([(x+X)/2,(z+Z)/2]);w,d=(X-x)*tile,(Z-z)*tile;sol.append([round(float(cX),6),round(float(cZ),6),round(float(w),6),round(float(d),6),round(float(hi),6),round(float(lo),6),label+' measured nature collider '+str(i)]);cover|=(np.abs(pts[:,0]-cX)<=w/2+.00002)&(np.abs(pts[:,1]-cZ)<=d/2+.00002);u=.21;pol.append(np.array([[cX-w/2-u,cZ-d/2-u],[cX+w/2+u,cZ-d/2-u],[cX+w/2+u,cZ+d/2+u],[cX-w/2-u,cZ+d/2+u]]))
 assert cover.all();c=min_route(pol);assert c>.21,(label,c);dist=max(float(D[z:Z,x:X].max())for x,z,X,Z in r)+.006
 return sol,dict(exactClippedWoodOrCeramicProjectedVertices=len(pts),physicalCoveredVertices=int(cover.sum()),maxMeasuredColliderOvershootM=round(dist,5),minimumExpandedPlayerR021RouteClearanceM=round(c,5),colliderCount=len(sol))
def trace(A,p,q):
 a=A[:,0];b=A[:,1]-a;c=A[:,2]-a;v=q-p;K=np.cross(np.broadcast_to(v,c.shape),c);d=(K*b).sum(1);iv=1/np.where(abs(d)>1e-10,d,np.nan);X=p-a;u=(X*K).sum(1)*iv;z=np.cross(X,b);w=z@v*iv;t=(z*c).sum(1)*iv;h=(u>=0)&(w>=0)&(u+w<=1)&(t>.0001)&(t<.998);return bool(h.any())
def walk_view(r,geom):
 o=r['new'];X,Z=o['position'][::2];samples=[]
 for path in F.routes:
  for a,b in zip(path,path[1:]):
   for s in np.linspace(0,1,max(2,int(np.linalg.norm(a-b)/1.0)+1)):
    q=a+(b-a)*s;dist=np.linalg.norm(q-[X,Z])
    if 2.25<dist<10.0:samples.append((dist,q))
 samples.sort(key=lambda p:p[0]);eyes=[]
 for d,q in samples:
  if not any(np.linalg.norm(q-e[0])<1.4 for e in eyes):eyes.append((q,d))
  if len(eyes)>=6:break
 if not eyes:return dict(noExistingPublicPathWithin10m=True)
 area=max(e[1]for e in eyes)+2.5;bg=F.env(o,area,r['style']=='pot')['p'];mn=bg.min(1);mx=bg.max(1);targets=[]
 for t,n in geom:
  for i in np.unique(np.linspace(0,len(t)-1,min(22,len(t))).astype(int)):
   c=t[i].mean(0);targets.append((c,'leaf'if F.leaf(n) else'solid'))
 proof=[]
 for q,dist in eyes:
  p=np.array([q[0],1.605,q[1]]);counts={'leaf':0,'solid':0}
  for target,kind in targets:
   lo=np.minimum(p,target);hi=np.maximum(p,target);ok=np.all(mx>=lo,axis=1)&np.all(mn<=hi,axis=1)
   if not trace(bg[ok],p,target):counts[kind]+=1
  proof.append({'eyeM':p.tolist(),'distanceToRootM':round(float(dist),4),'clearSourceTargetRays':counts,'testedSourceTargets':len(targets)})
 return dict(samples=proof,maximumVisibleTargetRays=max(sum(q['clearSourceTargetRays'].values())for q in proof),worstCaseOtherLeafCardsOpaque=True)
result=[];bad=[];before=after=0
with tempfile.TemporaryDirectory(prefix='nature6-proof-')as p:
 T=Path(p);exe=T/'contact';subprocess.run(['g++','-O3','-std=c++17','-w',str(P/'authoring/contact.cpp'),'-o',str(exe)],check=True)
 for row in rows:
  o=row['new'];sty=row['style'];tree=sty in ['pine','beech'];pot=sty=='pot';geom=F.worldmesh(o['model'],o);allg=np.concatenate([t for t,k in geom]);loc=F.g(o['model']);wood=np.concatenate([t for t,k in geom if not F.leaf(k)])if tree or pot else allg;w0=np.concatenate([t for t,k in loc if not F.leaf(k)])if tree or pot else np.concatenate([t for t,k in loc]);h=w0[:,:,1].min();seed=np.unique(np.round(w0[w0[:,:,1]<h+(.015 if tree else .010)],5),axis=0);rot=F.Rotation.from_rotvec([0,o['yaw'],0]).as_matrix();rp=seed*o['scale']@rot.T+np.array(o['position'])
  if pot:F.potfloor=F.imported_pot_support(o)
  samples=[F.floor(x,z,pot)for x,y,z in rp];valid=all(y is not None and F.support(n,pot)for y,n in samples);gap=[float(q[1]-k[0])for q,k in zip(rp,samples)]if valid else []
  low=allg.min((0,1));high=allg.max((0,1));area=max(np.max(abs(low[[0,2]]-np.array(o['position'])[[0,2]])),np.max(abs(high[[0,2]]-np.array(o['position'])[[0,2]])))+.80
  background=F.env(o,float(area),pot);A=np.concatenate([F.layer(t-np.array(o['position']),int(F.leaf(k)))for t,k in geom]);fn=T/'scene.bin'
  with fn.open('wb')as f:f.write(struct.pack('<ii',len(background),len(A)));background.tofile(f);A.tofile(f)
  raw=subprocess.check_output([str(exe),str(fn),*map(str,o['position'])],input='0 0 1 1 1 0 0 0 1\n',text=True);cnt=list(map(int,raw.split()))[:2];d=min_route(polygons(allg,.1 if tree else .04,1.92 if tree else .72));pass_=valid and gap and max(gap)<=.002 and min(gap)>-.10 and not any(cnt)and d>(.86 if tree else .41 if pot else .30)
  oldf=sum(len(t)for t,k in F.g(row['old']['model']));newf=len(A);before+=oldf;after+=newf;fact={**row,'exactSourceGLBSHA256':hashlib.sha256(F.meshpath(o['model']).read_bytes()).hexdigest(),'exactSourceTriangleCount':newf,'replacedOriginalTriangleCount':oldf,'independentBackgroundTriangles':len(background),'combinedFinalRealTriangleContacts':cnt,'actualRootPointCount':len(rp),'actualRootSubstrateNames':sorted(set(n for y,n in samples)),'actualRootGapM':[round(min(gap),5),round(max(gap),5)]if gap else [],'exactLowFullMeshProjectedDistanceToPublicRoutesM':round(d,6),'passed':bool(pass_)}
  if tree or pot:
   try:
    new,stat=colliders(wood,o['position'],o['landmark'],pot);fact['newSolids']=new;fact['oldSolids']=[s for s in F.world['solids']if s[-1].startswith(row['old']['landmark'])];fact['physicalColliders']=stat;assert len(fact['oldSolids'])==(1 if tree else 0)
   except Exception as e:fact['colliderError']=str(e);fact['passed']=False
   fact['publicPathVisibility']=walk_view(row,geom);fact['passed']=fact['passed']and fact['publicPathVisibility'].get('maximumVisibleTargetRays',0)>0
  if not fact['passed']:bad.append(o['landmark'])
  result.append(fact);print('PASS'if fact['passed']else'FAIL',o['landmark'],cnt,'route',round(d,4),'root',fact['actualRootGapM'],'visible',fact.get('publicPathVisibility',{}).get('maximumVisibleTargetRays'),flush=True)
  out.write_text(json.dumps({'inputGeometry':{'raw':str(F.R),'placementsSHA256':hashlib.sha256((F.R/'imports/placements.json').read_bytes()).hexdigest(),'worldSHA256':hashlib.sha256((F.R/'world.json').read_bytes()).hexdigest(),'sceneSHA256':hashlib.sha256((F.R/'scene.bin.gz').read_bytes()).hexdigest()},'rows':result,'rejectedFitRows':src['rejected'],'allGeometryPassed':False,'failures':bad},indent=2))
final={'inputGeometry':{'raw':str(F.R),'placementsSHA256':hashlib.sha256((F.R/'imports/placements.json').read_bytes()).hexdigest(),'worldSHA256':hashlib.sha256((F.R/'world.json').read_bytes()).hexdigest(),'sceneSHA256':hashlib.sha256((F.R/'scene.bin.gz').read_bytes()).hexdigest()},'rows':result,'rejectedFitRows':src['rejected'],'allGeometryPassed':not bad,'failures':bad,'expandedGeometryBudget':{'replacedOriginalFaces':before,'newFaces':after,'netAddedFaces':after-before,'newHighDetailPineInstances':sum(r['style']=='pine'for r in result),'newHighDetailTerracottaInstances':sum(r['style']=='pot'for r in result)},'method':'Independent transformed actual native and imported static source triangle intersection for all replacement placements simultaneously. Actual existing visible soil or ceramic base support checked separately; fully solid worst-case leaf cards, actual full finite clipped triangle edges versus reachable route lines, actual measured 0.21 radius physical collision, and conservative visibility rays from public route.'}
out.write_text(json.dumps(final,indent=2));print(final['expandedGeometryBudget'],bad);assert not bad
