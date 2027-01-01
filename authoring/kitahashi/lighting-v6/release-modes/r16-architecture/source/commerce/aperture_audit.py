from detail_inspect import readglb,tridata
import gzip,json,struct
from pathlib import Path
import numpy as np
from collections import Counter
j0,b0=readglb('store')
b=gzip.decompress(Path('out/store.glb.gz').read_bytes());ln=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+ln]);b=b[28+ln:]
def hit_wall(j,b,axis,coords,lo,hi):
 out=[];axes=[i for i in range(3) if i!=axis];h=np.array(coords,float)
 for pi,p in enumerate(j['meshes'][0]['primitives']):
  mat=j['materials'][p['material']]['name']
  if mat not in ['Side lime stucco','Interior warm plaster']:continue
  v,ind,t,n,ar=tridata(j,b,p);uv=t[:,:,axes];mask=np.all((uv.min(1)<=h)&(uv.max(1)>=h),axis=1);uv=uv[mask];tt=t[mask];nn=n[mask]
  if len(uv)==0:continue
  u=uv[:,1]-uv[:,0];vv=uv[:,2]-uv[:,0];r=h-uv[:,0];D=u[:,0]*vv[:,1]-u[:,1]*vv[:,0];s=np.abs(D)>1e-9;u=u[s];vv=vv[s];r=r[s];tt=tt[s];D=D[s]
  a=(r[:,0]*vv[:,1]-r[:,1]*vv[:,0])/D;c=(u[:,0]*r[:,1]-u[:,1]*r[:,0])/D;hit=(a>=-1e-6)&(c>=-1e-6)&(a+c<=1+1e-6);z=tt[:,0,axis]+a*(tt[:,1,axis]-tt[:,0,axis])+c*(tt[:,2,axis]-tt[:,0,axis])
  for zi in z[hit]:
   if lo<=zi<=hi:out.append((float(zi),mat))
 return out
holes=[('leftUpper',0,-2.031,-1.8301,(-4.96,-3.55,4.03,5.18)),('rightUpper',0,1.489,1.721,(-5.33,-4.04,3.93,5.08)),('rearUpper',2,-6.941,-6.721,(-.98,.65,3.96,5.07))]
reports={}
for name,axis,lo,hi,(h0,h1,y0,y1) in holes:
 b_hits=[];a_hits=[];coords=[]
 for h in np.linspace(h0+.09,h1-.09,5):
  for y in np.linspace(y0+.09,y1-.09,5):
   co=[y,h] if axis==0 else [h,y];q0=hit_wall(j0,b0,axis,co,lo,hi);q1=hit_wall(j,b,axis,co,lo,hi);b_hits.append(len(q0));a_hits.append(len(q1));coords.append(co)
 reports[name]={'rays':len(coords),'oldOpaqueWallHits':b_hits,'newOpaqueWallHits':a_hits,'zeroNewWallHits':all(k==0 for k in a_hits),'beforeAllBlocked':all(k>0 for k in b_hits)}
 print(name,reports[name]['beforeAllBlocked'],reports[name]['zeroNewWallHits'],Counter(b_hits),Counter(a_hits))
assert all(x['zeroNewWallHits'] and x['beforeAllBlocked'] for x in reports.values())
Path('out/aperture-audit.json').write_text(json.dumps(reports,indent=2)+'\n')
