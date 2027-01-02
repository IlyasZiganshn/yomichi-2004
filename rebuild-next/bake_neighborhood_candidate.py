#!/usr/bin/env python3
"""Fresh physical capture for exact five visually reviewed candidate GLBs.
Separate probe domains for each furnished ground-floor room. Only stage in
disposable CI checkout; original public assets and previous field unchanged."""
import argparse,collections,gzip,hashlib,json,math,shutil,struct,subprocess,time
from pathlib import Path
import numpy as np
from bake_hinata_candidate import stage as stage_hinata, load,write,run,require,sha
from bake_aki_probes import projection
from audit_roof_optical_rebind import audit
SOURCE='a80905955b67e06cb09215d7ffd49212c84e74895acc2d1af920d8c88b3db266'
FACECOUNT=6143177
IDS=['hinata-art-candidate','hinata-room-candidate','arch-house2','w4-lived-room','e5-lived-room']
HASHES=['6fa179b5ae1c9eddd82223603bf45f702a6d8e6cc9d2616543d813a42c2c1ac1','9fca3e975b840e0c25207783fa7b0254296bb38a58d441f86d005e720ee24207','6088223e0206b169511a246db783ca9bd686e210a85fa4305ed5be210b0481f3','ada72cf92e51203a05ff3b4f6541362a3d88e15a5d7067d52693f0308c733d42','fbc431d82bf8c47a5899a83ba977616cc832ec0ec92307c46bde90f7481405fc']
# Exact source rooms, world coordinates from the immutable local shell and transforms.
BOUNDS={'hinata':[[3.58,.145,-9.935],[7.87,2.84,-4.175]],
        'w4':[[-10.88,.253,-17.78],[-4.77,2.573,-13.16]],
        'e5':[[5.8975,.27,-23.389],[11.77,2.57,-18.521]]}
def inside(p,b):
 a=np.asarray(p);return bool(np.all(a>=b[0])and np.all(a<=b[1]))
def domain(p):
 matches=[k for k,b in BOUNDS.items()if inside(p,b)]
 require(len(matches)<=1,'overlapping room domains')
 return matches[0] if matches else 'outdoor'
def check_glb(path,j,digest):
 z=path.read_bytes();raw=gzip.decompress(z);require(sha(z)==j['packedSHA256']and sha(raw)==digest==j['glbSHA256']and len(z)==j['packedBytes'],'exact rendered candidate bytes');return z,raw
def stage(site,art,more,packer,solver,out):
 stage_hinata(site,art,packer,solver,out)
 base=load(out/'candidate-source.json');require([x['glbSHA256']for x in base['candidateArt']]==HASHES[:2],'Hinata actual artifact changed')
 place=load(site/'imports/placements.json');dst=site/'imports/candidate-art';records=[]
 # Rebind proven unchanged 27 original roof-model alpha4 sheets to exact new GLB.
 roof=load(more/'house2-kawara.json');z,raw=check_glb(more/'house2-kawara.glb.gz',roof,HASHES[2]);require(roof['newTileTriangles']==29734 and roof['realTilePatches']==796,'Roof source counts changed')
 registry,receipt=audit(site,more/'house2-kawara.glb.gz');p=site/'imports/glass-registry.json';p.write_text(json.dumps(registry,ensure_ascii=False,separators=(',',':'))+'\n');digest=sha(p.read_bytes());require(digest=='b4ea05053d89f3b9bb7643166f135cae0b912749956ee1f4616698465d04014a','roof optical registry changed');place['glassRegistry']['sha256']=digest;receipt['reboundSHA256']=digest;write(out/'roof-optical-rebind.json',receipt)
 model=next(q for q in place['models']if q['id']=='arch-house2');require(model['sourceSha256']==roof['sourceGLBSHA256']and sum(q['model']=='arch-house2'for q in place['instances'])==2,'roof source model/placements changed')
 (dst/'house2-kawara.glb.gz').write_bytes(z);model.update(url='candidate-art/house2-kawara.glb.gz',sourceSha256=HASHES[2],decodedBytes=len(raw),transferBytes=len(z));records.append(roof)
 for stem,mid,ordinal,count,digest in [('w4','arch-house2',522,7352,HASHES[3]),('e5','arch-house3',525,10336,HASHES[4])]:
  j=load(more/(stem+'-interior.json'));fname=stem+'-interior.glb.gz';z,raw=check_glb(more/fname,j,digest)
  require(j['ordinal']==ordinal and j['sourceModel']==mid and j['triangles']==count and j['placement']==place['instances'][ordinal] and j['collisionSHA256']==sha((site/'world.json').read_bytes()),'furnishing source placement changed')
  (dst/fname).write_bytes(z);new=stem+'-lived-room';place['models'].append({'id':new,'url':'candidate-art/'+fname,'sourceSha256':digest,'decodedBytes':len(raw),'transferBytes':len(z)})
  q=dict(j['placement']);q['model']=new;place['instances'].append(q);records.append(j)
 require(len(place['models'])==173 and len(place['instances'])==1143,'unexpected merged counts')
 write(site/'imports/placements.json',place)
 s=solver.read_text();require(s.count('kMixedFaceLimit=6100000')==1,'native guard changed');solver.write_text(s.replace('kMixedFaceLimit=6100000','kMixedFaceLimit=6200000').replace('explicit 6.1M','explicit 6.2M'))
 base.update(schema='yomichi/neighborhood-physical-candidate/1',sourceArtSHA256=HASHES,newExpectedFaces=FACECOUNT,moreArt=records,sourcePlacementsSHA256=sha((site/'imports/placements.json').read_bytes()),solverHeaderSHA256=sha(solver.read_bytes()),registrySHA256=place['glassRegistry']['sha256'],roomBounds=BOUNDS)
 write(out/'candidate-source.json',base)
