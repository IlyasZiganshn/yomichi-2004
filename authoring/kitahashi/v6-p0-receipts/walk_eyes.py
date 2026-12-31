"""Sample actual ordinary runtime static collision/walkable region at .25 m,
flood both real starts using axis moves; eye witness at .5m grid plus all action
and authored room capture sites reachable from it. A separate diagnostic, not gameplay."""
from pathlib import Path
import argparse,json,collections,math,struct,numpy as np
from scipy.ndimage import label
P=argparse.ArgumentParser();P.add_argument('world',type=Path);P.add_argument('out',type=Path);a=P.parse_args();w=json.load(open(a.world))
step=.25;R=.21;bounds=w['district']['bounds'];x=np.arange(math.floor(bounds[0]-.5),math.ceil(bounds[2]+.5)+step,step);z=np.arange(math.floor(bounds[1]-.5),math.ceil(bounds[3]+.5)+step,step);X,Z=np.meshgrid(x,z,indexing='ij');ok=(X>=-16)&(X<=16)&(Z>=-44)&(Z<=25.75)
for s,t in zip(w['walkLoop'],w['walkLoop'][1:]):
 A,B=s;C,D=t;dx=C-A;dz=D-B;tt=np.clip(((X-A)*dx+(Z-B)*dz)/(dx*dx+dz*dz),0,1);ok|=(X-A-tt*dx)**2+(Z-B-tt*dz)**2<3.65**2
for A,B,r in w['extraWalk']:ok|=(X-A)**2+(Z-B)**2<r*r
for A,B,W,D,H,Y,*_ in w['solids']:
 if Y<1.6 and H>.24:ok&=~((abs(X-A)<W/2+R)&(abs(Z-B)<D/2+R))
# 4-neighbour flood, no diagonals through a corner. Crossing in idle phase.
lab,n=label(ok);starts=[(10.6,23.95),(-.28,14.15)];ids=[int(lab[np.argmin(abs(x-A)),np.argmin(abs(z-B))])for A,B in starts];assert all(ids)
live=np.isin(lab,ids);grid=live.copy();grid[1::2,:]=False;grid[:,1::2]=False
pos=np.c_[X[grid],Z[grid]];extras=[]
for q in w.get('captureSites',[]):
 A,Y,B=q['position'];i=np.argmin(abs(x-A));j=np.argmin(abs(z-B))
 if live[i,j]:extras.append((float(X[i,j]),float(Z[i,j])))
# add actual closest reachable point to each E position within interaction reach.
for q in w['actions']:
 A,Y,B=q['pos'];d2=(X-A)**2+(Z-B)**2;d2[~live]=1e99;i,j=np.unravel_index(d2.argmin(),d2.shape)
 if d2[i,j]<(q.get('range')or 1.7)**2:extras.append((float(X[i,j]),float(Z[i,j])))
pos=np.unique(np.concatenate([pos,np.array(extras).reshape(-1,2)]),axis=0);eyes=np.concatenate([np.c_[pos[:,0],np.full(len(pos),y),pos[:,1]]for y in [1.605,1.04]]).astype('<f4')
a.out.parent.mkdir(parents=True,exist_ok=True);eyes.tofile(a.out)
# A world box can prove no player eye inside for continuous standing/crouched
# if its whole horizontal footprint is protected by an actual collision solid.
ss=np.asarray([q[:6]for q in w['solids']if q[5]<1.6 and q[4]>.24],'<f4');ss.tofile(a.out.with_suffix('.solids.bin'))
rep={'scope':'Actual static collision from ordinary main.js on crossing idle; 4-neighbour .25m flood, .50m eyes standing and crouched, nearest actual captures/actions. Finite samples/visual triage only; not physical browser gameplay or continuum proof.','grid':step,'connectedCells':int(live.sum()),'walkableCells':int(ok.sum()),'eyePoints':len(eyes),'spawnConnected':ids[0]==ids[1],'startComponents':ids,'eyeHeights':[1.605,1.04],'solids':len(ss)}
a.out.with_suffix('.json').write_text(json.dumps(rep,indent=2));print(rep)
