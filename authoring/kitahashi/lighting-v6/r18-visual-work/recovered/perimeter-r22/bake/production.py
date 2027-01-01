"""Bounded exact-source physical field bake. Produces artifacts only; never edits input site."""
import argparse,gzip,hashlib,json,subprocess,time,sys,os
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
N=HERE/'src/authoring/kitahashi/native'
sha=lambda b:hashlib.sha256(b).hexdigest()
def run(cmd):subprocess.run(list(map(str,cmd)),check=True)
def geometry_budget(c):
 q=json.loads((c/'capture-input.json').read_text());n=q['triangles'];mat=(c/'optical-materials.bin').stat().st_size;road=(c/'road-optical.bin').stat().st_size
 budget=n*221+mat+road+128*1024**2
 assert n<=4000000 and budget<=1536*1024**2,(n,budget)
 mem=int(open('/proc/meminfo').read().split('MemAvailable:')[1].split()[0])*1024
 assert mem>=3*1024**3,(mem,'insufficient memory')
 return {'faces':n,'estimatedNativeMiB':budget/1024**2,'availableMemoryMiB':mem/1024**2}
def scout(cap,points,name,threads):
 p=cap/(name+'.txt');p.write_text(''.join(' '.join(map(str,x))+'\n'for x in points))
 out=cap/(name+'.scout');run([HERE/'district-probes','--scout',cap/'mixed.f32',cap,cap/'capture-sky.bin',p,out,cap/'moving-native-triangles.txt'])
 a=np.loadtxt(out).reshape(-1,3);assert len(a)==len(points);return a
def positions(dist,cap,threads,reference=None):
 old=json.loads((dist/'imports/irradiance.json').read_text())['positions']
 if reference:
  ref=json.loads(Path(reference).read_text());pts=[list(q)for q in ref['positions']];assert len(old)==160 and 160<len(pts)<=252 and pts[:160]==old
  r=scout(cap,pts,'production-scout-reuse',threads);bad=np.flatnonzero(~((r[:,0]>.40)&(r[:,1]<.28)))
  changes=[]
  if len(bad):
   assert Path(reference).name=='probe-plan.json','shared verified day positions changed'
   assert all(i>=160 for i in bad),'original physical sites became invalid; review'
   V=np.load('perimeter-r22/navigation-source.npz');Q=np.load('perimeter-r22/height-graph.npz');lo=V['lo'];pitch=float(V['pitch']);h=V['height'];cells=np.argwhere(Q['reach']&(V['clearance']>.38));xz=np.column_stack([lo[0]+(cells[:,1]+.5)*pitch,lo[1]+(cells[:,0]+.5)*pitch])
   trials=[];groups=[]
   for i in bad:
    x,y,z=pts[i];d=np.linalg.norm(xz-np.array([x,z]),axis=1);ids=np.argsort(d)[:100];offset=4.14 if i>=len(pts)-9 else 1.48;a=len(trials)
    for k in ids:
     if d[k]>1.6:continue
     zg,xg=cells[k];q=[round(float(xz[k,0]),3),round(float(h[zg,xg])+offset,3),round(float(xz[k,1]),3)]
     if q not in pts and q not in trials:trials.append(q)
    groups.append((int(i),a,len(trials)));assert len(trials)>a
   results=scout(cap,trials,'production-scout-new-site-local-relocations',threads)
   for i,a,b in groups:
    ids=np.where((results[a:b,0]>.40)&(results[a:b,1]<.28))[0];assert len(ids),(i,'no physical scout validated local probe')
    k=a+ids[0];changes.append({'site':i,'before':pts[i],'after':trials[k],'sourceScoutBefore':r[i].tolist(),'sourceScoutAfter':results[k].tolist()});pts[i]=trials[k]
   r=scout(cap,pts,'production-scout-final-sites',threads);assert np.all((r[:,0]>.40)&(r[:,1]<.28))
  assert len({tuple(q)for q in pts})==len(pts)
  (cap/'points-receipt.json').write_text(json.dumps({'positions':pts,'source':'original 160 source validated sites + new physically reachable southern probes; actual exact scout all sites','scout':r.tolist(),'originalSiteCount':len(old),'newSiteCount':len(pts)-160,'relocations':changes},indent=2));return pts
 world=json.loads((dist/'world.json').read_text());solids=world['solids']
 def blocked(p):
  x,y,z=p;return any(abs(x-q[0])<q[2]*.5+.14 and abs(z-q[1])<q[3]*.5+.14 and q[5]-.02<y<q[5]+q[4]+.03 for q in solids)
 results=scout(cap,old,'production-scout',threads);pts=[list(q)for q in old];bad=[i for i,q in enumerate(pts)if results[i,0]<=.40 or results[i,1]>=.28 or blocked(q)]
 changes=[]
 if bad:
  trials=[];groups=[]
  for i in bad:
   x,y,z=pts[i];begin=len(trials)
   for r in [.22,.44,.66,1.0,1.4,1.9,2.5,3.2,4.0]:
    for angle in range(8):
     t=angle*np.pi/4;p=[round(x+r*np.cos(t),3),y,round(z+r*np.sin(t),3)]
     if not blocked(p):trials.append(p)
   groups.append((i,begin,len(trials)));assert len(trials)>begin,(i,'no collider-safe local trial')
  t=scout(cap,trials,'production-relocation-trials',threads)
  for i,a,b in groups:
   ids=np.where((t[a:b,0]>.40)&(t[a:b,1]<.28))[0];assert len(ids),(i,'no physically valid local probe')
   j=a+ids[0];changes.append({'siteIndex':i,'from':pts[i],'to':trials[j],'sourceScoutBefore':results[i].tolist(),'sourceScoutAfter':t[j].tolist()});pts[i]=trials[j]
 assert len(pts)==len(old)<=252 and len({tuple(x)for x in pts})==len(pts)
 (cap/'points-receipt.json').write_text(json.dumps({'positions':pts,'originalSiteCount':len(old),'initialScout':results.tolist(),'relocations':changes,'source':'actual original ordered sites; source-solid and current geometry scout; nearest physically valid local shift only'},indent=2));return pts
