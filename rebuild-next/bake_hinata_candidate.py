#!/usr/bin/env python3
"""Stage the exact rendered art candidate into the full physical capture.
Never modify published source; only use a disposable CI checkout. Source hashes,
geometry identities, material calibration and open curved-sheet topology verified.
"""
import argparse,collections,gzip,hashlib,json,math,os,shutil,struct,subprocess,time
from pathlib import Path
import numpy as np
from bake_aki_probes import projection
from cook_hinata_appliances import require,sha
SOURCE='a80905955b67e06cb09215d7ffd49212c84e74895acc2d1af920d8c88b3db266'
FACECOUNT=6066021
def load(p):return json.loads(p.read_text())
def write(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n')
def glb(raw):
 n=struct.unpack_from('<I',raw,12)[0];return json.loads(raw[20:20+n]),raw[28+n:]
def glass_topology(raw):
 d,b=glb(raw);m=d['materials'][11];require(m['name']=='curved glass' and m['alphaMode']=='BLEND' and m['doubleSided'] and m['pbrMetallicRoughness']['metallicFactor']==0,'glass material identity')
 out=[]
 for mesh in d['meshes']:
  p=next(x for x in mesh['primitives'] if x['material']==11);a=d['accessors'][p['attributes']['POSITION']];v=d['bufferViews'][a['bufferView']]
  t=np.frombuffer(b,'<f4',count=a['count']*3,offset=v['byteOffset']).reshape(-1,3,3);V=set(map(tuple,t.reshape(-1,3)));E=collections.Counter()
  for tr in t:
   for k in range(3):E[tuple(sorted([tuple(tr[k]),tuple(tr[(k+1)%3])]))]+=1
  require(len(t)==672 and len(V)-len(E)+len(t)==1 and collections.Counter(E.values())=={1:96,2:960} and np.all(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,0]<0),'not a consistently oriented open curved disk')
  out.append({'faces':len(t),'boundaryEdges':96,'interiorEdges':960,'euler':1,'oneThinCurvedSheet':True})
 require(len(out)==9,'expected nine separate sheets');return out
def stage(site,art,packer,solver_src,out):
 require(sha((site/'manifest.sha256.json').read_bytes())==SOURCE,'wrong frozen source')
 manifest=load(site/'manifest.sha256.json')['files']
 require(all(sha((site/p).read_bytes())==manifest[p]['sha256'] for p in ['world.json','scene.bin.gz','imports/placements.json','kosen-static-mask.json']),'source drift')
 place=load(site/'imports/placements.json');mask=load(site/'kosen-static-mask.json');ids=set(mask['ids']);meta=[];dest=site/'imports'/'candidate-art';dest.mkdir(parents=True,exist_ok=True)
 for model,jname,fname,expected in [('hinata-art-candidate','hinata-replacement.json','hinata-machines.glb.gz',117174),('hinata-room-candidate','hinata-room.json','hinata-room.glb.gz',2480)]:
  j=load(art/jname);z=(art/fname).read_bytes();raw=gzip.decompress(z);require(sha(z)==j['packedSHA256'] and sha(raw)==j['glbSHA256'] and j['triangles']==expected and j['nativeRawSHA256']==mask['sceneUncompressedSHA256'] and j['sourceCollisionSHA256']==manifest['world.json']['sha256'],'candidate payload mismatch')
  require(not ids.intersection(j['sourceFaceIDs']),'candidate mask overlap');ids.update(j['sourceFaceIDs'])
  (dest/fname).write_bytes(z);place['models'].append({'id':model,'url':'candidate-art/'+fname,'sourceSha256':j['glbSHA256'],'decodedBytes':len(raw),'transferBytes':len(z)})
  place['instances'].append({'model':model,'position':[0,0,0],'yaw':0,'scale':1})
  if model=='hinata-art-candidate':j['glassTopology']=glass_topology(raw)
  meta.append(j)
 require(len(ids)==5013+3780+34,'exact candidate mask count');mask['ids']=sorted(ids)
 write(site/'imports/placements.json',place);write(site/'kosen-static-mask.json',mask)
 # Precisely classified measured source topology, not name heuristic or arbitrary BLEND.
 # The curved disk is an optically thin glass approximation (parallel straight-through,
 # true angle-dependent two-interface Fresnel and neutral Beer; not solid refraction).
 s=packer.read_text();old="    key=model['id'],name\n"
 require(s.count(old)==1,'pinned packer material location changed')
 inject="""    if model['id']=='hinata-art-candidate' and digest==%r and name=='curved glass':
     assert a==2 and x.get('doubleSided') is True and base.get('metallicFactor')==0 and not base.get('baseColorTexture') and not base.get('metallicRoughnessTexture') and not nt
     from thin_glass import calibrate
     a=4;ior=1.5;tau=calibrate(base['baseColorFactor'][3],ior)
"""%meta[0]['glbSHA256']
 # The pinned packer reused the material-name list for road texture filenames.
 # This did not change transport data, but destroyed the material identity audit.
 road_decl=";names=['surface0-color.webp','surface1-color.webp','surface0-nrough.webp','surface1-nrough.webp','civil-field.webp']"
 require(s.count(road_decl)==1 and s.count('  for nm in names:')==1,'pinned material name shadowing changed')
 s=s.replace(road_decl,road_decl.replace(';names=',';road_names=')).replace('  for nm in names:','  for nm in road_names:')
 packer.write_text(s.replace(old,inject+old))
 s=solver_src.read_text();require(s.count('kMixedFaceLimit=6000000')==1 and s.count('budget>1536*MiB')==1,'pinned native allocation guard changed')
 solver_src.write_text(s.replace('kMixedFaceLimit=6000000','kMixedFaceLimit=6100000').replace('explicit 6.0M','explicit 6.1M').replace('budget>1536*MiB','budget>1664*MiB').replace('bounded 1536 MiB','bounded 1664 MiB'))
 out.mkdir(parents=True,exist_ok=True);write(out/'candidate-source.json',{'schema':'yomichi/hinata-physical-candidate/1','originalManifestSHA256':SOURCE,'candidateArt':meta,'sourceIDsAddedToMask':3780+34,'newExpectedFaces':FACECOUNT,'applianceGlass':'9 open curved disks, calibrated neutral two-interface thin Fresnel; browser BLEND is not yet matching specular acceptance','sourcePlacementsSHA256':sha((site/'imports/placements.json').read_bytes()),'capturedMaskSHA256':sha((site/'kosen-static-mask.json').read_bytes()),'packerSHA256':sha(packer.read_bytes()),'solverHeaderSHA256':sha(solver_src.read_bytes()),'runtimeApproval':False})
