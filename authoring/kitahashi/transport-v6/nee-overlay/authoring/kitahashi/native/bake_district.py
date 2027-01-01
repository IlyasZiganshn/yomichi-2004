"""Reproducible neighborhood transport bake, fed precisely the delivered district.
python bake_district.py path/to/dist path/to/output; defaults to 64 spp, 64x32 HDR.
Ship ONLY irradiance.json/reflections.json/reflections.bin.gz. Verification info
in capture-report.json. The intermediate BVH/material data are not game payloads.
"""
from pathlib import Path
import subprocess,math,sys,os,json,numpy as np,gzip,hashlib,struct,time
from pack_mixed import run
from geometry_lock import optical_lock
D=Path(__file__).resolve().parent;ROOT=D.parents[2]
def stage_points(world):
 sols=world['solids'];out=[];tags=[];relocated=0
 def blockers(x,y,z):return [s for s in sols if abs(x-s[0])<s[2]*.5+.16 and abs(z-s[1])<s[3]*.5+.16 and s[5]-.03<y<s[5]+s[4]+.04]
 def add(x,y,z,tag,preferZ=0):
  nonlocal relocated
  if blockers(x,y,z):
   # Move out of colliders, never to the back side of a wall simply because it
   # is nearer. Nominal façade sites move toward the walkable street first.
   dirs=[(0,preferZ),(1,0),(-1,0),(0,-preferZ)] if preferZ else [(1,0),(-1,0),(0,1),(0,-1)];
   pts=[(x+dx*r,z+dz*r)for r in np.arange(.22,4.6,.22)for dx,dz in dirs if dx or dz];hit=next(((a,b)for a,b in pts if not blockers(a,y,b)),None)
   if hit is None:return
   x,z=hit;relocated+=1
  q=[round(x,3),round(y,3),round(z,3)];
  if q not in out:out.append(q);tags.append(tag)
 for x in [-5,3,10,13,16,20,24,28,32,36,40,44,48,52,56,60,63]:
  for z in [21.25,24.1,26.7]:add(x,1.48,z,'south walk' if z>26 else 'north walk' if z<22 else 'shopping street',1 if z<24 else -1)
  if x in [13,16,24,32,40,48,56,63]:add(x,4.14,24.1,'arcade/upper storefront')
 for x in [17,22,28,33,39,45,51,57,63]:
  for z in [18.65,29.55]:add(x,1.63,z,'north frontage' if z<24 else 'south frontage',1 if z<24 else -1)
 # Explicit accessible interiors, slots on either side of the facades and the
 # original district's house/garden/rail loop at the same August solar position.
 for x,z,tag in [(4.5,8.3,'photo facade'),(6.6,6.8,'photo atelier'),(-4.3,-1.6,'ramen entrance'),(-7.7,-2.6,'ramen counter'),(4.7,-6.7,'laundry door'),(7.6,-7.2,'laundry counter'),(-2.1,-65.3,'fruit shop'),(-16.,-61.8,'bike workshop'),(7.4,-34.1,'woodworking'),(-9.8,-65.6,'market garden'),(-10,-59.2,'north walk'),(-6,-39.4,'garden walk'),(-12.8,-52.6,'north lane'),(7.5,-56.7,'residential garden'),(-7.4,-45.9,'north lane west')]:add(x,1.58,z,tag)
 for z in [18,14.1,10,5.2,1.4,-3,-7.2,-13,-18.5,-24,-31.9,-39.6,-45,-50.8,-55.1,-61.2]:
  for x in [-1.7,1.5]:add(x,1.45,z,'Aki public street')
  if z in [14.1,-7.2,-31.9,-50.8]:add(0,4.5,z,'Aki upper storey')
 for a in world['actions']:
  p=a.get('pos',[]);fr=a.get('front',[])
  if len(p)==3 and len(fr)==3:add(p[0]+fr[0]*.48,1.57,p[2]+fr[2]*.48,'interaction: '+a.get('placeId',a.get('action','')))
 # Add sites in real accessible interiors packaged by the architecture pass.
 for spec in world.get('captureSites',[]):add(*spec['position'],spec.get('label','interior'))
 assert len(out)<=252 and all(not blockers(*q)for q in out);return out,tags,relocated

