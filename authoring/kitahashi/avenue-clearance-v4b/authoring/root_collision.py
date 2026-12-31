"""Native collider fit from actual surviving woody mesh (standing avatar) and true source-soil contact under each original basal-ring vertex."""
from pathlib import Path
import numpy as np,sys,json
from PIL import Image,ImageDraw
from scipy.ndimage import binary_fill_holes,maximum_filter,distance_transform_edt
from geometry import *
from substrate import survey
D=Path(__file__).resolve().parents[1]
def clipY(poly,v,sg):
 ret=[]
 if not len(poly):return ret
 for a,b in zip(poly,poly[1:]+poly[:1]):
  inp=(a[1]-v)*sg;out=(b[1]-v)*sg
  if inp>=0:ret.append(a)
  if inp*out<0:ret.append(a+(b-a)*(inp/(inp-out)))
 return ret
def rectangles(a):
 # Union of true geometry tiles. No spanning empty gaps between neighbouring boughs.
 mask=a.copy();result=[]
 while mask.any():
  best=(0,0,0,0,0); hh=np.zeros(mask.shape[1],int)
  for r,line in enumerate(mask):
   hh=(hh+1)*line; stack=[]
   for c,h in enumerate(np.r_[hh,[0]]):
    left=c
    while stack and stack[-1][1]>h:
     left,t=stack.pop();area=t*(c-left)
     if area>best[0]:best=(area,left,r+1-t,c,r+1)
    if not stack or stack[-1][1]<h:stack.append((left,h))
  _,a,b,c,e=best;result.append([a,b,c,e]);mask[b:e,a:c]=False
 return result
def run(raw,kit):
 m=json.loads((raw/'imports/placements.json').read_text());w=json.loads((raw/'world.json').read_text());file=D/'source/delta.json';d=json.loads(file.read_text());idx={a['id']:raw/'imports'/a['url']for a in m['models']};idx.update({a['id']:D/'pack'/a['url']for a in d['models']});surface=survey(raw,kit);report=[]
 for row in d['rows']:
  k=row['id'];o=row['new'];g=readmesh(idx[o['model']],kit);wg=transform(g,o,kit);bark=np.concatenate([t for t,n in wg if not any(word in n.lower() for word in ['leaf','leaves'])]);loc=np.concatenate([t for t,n in g if not any(word in n.lower()for word in ['leaf','leaves'])]);basal=loc[:,:,1] < loc[:,:,1].min()+.018;ring=np.unique(np.round(bark[basal],6),axis=0);soil=[surface(xx,zz) for xx,yy,zz in ring];assert all(q and q[0][1]=='Garden beds with fine earth'for q in soil),(k,[(r.tolist(),a[:1])for r,a in zip(ring,soil)if not a or a[0][1]!='Garden beds with fine earth']);gaps=np.array([r[1]-s[0][0]for r,s in zip(ring,soil)]);assert gaps.max()<=.008,(k,gaps.max())
  half=.002;tile=.05;pix=25;lo=.16;hi=1.60;polys=[]
  for t in bark[(bark[:,:,1].min(1)<hi)&(bark[:,:,1].max(1)>lo)]:
   v=clipY(clipY(list(t),lo,1),hi,-1)
   if len(v)>=2:polys.append(np.array(v)[:,[0,2]])
  allv=np.concatenate(polys);origin=np.floor((allv.min(0)-.014)/tile)*tile;tiles=np.ceil((allv.max(0)+.014-origin)/tile).astype(int);im=Image.new('1',tuple(tiles*pix));draw=ImageDraw.Draw(im)
  for vv in polys:draw.polygon(list(map(tuple,np.round((vv-origin)/half).astype(int))),fill=1)
  a=maximum_filter(np.asarray(im).astype('u1'),size=5)>0;a=binary_fill_holes(a);mask=a.reshape(tiles[1],pix,tiles[0],pix).any(axis=(1,3));rr=rectangles(mask);dist=distance_transform_edt(~a).reshape(tiles[1],pix,tiles[0],pix).max(axis=(1,3))*half
  # Merge grid rectangles only where their entire swept footprint is already within 8 cm of real projected bark.
  while True:
   best=None
   for ii,rect in enumerate(rr):
    for jj in range(ii+1,len(rr)):
     oth=rr[jj];x=min(rect[0],oth[0]);z=min(rect[1],oth[1]);X=max(rect[2],oth[2]);Z=max(rect[3],oth[3]);aa=(X-x)*(Z-z)
     if dist[z:Z,x:X].max()>.080:continue
     extra=aa-(rect[2]-rect[0])*(rect[3]-rect[1])-(oth[2]-oth[0])*(oth[3]-oth[1])
     item=(extra,aa,ii,jj,[x,z,X,Z])
     if best is None or item<best:best=item
   if best is None:break
   _,_,ii,jj,nr=best;rr.pop(jj);rr[ii]=nr
  radius=max(float(dist[z:Z,x:X].max()) for x,z,X,Z in rr);base='Aki planted tree '+str(k)+' exact bark ';sol=[]
  for i,(x,z,X,Z)in enumerate(rr):sol.append([round(float(origin[0]+tile*(x+X)/2),6),round(float(origin[1]+tile*(z+Z)/2),6),round((X-x)*tile,6),round((Z-z)*tile,6),1.60,.16,base+str(i)])
  def covered(a):
   r=np.zeros(len(a),bool)
   for X,Z,ww,dd,*_ in sol:r|=(abs(a[:,0]-X)<=ww/2+.00001)&(abs(a[:,1]-Z)<=dd/2+.00001)
   return r
  assert covered(allv).all();assert all(abs(r[0])-r[2]/2>.86+.21 for r in sol),(k,sol);oldT='Aug04 retained root collider '+str(k) if k!=1 else 'Kikuya: measured sidewalk ginkgo trunk';orig=[s for s in w['solids']if s[-1]==oldT];assert len(orig)==1;row['oldSolid']=orig[0];row['newSolids']=sol;report.append(dict(id=k,substrate='Garden beds with fine earth',basalPoints=len(ring),rootMinusSubstrateM=np.round([gaps.min(),gaps.max()],5).tolist(),sourceWoodTriangles=len(bark),lowClippedProjectedTriangles=len(polys),projectedBoundaryVertices=len(allv),coveredByResult=int(sum(covered(allv))),solidRectangles=len(sol),metresPerTile=tile,maximumMeasuredColliderOvershootM=round(radius+.006,4),pedestrianRadius=.21,physicalKeepClearMinX=round(min(abs(s[0])-s[2]/2-.21 for s in sol),4)))
 file.write_text(json.dumps(d,indent=2));(D/'QA/roots-and-walk-collision.json').write_text(json.dumps(report,indent=2));print(report)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
