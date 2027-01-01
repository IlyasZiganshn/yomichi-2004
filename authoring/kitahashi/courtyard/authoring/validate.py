"""Fail-fast source, URI, geometry and regular player-envelope checks; no GPU/teleport."""
from pathlib import Path
import json,hashlib,struct,math,sys
import numpy as np
from glbutil import readglb,av
def verify(repo,pack,out,verify_hash=False):
 L=json.loads((repo/'imports/placements.json').read_text());W=json.loads((repo/'world.json').read_text());D=json.loads((pack/'courtyard.json').read_text());read=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 im={m['id']:m for m in L['models']};new={m['id']:m for m in D['models']};assert len(new)==len(D['models']);assert all(i['model']in im for i in D['instances']);s=[q for q in W['solids']if q[4]>.24 and q[5]<1.60];metrics={};sha={};instances={}
 def model(id):
  f=repo/'imports'/im[id]['url'];j,b=readglb(f);assert not any(i.get('uri')for i in j.get('images',[]));k=0
  for mesh in j['meshes']:
   for pr in mesh['primitives']:
    t=av(j,b,pr['indices']).reshape(-1,3);p=av(j,b,pr['attributes']['POSITION']);assert np.isfinite(p).all() and t.max()<len(p);k+=len(t)
  return k
 for i,m in new.items():
  f=pack/'assets'/m['url'];sha[m['url']]=read(f);assert read(repo/'imports'/m['url'])==read(f);metrics[i]=model(i)
 for i in D['instances']:
  id=i['model'];instances[id]=1+instances.get(id,0)
  if id not in metrics:metrics[id]=model(id)
 # Test circle-expanded obstacles at 2cm sample spacing over ALL contiguous legs, not one point/leg.
 route=np.asarray(D['route']);d=[];best=(99,None);bad=[];newnav=0;wp=np.array(W.get('extraWalk',[]));samples=[]
 for i,(a,b)in enumerate(zip(route,route[1:])):
  L0=np.linalg.norm(b-a)
  for t in np.arange(math.ceil(L0/.02))/math.ceil(L0/.02):
   x,z=a+(b-a)*t;samples.append([x,z])
   if x<-16 or x>16 or z<-44 or z>25.75:
    ok=np.any(np.hypot(wp[:,0]-x,wp[:,1]-z)<wp[:,2])
    for (ax,az),(bx,bz)in zip(W['walkLoop'],W['walkLoop'][1:]):
     dd=np.array([bx-ax,bz-az]);t=np.clip(np.dot([x-ax,z-az],dd)/(dd@dd),0,1);ok|=np.hypot(x-ax-t*dd[0],z-az-t*dd[1])<3.65
    if not ok:bad.append([i,x,z,'nav'])
    newnav+=bool(np.any(np.hypot(wp[:,0]-x,wp[:,1]-z)<wp[:,2]))
   for X,Z,dx,dz,hi,lo,name in s:
    d1=abs(x-X)-dx/2;d2=abs(z-Z)-dz/2;margin=max(d1,d2)
    if margin<best[0]:best=(margin,name)
    if margin<.21:bad.append([i,round(float(x),3),round(float(z),3),name])
 r={'newModels':len(new),'newPlacements':len(D['instances']),'relocations':len(D['moves']),'newSolidBodies':len(D['solids']),'newWalkRadii':len(D['extraWalk']),'newActions':len(D['actions']),'uniqueNewModelBytes':sum((pack/'assets'/m['url']).stat().st_size for m in new.values()),'allNewInstancesTris':sum(metrics[k]*v for k,v in instances.items()),'instanceCounts':instances,'trianglesPerModel':metrics,'routeSamples':len(samples),'outOfDefaultBoxOnExtendedNav':newnav,'minimumAxisCollisionClearanceM':round(best[0],4),'minimumClearanceAt':best[1],'playerRadiusM':.21,'violations':bad[:14],'assetSha256':sha};out.write_text(json.dumps(r,ensure_ascii=False,indent=2));print(str({k:v for k,v in r.items()if k not in ['instanceCounts','trianglesPerModel','assetSha256']}));assert not bad
if __name__=='__main__':verify(*map(Path,sys.argv[1:4]))