def rescue_probe_sites(out,world,pts,tags):
 # Collider hulls are deliberately not exact artwork geometry. Verify every site
 # against the actual triangle BVH + glTF alpha and transparencies. Keep genuine
 # room darkness; for nominal exterior sites reject points accidentally hidden in
 # wall thickness, shop awnings or unenterable back-side building meshes.
 groups=[];allpts=[];s=world['solids']
 def allowed(x,y,z):return not any(abs(x-q[0])<q[2]*.5+.14 and abs(z-q[1])<q[3]*.5+.14 and q[5]-.02<y<q[5]+q[4]+.03 for q in s)
 for (x,y,z),tag in zip(pts,tags):
  summer=tag in ['south walk','north walk','shopping street','arcade/upper storefront','north frontage','south frontage'];outdoor=summer or tag in ['Aki public street','Aki upper storey','north walk','garden walk','north lane west','north lane','residential garden','market garden']
  dirs=[(0,1 if z<24 else -1),(-1,0),(1,0),(0,-1 if z<24 else 1)] if summer else [(1 if x<0 else -1,0),(0,-1),(0,1),(-1 if x<0 else 1,0)]
  probes=[(x,y,z)];
  for r in [.28,.55,1.,1.6,2.2,3.05,4.1]:
   if not outdoor and r>1:break
   for a,b in dirs:
    xx,zz=round(x+r*a,3),round(z+r*b,3)
    if allowed(xx,y,zz):probes.append((xx,y,zz))
  groups.append((len(allpts),len(probes),outdoor));allpts.extend(probes)
 (out/'site-trials.txt').write_text(''.join(' '.join(map(str,p))+'\n'for p in allpts));subprocess.run(list(map(str,[out/'district-probes','--scout',out/'mixed.f32',out,out/'capture-sky.bin',out/'site-trials.txt',out/'site-trials-result.txt'])),check=True);res=np.loadtxt(out/'site-trials-result.txt').reshape(-1,3);assert len(res)==len(allpts);new=[];changes=[]
 for j,(b,n,outdoor) in enumerate(groups):
  trial=res[b:b+n]; med,near,day=trial.T;ok=(med>.40)&(near<.28)
  if outdoor:ok&=(med>1.0)&(day>.018)
  if ok.any():k=int(np.flatnonzero(ok)[0]);
  else:k=int(np.argmax(np.minimum(med,1.5)*.33+np.minimum(day,.08)*4*(1 if outdoor else 0)-near-np.arange(n)*.001))
  new.append(list(allpts[b+k]));
  if k:changes.append({'from':pts[j],'to':new[-1],'type':tags[j],'before':trial[0].tolist(),'after':trial[k].tolist()})
 (out/'site-rescue.json').write_text(json.dumps(changes,ensure_ascii=False,indent=1));return new,len(changes)