def run(args):subprocess.run([str(x) for x in args],check=True)
def capture(cap,solver,reference,out):
 source=load(out/'candidate-source.json');info=load(cap/'capture-input.json');lock=load(cap/'optical-lock.json')
 require(info['triangles']==FACECOUNT and info['models']==171 and info['instances']==1141 and info['canonicalGeometry']==lock['canonicalGeometry'],'unexpected candidate capture geometry')
 require(info['byModel']['hinata-art-candidate']==117174 and info['byModel']['hinata-room-candidate']==2480,'candidate faces not in physical pack')
 for model,m in zip(['hinata-art-candidate','hinata-room-candidate'],source['candidateArt']):require(lock['components']['staticGLBs'][model]==m['glbSHA256'],'physical art lock mismatch')
 require(info['explicitLegacyMask']['sha256']==source['capturedMaskSHA256'],'physical mask hash mismatch')
 # Verify optical sidecar actual candidate curved material classified as thin glass,
 # and the exact new fixture emission, not legacy opaque/BLEND or invented ambient.
 mat=(cap/'optical-materials.bin').read_bytes();names=info['materialNames'];require(len(names)==info['materials']==struct.unpack_from('<I',mat,4)[0],'material name table ABI mismatch');i=names.index('hinata-art-candidate:curved glass');j=names.index('hinata-room-candidate:daylight fluorescent glass')
 g=struct.unpack_from('<6i16f',mat,16+248*i);l=struct.unpack_from('<6i16f',mat,16+248*j);require(g[0]==4 and g[1]==1 and abs(g[17]-1.5)<1e-6 and g[-1]>0,'optical curved sheet material mismatch')
 require(np.allclose(l[10:13],[1.8,1.728,1.494],atol=1e-5),'actual fixture emission missing')
 write(out/'optical-material-audit.json',{'materialCount':len(names),'curvedSheetIndex':i,'curvedSheetABI':list(g),'fixtureIndex':j,'fixtureABI':list(l),'captureInputSHA256':sha((cap/'capture-input.json').read_bytes()),'opticalLockSHA256':sha((cap/'optical-lock.json').read_bytes())})
 shutil.copyfile(cap/'capture-input.json',out/'capture-input.json');shutil.copyfile(cap/'optical-lock.json',out/'optical-lock.json')
 pts=[q for q in load(reference)['positions'] if -14<=q[0]<=14 and -45<=q[2]<=23];require(len(pts)==53,'source external probes changed')
 interior=[[x,y,z] for x in (4.25,5.0,7.05) for y in (.45,1.35,2.1) for z in (-9.,-7.05,-5.)]
 pts+=interior;pt=cap/'hinata-points.txt';pt.write_text(''.join(' '.join(map(str,q))+'\n'for q in pts));scout=cap/'hinata.scout'
 run([solver,'--scout',cap/'mixed.f32',cap,cap/'capture-sky.bin',pt,scout,cap/'moving-native-triangles.txt'])
 s=np.loadtxt(scout).reshape(-1,3);write(out/'scout-receipt.json',{'positions':pts,'scout':s.tolist()});require(len(s)==len(pts),'scout count mismatch')
 # Allow enclosed rooms; reject near-solid positions. External sites retain old gate.
 require(np.all((s[:53,0]>.40)&(s[:53,1]<.28)) and np.all((s[53:,0]>.26)&(s[53:,1]<.26)),'source or indoor scout found a blocked probe')
 raw=cap/'hinata-radiance.f32';start=time.monotonic();run([solver,cap/'mixed.f32',cap,cap/'capture-sky.bin',pt,raw,64,32,128,4,cap/'moving-native-triangles.txt']);seconds=time.monotonic()-start
 A=np.fromfile(raw,'<f4').reshape(len(pts),32,64,4);require(np.isfinite(A).all() and A.min()>=0 and A.max()<65504,'invalid optical radiance')
 sh,E,Esh=projection(A);ix=[48,34,21,7,53,57,64,70,76];rep=cap/'replicate.txt';rep.write_text(''.join(' '.join(map(str,pts[i]))+'\n'for i in ix));rr=cap/'replicate.f32';run([solver,cap/'mixed.f32',cap,cap/'capture-sky.bin',rep,rr,64,32,256,4,cap/'moving-native-triangles.txt'])
 R=np.fromfile(rr,'<f4').reshape(len(ix),32,64,4);require(np.isfinite(R).all() and R.min()>=0,'invalid independent replicate')
 _,Er,_=projection(R);relative=np.linalg.norm(E[ix]-Er,axis=-1)/np.maximum(np.linalg.norm(Er,axis=-1),.02)
 z=gzip.compress(A.astype('<f2').tobytes(),6,mtime=0);(out/'hinata-radiance.bin.gz').write_bytes(z)
 report=dict(schema='yomichi/hinata-physical-pilot/1',sourceManifestSHA256=SOURCE,sourceTriangles=FACECOUNT,sourceArtSHA256=[m['glbSHA256'] for m in source['candidateArt']],inputDigest=info['inputDigest'],canonicalGeometry=info['canonicalGeometry'],mixedSHA256=sha((cap/'mixed.f32').read_bytes()),solverSHA256=sha(solver.read_bytes()),positions=pts,interiorProbeCount=len(interior),spp=128,bounces=4,traceSeconds=seconds,scout=s.tolist(),radianceShape=list(A.shape),radianceSHA256=sha(z),radianceRawSHA256=sha(gzip.decompress(z)),independentReplicateIndices=ix,replicateSPP=256,replicateRelativeL2Median=float(np.median(relative)),replicateRelativeL2P90=float(np.quantile(relative,.9)),replicateRelativeL2Max=float(np.max(relative)),SHProjectionAbsP95=float(np.quantile(abs(E-Esh),.95)),runtimeApproval=False,scope='Fresh actual full source and candidate geometry, 53 external plus 27 verified indoor probes; SH/receiver interpolation and specular runtime not accepted')
 write(out/'hinata-probes.json',{'report':report,'irradianceSH9':sh.reshape(len(pts),27).tolist()});shutil.copyfile(cap/'capture-input.json',out/'capture-input.json');shutil.copyfile(cap/'optical-lock.json',out/'optical-lock.json');print(json.dumps({k:v for k,v in report.items() if k not in ('positions','scout')},indent=2),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();sp=p.add_subparsers(dest='cmd',required=True)
 a=sp.add_parser('stage');[a.add_argument(n,type=Path) for n in ('site','art','packer','solver_src','out')]
 b=sp.add_parser('capture');[b.add_argument(n,type=Path) for n in ('cap','solver','reference','out')]
 q=p.parse_args()
 if q.cmd=='stage':stage(q.site,q.art,q.packer,q.solver_src,q.out)
 else:capture(q.cap,q.solver,q.reference,q.out)
