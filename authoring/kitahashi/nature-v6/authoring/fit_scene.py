"""Exact source triangle intersections and measured roots against actual frozen V5 or new raw V6. Uses only source geometry, all masked cards conservatively solid, no browser."""
from pathlib import Path
import json,sys,hashlib,subprocess,tempfile,itertools,struct,numpy as np,math,os,argparse,gzip,time
from scipy.spatial.transform import Rotation
P=Path(__file__).resolve().parents[1];ROOT=P.parent;cli=argparse.ArgumentParser();cli.add_argument('--raw',type=Path,default=ROOT/'v5-playable');cli.add_argument('--kit',type=Path,default=ROOT/'v5-source/authoring/kitahashi');cli.add_argument('--out',type=Path,default=P/'QA/fit.json');cli.add_argument('--subset',default='all');args=cli.parse_args();R=args.raw;K=args.kit
from geometry import *
manifest=json.loads((R/'imports/placements.json').read_text());world=json.loads((R/'world.json').read_text());M={a['id']:R/'imports'/a['url']for a in manifest['models']};ROWS=manifest['instances'];accepted=[];retired=set();cache={};radii={};F=np.dtype([('p','<f4',(3,3)),('id','<i4')]);dirtNames=['soil','garden ground','courtyard ground','far land','daylight backdrop terrain']
routes=[np.array(json.loads((K/'courtyard/courtyard.json').read_text())['route']),np.array(world['walkLoop']),np.array([[0,25.],[0,-39.1]]),np.array([[8,23.95],[65,23.95]])]
names=json.loads((K/'manifests/names.json').read_text());ids=np.frombuffer(gzip.decompress((K/'manifests/ids.u16.gz').read_bytes()),'<u2');dt=np.dtype([('p','<f4',3),('n','i1',3),('f','i1'),('uv','<f4',2),('c','u1',3),('m','u1')]);raw=np.frombuffer(gzip.decompress((R/'scene.bin.gz').read_bytes()),dt).reshape(-1,3);assert len(ids)==len(raw);flags=raw['f'][:,0];v=raw['p'];N=v[flags>=0];NI=ids[flags>=0];Gsel=(N.min(1)[:,1]<.28)&(N.max(1)[:,1]>-.45);ground=N[Gsel];gid=NI[Gsel];aa=ground[:,0];BB=ground[:,1]-aa;CC=ground[:,2]-aa;delta=BB[:,0]*CC[:,2]-BB[:,2]*CC[:,0];inv=1/np.where(abs(delta)>1e-10,delta,np.nan);GL=ground.min(1);GH=ground.max(1)
def native_floor(x,z):
 sel=(GL[:,0]<=x)&(GH[:,0]>=x)&(GL[:,2]<=z)&(GH[:,2]>=z);ix=np.flatnonzero(sel);a=aa[ix];b=BB[ix];c=CC[ix];X=x-a[:,0];Z=z-a[:,2];s=(X*c[:,2]-Z*c[:,0])*inv[ix];r=(b[:,0]*Z-b[:,2]*X)*inv[ix];h=a[:,1]+s*b[:,1]+r*c[:,1];ok=(s>=0)&(r>=0)&(s+r<=1)&(h<.28)&(h>-.45);return sorted([(float(Y),names[k])for Y,k in zip(h[ok],gid[ix[ok]])],reverse=True)[:3]
dirt=np.array([any(k in q.lower()for k in dirtNames)for q in names]);N=N[~(dirt[NI]&(N.max(1)[:,1]<.28))];NL=N.min(1);NH=N.max(1)
def meshpath(n):
 return P/'source'/(n.replace('nature-v6-','')+'-raw.glb')if n.startswith('nature-v6-') else M[n]
def g(n):
 if n not in cache:
  if len(cache)>=40:cache.pop(next(iter(cache)))
  cache[n]=readmesh(meshpath(n),K)
 return cache[n]
def worldmesh(n,o):return transform(g(n),o,K)
def rad(n):
 if n in radii:return radii[n]
 f=meshpath(n);data=f.read_bytes()if not f.name.endswith('.gz')else gzip.decompress(f.read_bytes());l=struct.unpack_from('<I',data,12)[0];j=json.loads(data[20:20+l]);_,mat=loadkit(K);r=0.
 def scan(i,Mm):
  nonlocal r
  b=j['nodes'][i];T=Mm@mat(b)
  if 'mesh'in b:
   for p in j['meshes'][b['mesh']]['primitives']:
    u=j['accessors'][p['attributes']['POSITION']];corners=np.array(list(itertools.product(*zip(u['min'],u['max']))));q=corners@T[:3,:3].T+T[:3,3];r=max(r,np.linalg.norm(q,axis=1).max())
  for c in b.get('children',[]):scan(c,T)
 for i in j['scenes'][j.get('scene',0)]['nodes']:scan(i,np.eye(4))
 radii[n]=r;return r
