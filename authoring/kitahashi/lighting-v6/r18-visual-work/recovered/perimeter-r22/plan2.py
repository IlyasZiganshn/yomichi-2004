"""Design explicit private lot lines around the new public shared streets,
not a collision-only world box. Candidate paths audited on exact source geometry."""
from pathlib import Path
import json,numpy as np,math,collections
from scipy.ndimage import binary_fill_holes,label,distance_transform_edt
from scipy.spatial import cKDTree
exec(Path('south-r20/grade_junction3.py').read_text().split('def densify')[0])
# Recovered route alignment, including west bypass. Underlying original
# photographic houses and yard wall silhouettes remain in place.
J=json.load(open('south-r20/junction8-grade-receipt.json'))
samples=np.concatenate([np.array(r['surfaceGrid']).reshape(-1,3)[:,[0,2]]for r in J.values()]);tree=cKDTree(samples)
L=json.load(open('r20-visual/edge-layout.json'))['roads']
active=[q for q in L if q['name'] not in ['Machiya west byway','Rear merchant residential lane']]
active.append({'name':'Machiya west byway retained public section','points':[[-17,18],[-24.8,18],[-26,18.2]],'width':2.72})
rawOcc=R['native']|R['edge']|R['imp']|R['solid'];filled=binary_fill_holes(rawOcc);holes=filled&~rawOcc;labs,n=label(holes);counts=np.bincount(labs.ravel());occupancy=rawOcc|np.isin(labs,np.flatnonzero((counts>1)&(counts*pitch*pitch<360)&(np.arange(len(counts))>0)))
# Known open paths to old local area start/end inside existing corridor, never
# fence across the historical old road; west frontage already exact and built.
points=[[-16,15.1],[-27.0,15.1],[-30.0,15.8],[-34.55,17.65],[-39.75,17.65],[-41.0,16.9],[-43.25,16.9],[-43.45,20.4],[-43.4,21.5],[-43.2,30.5],[-43.5,33.0],[-44.5,40.0],[-44.6,41.5],[-40.3,45.0],[-40.2,55.4],[-37.0,58.5],[-35.5,58.7],[-26.0,58.3],[-20.0,57.5],[-18.0,55.4],[-11.0,55.5],[-4.0,55.5],[1.8,54.4],[3.4,50.2],[3.4,44.5],[4.0,43.0],[4.0,38.0],[6.0,36.0],[9.2,32.5],[12.0,30.3],[13.5,27.0],[13.5,25.5]]
def c(p):
 x,z=np.floor((p-origin)/pitch).astype(int);return x,z
def existing(p):
 x,z=c(p);return occupancy[z,x]
def roadclear(p):
 out=100.
 for v in active:
  for a,b in zip(v['points'],v['points'][1:]):
   a,b=np.array(a),np.array(b);d=b-a;t=np.clip((p-a)@d/(d@d),0,1);out=min(out,float(np.linalg.norm(p-a-t*d)-v['width']/2))
 # new mesh grid vertices sampled <=0.15 apart requires conservative correction.
 return min(out,float(tree.query(p)[0]-.108))
res=[]
for i,(a,b)in enumerate(zip(points,points[1:])):
 a,b=np.array(a),np.array(b);d=b-a;length=float(np.linalg.norm(d));N=max(1,math.ceil(length/.10));S=np.linspace(a,b,N+1)
 status=[];ys=[];clear=[]
 for Q in S:
  h,o=height(*Q);g=roadclear(Q);xx,zz=c(Q);present=bool(occupancy[zz,xx])
  if i==3:k='existing proposed closed gate'
  elif g<.26:k='REJECT crossing public street'
  elif present:k='source structure / footprint'
  elif h is None:k='REJECT no physical ground'
  elif clearance(Q)<.15:k='source support contact'
  else:k='open private lot frontage'
  status.append(k);ys.append(h);clear.append(g)
 cnt=collections.Counter(status);res.append({'i':i,'a':a.tolist(),'b':b.tolist(),'lengthM':length,'classification':cnt,'minRoadClearM':min(clear),'samples':[[*Q.tolist(),y,g,k]for Q,y,g,k in zip(S,ys,clear,status)]})
 print(i,a.tolist(),b.tolist(),round(length,2),dict(cnt),round(min(clear),3))
Path('perimeter-r22/plan2.json').write_text(json.dumps({'status':'draft source audit, reject all crossings of public route/unsupported ground; actual source intersections of physical barriers and original architecture must be proven. Perimeter continuity and whole actual navigation still pending.','reference':['https://www.city.kyoto.lg.jp/sogo/page/0000013986.html','https://kyoto-bunkaisan.city.kyoto.lg.jp/kyotoisan/nintei-theme/kyoumachiya.html'],'points':points,'segments':res},indent=2))