def finish(cap,pts,seconds,budget,threads,spp):
 info=json.loads((cap/'capture-input.json').read_text());lock=json.loads((cap/'optical-lock.json').read_text());Nsite=len(pts);H,W=32,64;A=np.fromfile(cap/'radiance.f32','<f4').reshape(Nsite,H,W,4)
 assert np.isfinite(A).all() and A.min()>=0 and A.max()<65504
 Y,X=np.indices((H,W));lat=((Y+.5)/H-.5)*np.pi;phi=((X+.5)/W-.5)*2*np.pi;dx,dy,dz=np.cos(lat)*np.cos(phi),np.sin(lat),np.cos(lat)*np.sin(phi);om=2*np.pi/W*(np.sin(((Y+1)/H-.5)*np.pi)-np.sin((Y/H-.5)*np.pi))
 def basis(x,y,z):return np.stack([np.full_like(x,.2820947918),.4886025119*y,.4886025119*z,.4886025119*x,1.092548431*x*y,1.092548431*y*z,.3153915653*(3*z*z-1),1.092548431*x*z,.5462742153*(x*x-y*y)],-1)
 assert abs(om.sum()-4*np.pi)<1e-7
 sh=np.einsum('ij,nic->njc',basis(dx,dy,dz).reshape(-1,9)*om.reshape(-1,1)*np.array([1]+[2/3]*3+[1/4]*5),A[:,:,:,:3].reshape(Nsite,-1,3)).reshape(Nsite,27)
 normals=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],float);v=np.stack([dx,dy,dz],-1)
 direct=np.einsum('myx,nyxc->nmc',np.maximum(0,np.einsum('mi,yxi->myx',normals,v))*om/np.pi,A[:,:,:,:3])
 approx=np.einsum('mi,nic->nmc',basis(normals[:,0],normals[:,1],normals[:,2]),sh.reshape(-1,9,3))
 raw=A.astype('<f2').tobytes();assert np.isfinite(np.frombuffer(raw,'<f2')).all()
 ij={'glassRegistrySHA256':info['glassRegistrySHA256'],'version':2,'positions':pts,'sh9':sh.round(6).tolist(),'technique':'current R16 four-bounce physical source mixed radiance transport with NEE/MIS; original Lambert SH9 projection; direct solar disk separate; no global brightness adjustment','samplesPerProbe':W*H*spp,'inputDigest':info['inputDigest']}
 (cap/'irradiance.json').write_text(json.dumps(ij,separators=(',',':')))
 (cap/'reflections.json').write_text(json.dumps({'version':2,'positions':pts,'width':W,'height':H,'bin':'reflections.bin.gz','encoding':'rgba16f-linear-depth-m','raySamplesPerTexel':spp,'clipRange':400,'inputDigest':info['inputDigest']},separators=(',',':')))
 (cap/'reflections.bin.gz').write_bytes(gzip.compress(raw,6,mtime=0))
 rpt={'geometryDigest':info['inputDigest'],'canonicalGeometry':lock['canonicalGeometry'],'lightingProfile':info['lightingProfile'],'triangles':info['triangles'],'models':info['models'],'instances':info['instances'],'materials':info['materials'],'imageMaps':info['maps'],'positions':Nsite,'resolution':[W,H],'samples':spp,'primaryPaths':Nsite*W*H*spp,'traceSeconds':seconds,'threads':threads,'memoryBudget':budget,'directVsSH_absP95':float(np.quantile(abs(approx-direct),.95)),'maxRawRadiance':float(A[:,:,:,:3].max()),'sourceLockSHA256':sha((cap/'optical-lock.json').read_bytes()),'captureInputSHA256':sha((cap/'capture-input.json').read_bytes()),'solverSHA256':sha((HERE/'district-probes').read_bytes()),'profileEmitterAudit':info.get('emissiveOverrideAudit',[]),'sha256':{n:sha((cap/n).read_bytes())for n in ['irradiance.json','reflections.json','reflections.bin.gz']}}
 (cap/'capture-report.json').write_text(json.dumps(rpt,indent=2))
 cooked=cap/'cooked';run([sys.executable,HERE/'install_transport.py',cap,cooked,'--samples',128]);c=cooked/'imports';I=json.loads((c/'irradiance.json').read_text())
 assert I['inputDigest']==info['inputDigest'] and I['radiance']['sourceSha256']==rpt['sha256']['reflections.bin.gz']
 r={'phase':'physically recomputed probe/GGX field (contact separate)','mode':info['lightingProfile']['kind'],'inputDigest':info['inputDigest'],'canonicalGeometry':lock['canonicalGeometry'],'files':{n:{'sha256':sha((c/n).read_bytes()),'bytes':(c/n).stat().st_size}for n in ['irradiance.json','district-specular.bin.gz']},'legacyGeometryFieldsUnchanged':True,'contactAtlasMustBeRebakedOrExplicitSeparateProvenance':True}
 (cap/'probe-install-manifest.json').write_text(json.dumps(r,indent=2));print('PHYSICAL PROBE FIELD READY',r,flush=True)