def leaf(n):return any(k in n.lower()for k in ['leaf','leaves','foliage','frond','needle'])
def layer(t,k):
 v=np.zeros(len(t),F);v['p']=t;v['id']=k;return v
def inarea(t,c,margin):
 mn=t.min(1);mx=t.max(1);h=(mx[:,0]>=c[0]-margin)&(mn[:,0]<=c[0]+margin)&(mx[:,2]>=c[2]-margin)&(mn[:,2]<=c[2]+margin);return t[h]
soilGeoms=[]
for o in ROWS:
 if o['model']=='garden-ground':
  for t,n in worldmesh(o['model'],o):soilGeoms.append((t,'Imported '+n,t.min((0,1)),t.max((0,1)),None))
 elif o['model']=='nature-earth-bed':
  pp=np.concatenate([t for t,n in worldmesh(o['model'],o)]);soilGeoms.append((pp,'Imported earth bed',pp.min((0,1)),pp.max((0,1)),o['position'][1]))
potfloor=[]
def floor(x,z,pot=False):
 h=native_floor(x,z)
 for t,n,a,b,y in soilGeoms:
  if a[0]<=x<=b[0]and a[2]<=z<=b[2]:
   Y=highest(t,x,z)
   if Y is not None:h.append((Y,('Imported tree well soil' if Y<y+.036 else'Imported granite tree well curb')if y is not None else n))
 if pot:
  for t,n,a,b in potfloor:
   if a[0]<=x<=b[0] and a[2]<=z<=b[2]:
    Y=highest(t,x,z)
    if Y is not None:h.append((Y,n))
 return max(h)if h else(None,'no floor')
def imported_pot_support(old):
 c=np.array(old['position']);out=[]
 for o in ROWS:
  n=o['model'];x,y,z=o['position']
  if n.startswith('nature-') or n.startswith('garden-') or n.startswith('ky-') or n.startswith('actor-'):continue
  rr=rad(n)*float(np.max(o.get('scale',1)))
  if abs(x-c[0])>1.5+rr or abs(z-c[2])>1.5+rr:continue
  # Only actual architecture shells and hardscape, never furniture, counters, or street vehicles.
  if not(any(k in n for k in ['arch','house','aki-','shop','dojo','merchant','kitahashi','pavement','courtyard','homes'])):continue
  for t,k in worldmesh(n,o):
   t=inarea(t,c,1.7);edge=t[:,1]-t[:,0];u=t[:,2]-t[:,0];normal=np.cross(edge,u);nr=np.maximum(np.linalg.norm(normal,axis=1),1e-20);ok=(np.abs(normal[:,1])/nr>.94)&(t[:,:,1].min(1)>-.28)&(t[:,:,1].max(1)<.28);t=t[ok]
   if len(t):out.append((t,'Imported architecture floor '+n+' '+k,t.min((0,1)),t.max((0,1))))
 return out
def support(n,pot):
 n=n.lower()
 if pot:return any(x in n for x in ['concrete','pavement','walkable','stone','ground','apron','floor','step','veranda','cement','courtyard','gravel','flagstone','fine earth','soil'])and not any(x in n for x in ['drain','gutter','door','stair riser','wall','roof'])
 return any(k in n for k in ['soil','fine earth','courtyard ground'])and not any(k in n for k in ['gravel','concrete','walkable','curb'])
def point_seg(p,a,b):
 d=b-a;u=np.clip(((p-a)*d).sum(1)/np.dot(d,d),0,1);return np.linalg.norm(p-a-u[:,None]*d,axis=1)
def clearance(t,high,low):
 sel=(t[:,:,1].max(1)>low)&(t[:,:,1].min(1)<high);t=t[sel];v=t.reshape(-1,3);Q=np.concatenate([v[(v[:,1]>=low)&(v[:,1]<=high)],cut(t,low),cut(t,high)])[:,[0,2]];
 return min(float(point_seg(Q,a,b).min())for route in routes for a,b in zip(route,route[1:])) if len(Q)else 99.