def finish(O,pts,tags,relo,W,H,SPP,info,times,skyhash):
 A=np.fromfile(O/'radiance.f32',dtype='<f4').reshape(len(pts),H,W,4);assert np.isfinite(A).all() and A.min()>=0 and A.max()<65504;Y,X=np.indices((H,W));lat=((Y+.5)/H-.5)*np.pi;phi=((X+.5)/W-.5)*2*np.pi;dx,dy,dz=np.cos(lat)*np.cos(phi),np.sin(lat),np.cos(lat)*np.sin(phi);om=2*np.pi/W*(np.sin(((Y+1)/H-.5)*np.pi)-np.sin((Y/H-.5)*np.pi));basis=np.stack([np.full_like(dx,.2820947918),.4886025119*dy,.4886025119*dz,.4886025119*dx,1.092548431*dx*dy,1.092548431*dy*dz,.3153915653*(3*dz*dz-1),1.092548431*dx*dz,.5462742153*(dx*dx-dy*dy)],-1).reshape(-1,9)*om.reshape(-1,1)*np.array([1]+[2/3]*3+[1/4]*5);assert abs(om.sum()-4*np.pi)<1e-7;sh=np.einsum('ij,nic->njc',basis,A[:,:,:,:3].reshape(len(pts),-1,3)).reshape(len(pts),27);meta={'version':2,'positions':pts,'sh9':sh.round(6).tolist(),'technique':'4-bounce mixed native + glTF2 radiance transport projected to Lambert SH9; direct solar disk separate','samplesPerProbe':W*H*SPP,'inputDigest':info['inputDigest']};(O/'irradiance.json').write_text(json.dumps(meta,separators=(',',':')));(O/'reflections.json').write_text(json.dumps({'version':2,'positions':pts,'width':W,'height':H,'bin':'reflections.bin.gz','encoding':'rgba16f-linear-depth-m','raySamplesPerTexel':SPP,'clipRange':400,'inputDigest':info['inputDigest']},separators=(',',':')));b=A.astype('<f2').tobytes();(O/'reflections.bin.gz').write_bytes(gzip.compress(b,compresslevel=6,mtime=0));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 # Reconstruct Lambert radiance on six cardinal normals per site and independently
 # integrate the same raw HDR field. Two-sided walls are allowed to differ: no
 # grey constant is injected into any room. Max raw/SH difference is reported.
 alln=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]]);qu=np.stack([dx,dy,dz],-1);direct=np.einsum('myx,nyxc->nmc',np.maximum(0,np.einsum('mi,yxi->myx',alln,qu))*om/np.pi,A[:,:,:,:3]);a,c,e=alln.T;b6=np.stack([np.ones(6)*.2820947918,.4886025119*c,.4886025119*e,.4886025119*a,1.092548431*a*c,1.092548431*c*e,.3153915653*(3*e*e-1),1.092548431*a*e,.5462742153*(a*a-c*c)],-1);approx=np.einsum('mj,njc->nmc',b6,sh.reshape(-1,9,3));errors=np.abs(approx-direct);D=A[:,:,:,3];lum=A[:,:,:,:3]@np.array([.2126,.7152,.0722]);data=[]
 for i,(p,tag) in enumerate(zip(pts,tags)):data.append({'pos':p,'label':tag,'upIrradianceRGB':direct[i,2].round(4).tolist(),'visibleSky':round(float(np.sum((D[i]>399)*om)/(4*np.pi)),4),'medianHitRange':round(float(np.median(D[i])),3)})
 rpt={'method':'Full BVH: local raw inputs, true glTF geometry, vertex colours/normal, image maps at 256px max, four BSDF events, source-matched angular daylight LUT, sunlight separate. Static scene, not moving train/rider.','geometryDigest':info['inputDigest'],'measuredRoad':info.get('measuredRoad'),'lightingProfile':info.get('lightingProfile'),'emissiveOverrideAudit':info.get('emissiveOverrideAudit',[]),'canonicalGeometry':json.loads((O/'optical-lock.json').read_text())['canonicalGeometry'] if (O/'optical-lock.json').exists() else None,'skyHash':skyhash,'triangles':info['triangles'],'models':info['models'],'instances':info['instances'],'materials':info['materials'],'imageMaps':info['maps'],'positions':len(pts),'relocatedFromSolids':relo,'sitesAdjustedBVH':info.get('sitesAdjustedBVH',0),'resolution':[W,H],'samples':SPP,'primaryPaths':len(pts)*W*H*SPP,'directVsSH_absMedian':float(np.median(errors)),'directVsSH_absP95':float(np.quantile(errors,.95)),'maxRawRadiance':float(A[:,:,:,:3].max()),'halfFloatOK':True,'diffuseRange':[float(direct.min()),float(direct.max())],'seconds':times,'probes':data,'sha256':{n:sha(O/n)for n in ['irradiance.json','reflections.json','reflections.bin.gz']}};(O/'capture-report.json').write_text(json.dumps(rpt,ensure_ascii=False,indent=1));print('Finished',len(pts),'sites',W,H,SPP,'spp;',times,'; bundle KiB',(O/'reflections.bin.gz').stat().st_size//1024,'SH p95',round(rpt['directVsSH_absP95'],4),flush=True);return rpt

def bake(dist,out):
 dist,out=Path(dist).resolve(),Path(out).resolve();out.mkdir(parents=True,exist_ok=True);jobs=int(os.getenv('YOMI_THREADS','3'));W,H=map(int,os.getenv('YOMI_PROBE_SIZE','64x32').split('x'));spp=int(os.getenv('YOMI_PROBE_SPP','64'));ts={};t=time.monotonic();info=run(dist,out);lock=optical_lock(dist);(out/'optical-lock.json').write_text(json.dumps(lock,indent=1));ts['inputs']=round(time.monotonic()-t,2);t=time.monotonic();
 with open(out/'capture-sky.bin','wb') as f:
  sky=np.frombuffer(gzip.decompress((dist/'sky-angular.bin.gz').read_bytes()),'<f2').reshape(48,96,4)[:,:,:3];f.write(struct.pack('<3I',0x31594b53,96,48)+sky.astype('<f4').tobytes());
 skyhash=hashlib.sha256((dist/'sky-angular.bin.gz').read_bytes()).hexdigest();pts,tags,relo=stage_points(json.loads((dist/'world.json').read_text()));(out/'points.txt').write_text(''.join(' '.join(map(str,row))+'\n'for row in pts));subprocess.run(['c++','-O3','-std=c++17','-pthread',D/'district_probes.cpp','-o',out/'district-probes'],check=True);ts['compile']=round(time.monotonic()-t,2);t=time.monotonic();pts,r2=rescue_probe_sites(out,json.loads((dist/'world.json').read_text()),pts,tags);ts['checkedBVHsiteCandidates']=round(time.monotonic()-t,2);(out/'points.txt').write_text(''.join(' '.join(map(str,p))+'\n' for p in pts));info['sitesAdjustedBVH']=r2;t=time.monotonic();subprocess.run(list(map(str,[out/'district-probes',out/'mixed.f32',out,out/'capture-sky.bin',out/'points.txt',out/'radiance.f32',W,H,spp,jobs])),check=True);ts['trace']=round(time.monotonic()-t,2);return finish(out,pts,tags,relo,W,H,spp,info,ts,skyhash)
if __name__=='__main__':bake(*sys.argv[1:3])