def main():
 q=argparse.ArgumentParser();q.add_argument('site',type=Path);q.add_argument('mode',choices=['day','evening','night']);q.add_argument('capture',type=Path);q.add_argument('--threads',type=int,default=4);q.add_argument('--spp',type=int,default=64);q.add_argument('--points-reference',type=Path);q.add_argument('--pack-only',action='store_true');q.add_argument('--use-verified-capture',action='store_true');z=q.parse_args()
 root=z.site.resolve();dist=root if z.mode=='day'else root/z.mode;cap=z.capture.resolve();cap.mkdir(exist_ok=True,parents=True)
 assert 1<=z.threads<=6 and 64<=z.spp<=128
 if not z.use_verified_capture:
  run([sys.executable,N/'pack_mixed_full.py',dist,cap,'--site-root',root,'--legacy-mask',root/'kosen-static-mask.json','--edge-profile',dist/'lighting-profile.json'])
 budget=geometry_budget(cap);print('capture native allocation',budget,flush=True)
 if z.pack_only:return
 pts=positions(dist,cap,z.threads,z.points_reference);p=cap/'points.txt';p.write_text(''.join(' '.join(map(str,q))+'\n'for q in pts))
 t=time.monotonic();run([HERE/'district-probes',cap/'mixed.f32',cap,cap/'capture-sky.bin',p,cap/'radiance.f32',64,32,z.spp,z.threads,cap/'moving-native-triangles.txt'])
 finish(cap,pts,round(time.monotonic()-t,2),budget,z.threads,z.spp)
if __name__=='__main__':main()