def env(old,area,pot=False):
 c=np.array(old['position']);m=(NH[:,0]>=c[0]-area)&(NL[:,0]<=c[0]+area)&(NH[:,2]>=c[2]-area)&(NL[:,2]<=c[2]+area)&(NH[:,1]>-.40);v=N[m]
 # For pots the horizontal support plane is intentional contact only, not forbidden actual vertical edges.
 if pot:
  same=(v.max(1)[:,1]<.28)&(np.ptp(v[:,:,1],axis=1)<.008);v=v[~same]
 A=[layer(v,0)];key=old['landmark']
 for o in ROWS:
  if o.get('landmark')==key or o.get('landmark')in retired:continue
  n=o['model'];x,y,z=o['position'];m=rad(n)*float(np.max(o.get('scale',1)))
  if abs(x-c[0])>area+m or abs(z-c[2])>area+m:continue
  for t,k in worldmesh(n,o):
   if n=='garden-ground'and('Deposited soil'in k or pot and 'Walkable'in k):continue
   if n=='nature-earth-bed':t=t[t.max(1)[:,1]>o['position'][1]+.036]
   q=inarea(t,c,area)
   if len(q):A.append(layer(q,int(n.startswith('aki-')or n.startswith('arch-'))))
 for r in accepted:
  o=r['new']
  if o.get('landmark')==key:continue
  for t,k in worldmesh(o['model'],o):
   q=inarea(t,c,area)
   if len(q):A.append(layer(q,1))
 return np.concatenate(A)
def addreq(label,nm,style,area=1.6,k=0):return dict(label=label,nm=nm,style=style,area=area)
spec=[addreq('Aki south house trained black pine','kuro-matsu-authentic','pine',9),addreq('Kosen workshop | low pruned green momiji','open-green-beech','beech',8),addreq('Potted hosta beside western garden','terracotta-pothos','pot',2.8)]
fern=['fern-spreading','fern-little','fern-raised','fern-compact']
for i,n in enumerate([0,1,6,7,12,13]):spec.append(addreq('Garden understory '+str(n),fern[i%4],'fern'))
for i,n in enumerate([0,3,4,5,7,8,9,10,11,70,72,73,74]):spec.append(addreq('Kosen yatsude shade plant '+str(n),fern[(i+1)%4],'fern'))
for i,n in enumerate([1,5]):spec.append(addreq('Orchard planted border '+str(n),fern[(i+2)%4],'fern'))
for i,n in enumerate([1,5]):spec.append(addreq('Dojo planted border '+str(n),fern[i%4],'fern'))
spec.append(addreq('Shop side planted border 1','fern-raised','fern'))
for i,n in enumerate([3,9,15]):spec.append(addreq('Garden understory '+str(n),'understory-upright'if i%2 else'understory-lanceolate','shrub'))
for i,n in enumerate([0,1,2,3,4,5,6,7,8]):spec.append(addreq('Kosen low aoki boundary group '+str(n),'understory-upright'if i%2 else'understory-lanceolate','shrub'))
for i,n in enumerate(['Aug04 W1 aoki 1','Aug04 W1 aoki 2']):spec.append(addreq(n,'understory-upright'if i else'understory-lanceolate','shrub',4.5))
if args.subset!='all':spec=[s for s in spec if s['style']in args.subset.split(',')]
fail=[];start=time.monotonic()
def save(i):
 args.out.write_text(json.dumps(dict(verifiedAgainst={'placementsSHA256':hashlib.sha256((R/'imports/placements.json').read_bytes()).hexdigest(),'worldSHA256':hashlib.sha256((R/'world.json').read_bytes()).hexdigest(),'sceneSHA256':hashlib.sha256((R/'scene.bin.gz').read_bytes()).hexdigest()},rows=accepted,rejected=fail,current=i,requests=len(spec),seconds=round(time.monotonic()-start,3)),indent=2))