def candidates():
 # World-space candidate positions in real source shell, clear of outer walls.
 # Scout tests every candidate before finite deterministic coverage selection.
 return {'w4':[[x,y,z]for x in (-5.45,-6.35,-7.50,-8.65,-10.15)for y in (.66,1.46,2.16)for z in (-17.05,-15.73,-14.02)],
         'e5':[[x,y,z]for x in (6.48,7.85,9.05,10.17,11.15)for y in (.68,1.46,2.16)for z in (-22.85,-21.10,-19.10)]}
def choose(pts,scout,target=18):
 p=np.asarray(pts,float);s=np.asarray(scout,float);legal=np.flatnonzero((s[:,0]>.28)&(s[:,1]<.24))
 require(len(legal)>=target,'insufficient clear room probe candidates')
 # Farthest-point selection, favor spatial coverage (height comparable to horizontal).
 mid=p[legal].mean(0);q=p.copy();q[:,1]*=1.6
 chosen=[int(legal[np.argmin(np.linalg.norm(p[legal]-mid,axis=1))])]
 while len(chosen)<target:
  remain=np.array([i for i in legal if i not in chosen]);dist=np.linalg.norm(q[remain,None,:]-q[chosen][None,:,:],axis=-1).min(1);chosen.append(int(remain[np.argmax(dist)]))
 require(len(set(p[chosen,1]))==3,'probe selection lost height coverage');return chosen
