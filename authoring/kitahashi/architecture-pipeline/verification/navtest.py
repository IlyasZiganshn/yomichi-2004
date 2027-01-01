"""Analytic static walk-mask and movement radius mirrored from the Aki runtime. Normal keyboard play is checked separately. This test does not count as a walk."""
import json,math,sys
from pathlib import Path
import numpy as np
from scipy.ndimage import label
from scipy.spatial import KDTree
W=json.loads(Path(sys.argv[1]).read_text());step=.12
xs=np.arange(-32,75,step);zs=np.arange(-88,53,step);X,Z=np.meshgrid(xs,zs);walk=(X>=-16)&(X<=16)&(Z>=-44)&(Z<=25.75)
for (a,b),(c,d)in zip(W['walkLoop'],W['walkLoop'][1:]):
 dx=c-a;dz=d-b;t=np.clip(((X-a)*dx+(Z-b)*dz)/max(1e-9,dx*dx+dz*dz),0,1);walk|=(X-a-t*dx)**2+(Z-b-t*dz)**2<3.65**2
for a,b,r in W['extraWalk']:walk|=(X-a)**2+(Z-b)**2<r*r
for x,z,w,d,h,y,n in W['solids']:
 if y>=1.6 or h<=.24:continue
 lo=np.searchsorted(xs,x-w/2-.21,side='right');hi=np.searchsorted(xs,x+w/2+.21);l2=np.searchsorted(zs,z-d/2-.21,side='right');h2=np.searchsorted(zs,z+d/2+.21);walk[l2:h2,lo:hi]=False
labs,num=label(walk);idx=lambda x,z:(int(np.abs(zs-z).argmin()),int(np.abs(xs-x).argmin()));L=int(labs[idx(12.25,23.95)]);assert L>0;reach=labs==L;rest=np.stack((X[reach],Z[reach]),axis=1);tree=KDTree(rest);result=[]
for a in W['actions']:
 t=[a['pos'][0],a['pos'][2]];dist,i=tree.query(t);n=len(tree.query_ball_point(t,a.get('range',1.7)));result.append({'object':a['label'],'placeId':a.get('placeId'),'reachable':bool(n),'nearest_allowed_m':round(float(dist),3),'allowed_cells_in_radius':n,'nearest_xz':list(np.round(rest[i],3))})
rh=[]
for p in [(12.25,23.95),(-.28,14.15),(57.16,23.95),(57.16,20.),(57.16,18.5),(57.16,17.48),(-13.0,-59.7),(0.,-61.8),(31.45,23.95),(60.4,23.95),(3.5,-28.8)]:
 rh.append([*p,bool(reach[idx(*p)])])
r={'method':'Static 12cm grid with exact R=.21 AABB solids and walkLoop/extraWalk parity; four-connected flood fill from default gate. Train considered open. This is not a live walk test.','reachable_m2':round(float(np.count_nonzero(reach)*step**2),2),'grid':[len(xs),len(zs)],'actions':result,'points':rh};Path(sys.argv[2]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print('actions',len(result),sum(i['reachable']for i in result),'points',rh,'fail',[x for x in result if not x['reachable']])