if __name__=='__main__':
 with tempfile.TemporaryDirectory(prefix='yomichi-v6-fit-')as tmp:
  T=Path(tmp);exe=T/'contact';subprocess.run(['g++','-std=c++17','-O3','-w',str(P/'authoring/contact.cpp'),'-o',str(exe)],check=True)
  for k,q in enumerate(spec):
   label,nm,style=q['label'],q['nm'],q['style'];L=[o for o in ROWS if o.get('landmark')==label];assert len(L)==1,(label,L);old=L[0];ox,oy,oz=old['position'];
   if style=='pot'and any(r['style']=='pot'for r in accepted):
    fail.append(dict(label=label,reason='Only one near-view authentic pot allowed to protect GPU budget'));save(k+1);continue
   if style=='pot':potfloor=imported_pot_support(old)
   model='nature-v6-'+nm;tree=style in ['pine','beech'];pot=style=='pot';geom=g(model);body=np.concatenate([t for t,n in geom]);wood=np.concatenate([t for t,n in geom if not leaf(n)]) if tree or pot else body;h=wood[:,:,1].min();root=np.unique(np.round(wood[wood[:,:,1]<h+(.015 if tree else .010)],5),axis=0);a=np.concatenate([layer(t,int(leaf(n)))for t,n in geom]);B=env(old,q['area'],pot);fn=T/'scene.bin'
   with fn.open('wb')as f:f.write(struct.pack('<ii',len(B),len(a)));B.tofile(f);a.tofile(f)
   z=subprocess.Popen([str(exe),str(fn),*map(str,old['position'])],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
   if style=='pine':
    xy=[(x,v)for x in [13.65,13.95,14.25,14.55,14.85,15.15,15.45,15.75,16.05]for v in np.arange(29.25,32.9,.31)];scales=[1.16,1.05,1.28,.96,.88];rot=range(0,360,30)
   elif style=='beech':
    # The east planted apron lies south of metalworks work court; do not occupy the active yard or railway.
    xy=[(x,v)for x in np.arange(4.55,5.9,.20)for v in np.arange(-31.60,-30.28,.22)];scales=[.78,.84,.71,.90,.66];rot=range(0,360,30)
   elif pot:
    xy=[(x,z)for x in np.arange(-3.50,-2.87,.14)for z in np.arange(-8.82,-7.68,.19)];scales=[.69,.63,.76,.57];rot=range(0,360,45)
   elif label.startswith('Aug04'):
    xy=[(x,z)for x in np.arange(-3.92,-2.82,.18)for z in np.arange(6.4,9.2,.30)];scales=[.80,.68,.92,.57];rot=range(0,360,60)
   else:
    dd=([0,.12,-.12,.24,-.24,.36,-.36,.48,-.48,.60,-.60] if label.startswith('Aug04')else[0,.10,-.10,.19,-.19]) if not pot else [0,.08,-.08,.16,-.16,.26,-.26,.38,-.38]
    xy=[(ox+x,oz+z)for x,z in itertools.product(dd,dd)];scales=([.83,.74,.92,.68,.60]if pot else [.88,.76,.95,.65]if nm in ['fern-little','fern-compact']else [.72,.65,.84,.56,.48]if style=='fern'else [.77,.67,.86,.59]);rot=range(0,360,60)
   opts=sorted(itertools.product(xy,scales,rot),key=lambda v:math.hypot(v[0][0]-ox,v[0][1]-oz)*.50+abs(v[1]-scales[0])*.84+.00035*min(v[2],360-v[2]));good=None;attempt=0;basefits=0;routefails=0
   for (X,Z),sc,yaw in opts:
    YAW=np.deg2rad(yaw) if tree else old.get('yaw',0)+np.deg2rad(yaw);RR=Rotation.from_rotvec([0,YAW,0]).as_matrix();u=root*sc@RR.T
    if not support(floor(X,Z,pot)[1],pot):continue
    if pot:
     rr=u[:,[0,2]];j=np.unique(np.r_[np.argmin(rr,axis=0),np.argmax(rr,axis=0),len(rr)//2]);
     if any(not support(floor(rr[i,0]+X,rr[i,1]+Z,True)[1],True) for i in j):continue
    s=[floor(x+X,z+Z,pot)for x,z in u[:,[0,2]]]; 
    if any(v is None or not support(n,pot)for v,n in s):continue
    yy=np.array([v for v,n in s])-u[:,1];dep=.005 if pot else .018 if tree else .009;Y=yy.min()-dep
    if yy.max()-yy.min()>(.065 if tree else .018 if pot else .035):continue
    basefits+=1;attempt+=1
    def exact(mode):
     z.stdin.write(' '.join(map(str,[YAW,0,sc,sc,sc,X-ox,Z-oz,Y-oy,mode]))+'\n');z.stdin.flush();return list(map(int,z.stdout.readline().split()))
    sta=exact(2)
    if any(sta[:2]):continue
    tw=body*sc@RR.T+[X,Y,Z];c=clearance(tw,1.92 if tree else .72,.12 if tree else .04)
    if c<(.86 if tree else .41 if pot else .31):routefails+=1;continue
    ans=exact(1)
    if any(ans[:2]):continue
    new=dict(model=model,position=[round(float(X),6),round(float(Y),6),round(float(Z),6)],yaw=round(float(YAW),10),scale=float(sc),landmark=label);good=dict(old=old,new=new,style=style,sourceTriangles=len(a),nearbyActualStaticFaceCount=len(B),barkAndFoliagePairs=ans[:2],rootSurveyPoints=len(root),rootSupportedBy=sorted(set(n for v,n in s)),rootGapM=[round(float(Y-yy.max()),6),round(float(Y-yy.min()),6)],conservativeLowProjectionDistToNormalRoutesM=round(c,6),optionsTested=attempt,sourceRetained=True);break
   z.stdin.close();z.wait()
   if good:accepted.append(good);retired.add(label);print('PASS',label,nm,good['new']['position'],good['new']['scale'],good['conservativeLowProjectionDistToNormalRoutesM'],flush=True)
   else:fail.append(dict(label=label,requestedModel=nm,style=style,rootChoicesPassing=basefits,fullContactCandidates=attempt,pathRejected=routefails));print('REJECT',label,basefits,attempt,routefails,flush=True)
   save(k+1)
