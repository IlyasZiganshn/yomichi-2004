"""Offline source-ground/corridor audit. Not permission to enter any cell."""
import numpy as np, json, math
from pathlib import Path
exec(Path('south-r20/grade_junction3.py').read_text().split('def densify')[0])
r=json.load(open('south-r20/junction3-grade-receipt.json'));edges=json.load(open('r20-visual/edge-layout.json'))['roads'][:5]
# Source old roads and new link ribbons. For new ribbon, highest physical surface includes its actual triangulation.
new=[]
for name,q in r.items():
 g=np.array(q['surfaceGrid']);a,b,c,d=g[:-1,:-1],g[1:,:-1],g[1:,1:],g[:-1,1:]
 new.append(np.concatenate([np.stack([a,b,c],-2).reshape(-1,3,3),np.stack([a,c,d],-2).reshape(-1,3,3)]))
N=np.concatenate(new);np0=N[:,0];nu=N[:,1]-np0;nv=N[:,2]-np0;nd=nu[:,0]*nv[:,2]-nu[:,2]*nv[:,0];nmn=N.min(1);nmx=N.max(1)
def newheight(x,z):
 k=np.flatnonzero((abs(nd)>1e-8)&(nmn[:,0]<=x+1e-6)&(nmx[:,0]>=x-1e-6)&(nmn[:,2]<=z+1e-6)&(nmx[:,2]>=z-1e-6))
 d=np.array([x,z])-np0[k][:,[0,2]];u=(d[:,0]*nv[k,2]-d[:,1]*nv[k,0])/nd[k];v=(nu[k,0]*d[:,1]-nu[k,2]*d[:,0])/nd[k];m=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)
 if not m.any():return None
 return float(np.max(np0[k[m],1]+u[m]*nu[k[m],1]+v[m]*nv[k[m],1]))
def H(x,z):
 a,o=height(x,z);b=newheight(x,z)
 return (max(a,b),'new grade'if b>a else str(o))if a is not None and b is not None else (a,str(o))if a is not None else (b,'new grade')
def samples(pts):
 res=[pts[0]]
 for a,b in zip(pts,pts[1:]):
  a,b=np.array(a),np.array(b);m=max(1,math.ceil(np.linalg.norm(b-a)/.075));res.extend((a+(b-a)*i/m).tolist()for i in range(1,m+1))
 return np.array(res)
roads=[(q['name'],q['points'],q['width'])for q in edges]
# Native approach and joins between actual built road endpoints.
roads.extend([('old central boundary approach',[[.75,24.5],[.75,25.75],[0.,26.03]],2.5),('frontage lane merge',[[0,27.2],[0,28.85]],3.0),('west north old-neighborhood approach',[[-15,18],[-17,18]],2.72),('west south lane corner',[[-18.8,28.85],[-18.8,31]],3.15),('rear lane junction',[[-20.24,44.2],[-19.5,44.2]],3.15),('new market to old road',[[10.625,28.08],[10.50,28.85]],1.04),('new rear to existing south lane',[[10.625,28.925],[10.5,28.85]],1.6)])
roads.extend([(k,q['centerline'],0)for k,q in r.items()])
out=[]
for name,pts,wd in roads:
 S=samples(pts);z=[H(*q)for q in S];missing=[q.tolist()for q,v in zip(S,z)if v[0] is None];y=np.array([np.nan if x[0]is None else x[0]for x in z]);step=np.abs(np.diff(y));cl=[clearance(q)for q in S];out.append({'name':name,'points':len(S),'lengthM':float(np.linalg.norm(np.diff(S,axis=0),axis=1).sum()),'missingGround':missing,'minCenterClearanceM':float(min(cl)),'maxAdjacentHeightStepM':float(np.nanmax(step)) if len(step) else 0,'sourceHeightsList':[[float(x),float(y),None if v[0]is None else float(v[0])]for (x,y),v in zip(S,z)],'sourceOwners':dict(collections.Counter(v[1]for v in z))})
 print(name,len(missing),round(min(cl),3),round(float(np.nanmax(step)),4),z[0],z[-1])
Path('south-r20/route-connectivity.json').write_text(json.dumps({'scope':'source centerline geometric connectivity planning only, not nav or gameplay. Missing ground or center obstruction requires physical correction. Heights derive original visible substrate and actual Junction3 triangles. Open edges require modeled period Japanese property boundaries.','segments':out},indent=2))