def capture(cap,solver,reference,out):
 source=load(out/'candidate-source.json');info=load(cap/'capture-input.json');lock=load(cap/'optical-lock.json')
 require(info['triangles']==FACECOUNT and info['models']==173 and info['instances']==1143 and info['canonicalGeometry']==lock['canonicalGeometry'],'unexpected merged physical source')
 require([lock['components']['staticGLBs'][i]for i in IDS]==HASHES and info['glassRegistrySHA256']==source['registrySHA256'] and info['explicitLegacyMask']['sha256']==source['capturedMaskSHA256'],'merged exact source hash mismatch')
 require([info['byModel'][m]for m in IDS]==[117174,2480,77512,7352,10336],'merged face provenance mismatch')
 names=info['materialNames'];mat=(cap/'optical-materials.bin').read_bytes();require(len(names)==info['materials']==struct.unpack_from('<I',mat,4)[0],'material name ABI mismatch')
 abi=lambda name:struct.unpack_from('<6i16f',mat,16+248*names.index(name))
 g,l,roof=abi('hinata-art-candidate:curved glass'),abi('hinata-room-candidate:daylight fluorescent glass'),abi('arch-house2:R16 clear glass')
 require(g[0]==4 and g[1]==1 and abs(g[17]-1.5)<1e-6 and g[-1]>0 and roof[0]==4 and roof[-1]>0,'physical glass source classification changed')
 require(np.allclose(l[10:13],[1.8,1.728,1.494],atol=1e-5),'fixture emission missing')
 write(out/'optical-material-audit.json',{'materialCount':len(names),'curvedSheetABI':list(g),'fixtureABI':list(l),'roofSourceSheetABI':list(roof)})
 for f in ('capture-input.json','optical-lock.json'):shutil.copyfile(cap/f,out/f)
 old=[q for q in load(reference)['positions']if -14<=q[0]<=14 and -45<=q[2]<=23];require(len(old)==53,'old points changed')
 old += [[x,y,z]for x in (4.25,5.,7.05)for y in (.45,1.35,2.1)for z in (-9.,-7.05,-5.)]
 extra=candidates();allpts=old+extra['w4']+extra['e5'];require(len(old)==80 and collections.Counter(domain(q)for q in old)=={'outdoor':50,'hinata':30},'old domain count changed')
 def textpts(path,pts):path.write_text(''.join(' '.join(map(str,q))+'\n'for q in pts))
 pt=cap/'neighborhood-scout.txt';textpts(pt,allpts);scout=cap/'neighborhood.scout'
 run([solver,'--scout',cap/'mixed.f32',cap,cap/'capture-sky.bin',pt,scout,cap/'moving-native-triangles.txt']);s=np.loadtxt(scout).reshape(-1,3)
 write(out/'scout-receipt.json',{'positions':allpts,'scout':s.tolist(),'candidateDomains':[domain(q)for q in allpts]});require(len(s)==len(allpts),'scout count')
 require(np.all((s[:53,0]>.40)&(s[:53,1]<.28))and np.all((s[53:80,0]>.26)&(s[53:80,1]<.26)),'previous probe position now blocked')
 ix=[*range(80)];off=80
 for label in ('w4','e5'):
  q=extra[label];require(all(domain(v)==label for v in q),'room point outside exact domain')
  ix.extend(off+i for i in choose(q,s[off:off+len(q)]));off+=len(q)
 pts=[allpts[i]for i in ix];labels=[domain(p)for p in pts]
 require(collections.Counter(labels)=={'outdoor':50,'hinata':30,'w4':18,'e5':18},'selected domain count')
 write(out/'selected-probes.json',{'positions':pts,'domain':labels,'scoutIndices':ix,'scout':s[ix].tolist()})
 p=cap/'neighborhood-points.txt';textpts(p,pts);raw=cap/'neighborhood-radiance.f32';start=time.monotonic()
 run([solver,cap/'mixed.f32',cap,cap/'capture-sky.bin',p,raw,64,32,128,4,cap/'moving-native-triangles.txt']);seconds=time.monotonic()-start
 A=np.fromfile(raw,'<f4').reshape(len(pts),32,64,4);require(np.isfinite(A).all()and A.min()>=0 and A.max()<65504,'invalid measured radiance')
 sh,E,Esh=projection(A);rep=[48,34,21,7,53,57,64,70,76,80,86,92,97,98,104,110,115]
 rp=cap/'replicate.txt';textpts(rp,[pts[i]for i in rep]);rr=cap/'replicate.f32'
 run([solver,cap/'mixed.f32',cap,cap/'capture-sky.bin',rp,rr,64,32,256,4,cap/'moving-native-triangles.txt']);R=np.fromfile(rr,'<f4').reshape(len(rep),32,64,4);require(np.isfinite(R).all()and R.min()>=0,'replicate invalid')
 _,Er,_=projection(R);relative=np.linalg.norm(E[rep]-Er,axis=-1)/np.maximum(np.linalg.norm(Er,axis=-1),.02)
 z=gzip.compress(A.astype('<f2').tobytes(),6,mtime=0);(out/'neighborhood-radiance.bin.gz').write_bytes(z)
 r=dict(schema='yomichi/neighborhood-physical-pilot/1',sourceManifestSHA256=SOURCE,sourceTriangles=FACECOUNT,sourceArtSHA256=HASHES,inputDigest=info['inputDigest'],canonicalGeometry=info['canonicalGeometry'],mixedSHA256=sha((cap/'mixed.f32').read_bytes()),solverSHA256=sha(solver.read_bytes()),positions=pts,domains=labels,roomBounds=BOUNDS,spp=128,bounces=4,traceSeconds=seconds,radianceShape=list(A.shape),radianceSHA256=sha(z),radianceRawSHA256=sha(gzip.decompress(z)),replicateSPP=256,independentReplicateIndices=rep,replicateRelativeL2Median=float(np.median(relative)),replicateRelativeL2P90=float(np.quantile(relative,.9)),replicateRelativeL2Max=float(relative.max()),SHProjectionAbsP95=float(np.quantile(abs(E-Esh),.95)),runtimeApproval=False)
 write(out/'neighborhood-probes.json',{'report':r,'irradianceSH9':sh.reshape(len(pts),27).tolist()});print(json.dumps({k:v for k,v in r.items()if k not in ('positions','domains')},indent=2),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();sp=p.add_subparsers(dest='cmd',required=True)
 a=sp.add_parser('stage');[a.add_argument(n,type=Path)for n in ('site','art','more','packer','solver','out')]
 b=sp.add_parser('capture');[b.add_argument(n,type=Path)for n in ('cap','solver','reference','out')]
 q=p.parse_args()
 if q.cmd=='stage':stage(q.site,q.art,q.more,q.packer,q.solver,q.out)
 else:capture(q.cap,q.solver,q.reference,q.out)
