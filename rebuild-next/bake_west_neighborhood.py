#!/usr/bin/env python3
"""Fresh full exact source light capture for combined neighborhood and west loop.
A diagnostic physical field; not a release or runtime illumination acceptance."""
import argparse,collections,gzip,hashlib,json,math,shutil,struct,time
from pathlib import Path
import numpy as np
import bake_neighborhood_candidate as prev
from bake_hinata_candidate import load,write,run,require,sha,glb
from bake_aki_probes import projection
from audit_fixture_photometry import audit as audit_fixture
from audit_west_glazing import audit as audit_west_glass
SOURCE=prev.SOURCE
WEST='4cb5f4751f746230a79376eeab75b27d7c8cebc7275f5ad6f2212d71ffaea038'
YARD='d6c34e73213564f7aa7512f0d0be2974528a8b334ef18dad85ec662538097013'
LOOP='68ebb56ef08f2a9e34a73ce36efb2f9fa5ed3fce29a55eff955db9c6667cf853'
FACECOUNT=6327907
ADDED=[('west-lane-candidate','west-lane',WEST,32374),('west-yards-candidate','west-yards',YARD,3400),('west-loop-candidate','west-loop',LOOP,1704)]
def calibrate_fixture(site,source,base,place,out):
 # Nominal bare-lamp source, measured actual area and existing scene unit.
 # Preserve all geometry and color ratio; intentionally change radiance
 # only to the sourced nominal flux, not a visual gain.
 rec=audit_fixture(source,site/'lighting-profile.json');old=gzip.decompress(source.read_bytes());d,b=glb(old)
 m=next(x for x in d['materials']if x['name']=='daylight fluorescent glass')
 old_strength=m['extensions']['KHR_materials_emissive_strength']['emissiveStrength'];new=old_strength*rec['referenceTotalLm']/rec['fluxLmApprox']
 m['extensions']['KHR_materials_emissive_strength']['emissiveStrength']=new
 j=json.dumps(d,separators=(',',':')).encode();j+=b' '*(-len(j)%4);b=b[:d['buffers'][0]['byteLength']];b+=b'\0'*(-len(b)%4)
 raw=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(b))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(b),b'BIN\0')+b
 z=gzip.compress(raw,6,mtime=0);target=site/'imports/candidate-art/hinata-room.glb.gz';target.write_bytes(z)
 rec.update(calibratedStrength=new,originalStrength=old_strength,calibratedGLBSHA256=sha(raw),calibratedPackedSHA256=sha(z),calibratedFluxLmApprox=rec['referenceTotalLm'])
 room=base['candidateArt'][1];require(room['glbSHA256']==rec['sourceGLBSHA256'],'room provenance')
 room.update(glbSHA256=sha(raw),packedSHA256=sha(z),packedBytes=len(z),photometricCalibration=rec)
 model=next(q for q in place['models']if q['id']=='hinata-room-candidate');model.update(sourceSha256=sha(raw),decodedBytes=len(raw),transferBytes=len(z))
 shutil.copyfile(target,out/'hinata-room-nominal.glb.gz');write(out/'hinata-room-nominal.json',room);write(out/'fixture-calibration.json',rec)
 return rec
def bounds_for(west):
 out=dict(prev.BOUNDS)
 for lot in west['plots']:
  x0,y0,z0=lot['bounds'][0];x1,_,z1=lot['bounds'][1];base=lot['base'];H=lot['solid'][4]-1
  out['w'+lot['id'][1:lot['id'].index(' ')]+'-g']=[[x0+.20,base+.165,z0+.20],[x1-.20,base+min(H-.08,2.50),z1-.20]][:2]
  if H>3:out['w'+lot['id'][1:lot['id'].index(' ')]+'-u']=[[x0+.20,base+2.64,z0+.20],[x1-.20,base+H-.08,z1-.20]]
 return out
def stage(site,art,more,westdir,yarddir,loopdir,packer,solver,out):
 prev.stage(site,art,more,packer,solver,out)
 base=load(out/'candidate-source.json');place=load(site/'imports/placements.json');dst=site/'imports/candidate-art'
 room=calibrate_fixture(site,art/'hinata-room.glb.gz',base,place,out)
 records=[]
 for (mid,stem,dp,count),directory in zip(ADDED,(westdir,yarddir,loopdir)):
  j=load(directory/(stem+'.json'));z,raw=prev.check_glb(directory/(stem+'.glb.gz'),j,dp);require(j['triangles']==count and j['sourceManifestSHA256']==SOURCE,'west art identity')
  if stem!='west-lane':require(j.get('westRoadSHA256',j.get('sourceRoadSHA256'))==WEST,'wrong connected road source')
  (dst/(stem+'.glb.gz')).write_bytes(z);place['models'].append({'id':mid,'url':'candidate-art/'+stem+'.glb.gz','sourceSha256':dp,'decodedBytes':len(raw),'transferBytes':len(z)})
  place['instances'].append({'model':mid,'position':[0,0,0],'yaw':0,'scale':1});records.append(j)
 west,yard,loop=records;require(len(yard['plants'])==6 and loop['jointOverlapM2']==0,'west source support identity')
 for q in yard['plants']:
  m=next(x for x in place['models']if x['id']==q['model']);require(m['sourceSha256']==q['sourceSHA256'],'exact original plant source')
  place['instances'].append({k:q[k]for k in ('model','position','yaw','scale')})
 require(len(place['models'])==176 and len(place['instances'])==1152,'merged west placement counts')
 write(site/'imports/placements.json',place)
 proof=audit_west_glass(westdir/'west-lane.glb.gz');write(out/'west-glass-topology.json',proof)
 code=packer.read_text();needle="    key=model['id'],name\n";require(code.count(needle)==1,'native packer classification site')
 inject="""    if model['id']=='west-lane-candidate' and digest==%r and name==%r:
     assert a==2 and x.get('doubleSided') is True and base.get('metallicFactor')==0 and not base.get('baseColorTexture') and not nt
     from thin_glass import calibrate
     a=4;ior=1.5;tau=calibrate(base['baseColorFactor'][3],ior)
"""%(WEST,proof['materialName'])
 packer.write_text(code.replace(needle,inject+needle))
 s=solver.read_text();require(s.count('kMixedFaceLimit=6200000')==1 and s.count('budget>1664*MiB')==1,'native guard changed')
 solver.write_text(s.replace('kMixedFaceLimit=6200000','kMixedFaceLimit=6400000').replace('explicit 6.2M','explicit 6.4M').replace('budget>1664*MiB','budget>1792*MiB').replace('bounded 1664 MiB','bounded 1792 MiB'))
 hashes=[prev.HASHES[0],room['calibratedGLBSHA256'],*prev.HASHES[2:],WEST,YARD,LOOP]
 base.update(schema='yomichi/west-neighborhood-physical-candidate/1',sourceArtSHA256=hashes,newExpectedFaces=FACECOUNT,roomBounds=bounds_for(west),westArt=records,sourcePlacementsSHA256=sha((site/'imports/placements.json').read_bytes()),packerSHA256=sha(packer.read_bytes()),solverHeaderSHA256=sha(solver.read_bytes()),westCollisionExtensionSHA256=sha(json.dumps({'plots':west['plots'],'support':west['supportRows'],'loop':loop['actualRenderedSupportTriangles'],'shoulder':loop['existingShoulderSupportTriangles']},separators=(',',':')).encode()),fixtureCalibration=room,westGlass=proof)
 write(out/'candidate-source.json',base)
def select_farthest(pts,scout,target,near=.25):
 p=np.asarray(pts,float);s=np.asarray(scout,float);legal=np.flatnonzero((s[:,0]>.26)&(s[:,1]<near))
 require(len(legal)>=target,('too few legal probes',len(legal),target))
 center=p[legal].mean(0);q=p.copy();q[:,1]*=1.6
 selected=[int(legal[np.argmin(np.linalg.norm(p[legal]-center,axis=1))])]
 while len(selected)<target:
  remain=np.array([i for i in legal if i not in selected]);dist=np.linalg.norm(q[remain,None,:]-q[selected][None,:,:],axis=-1).min(1);selected.append(int(remain[np.argmax(dist)]))
 return selected
def h_loop(x,z,loop):
 for tri in loop['actualRenderedSupportTriangles']+loop['existingShoulderSupportTriangles']:
  a,b,c=np.asarray(tri,float);u=b-a;v=c-a;den=u[0]*v[2]-u[2]*v[0]
  if abs(den)<1e-10:continue
  s=((x-a[0])*v[2]-(z-a[2])*v[0])/den;q=(u[0]*(z-a[2])-u[2]*(x-a[0]))/den
  if s>=-1e-6 and q>=-1e-6 and s+q<=1+1e-6:return float(a[1]+s*u[1]+q*v[1])
 return None
def capture(cap,solver,previous,out):
 source=load(out/'candidate-source.json');info=load(cap/'capture-input.json');lock=load(cap/'optical-lock.json');require(info['triangles']==FACECOUNT and info['models']==176 and info['instances']==1152 and info['canonicalGeometry']==lock['canonicalGeometry'],'unexpected west combined capture')
 ids=prev.IDS+[x[0]for x in ADDED];require([lock['components']['staticGLBs'][i]for i in ids]==source['sourceArtSHA256'],'exact combined geometry mismatch')
 require([info['byModel'][x[0]]for x in ADDED]==[32374,3400,1704]and info['glassRegistrySHA256']==source['registrySHA256']and info['explicitLegacyMask']['sha256']==source['capturedMaskSHA256'],'source counts/registry mismatch')
 names=info['materialNames'];mat=(cap/'optical-materials.bin').read_bytes();require(len(names)==info['materials']==struct.unpack_from('<I',mat,4)[0],'optical ABI')
 abi=lambda name:struct.unpack_from('<6i16f',mat,16+248*names.index(name))
 g,l,roof,w=abi('hinata-art-candidate:curved glass'),abi('hinata-room-candidate:daylight fluorescent glass'),abi('arch-house2:R16 clear glass'),abi('west-lane-candidate:neutral clear open window sheet')
 require(g[0]==4 and roof[0]==4 and w[0]==4 and abs(w[17]-1.5)<1e-6 and abs(w[-1]-source['westGlass']['normalOpticalDepth'])<1e-5,'glass ABI')
 require(np.allclose(l[10:13],np.array([1,.96,.83])*source['fixtureCalibration']['calibratedStrength'],atol=1e-5),'fixture nominal ABI')
 write(out/'optical-material-audit.json',{'materialCount':len(names),'curvedSheetABI':list(g),'fixtureABI':list(l),'roofSourceSheetABI':list(roof),'westSheetABI':list(w)})
 for f in ('capture-input.json','optical-lock.json'):shutil.copyfile(cap/f,out/f)
 old=load(previous);pts=old['positions'];labels=old['domain'];require(len(pts)==116 and len(labels)==116,'old selected source drift')
 west,yard,loop=source['westArt'];bounds=source['roomBounds'];extra=[]
 road=west['centerRoute']
 for i in range(8,len(road)-3,15):
  x,y,z=road[i];extra.extend([[x,y+dy,z]for dy in (.85,2.50)])
 for x,z in loop['centerRoute'][4:-4:12]:
  y=h_loop(x,z,loop);require(y is not None,'loop center support missing');extra.extend([[x,y+dy,z]for dy in (.85,2.50)])
 # additional legal exterior candidates offset from road center at heights
 # and candidate points opposite actual windows; select by real scout.
 for lot in west['plots']:
  x=(lot['bounds'][0][0]+lot['bounds'][1][0])/2
  r=min(road,key=lambda q:abs(q[0]-x));s=1 if lot['id'].startswith(('W6','W7','W8'))else -1
  extra.extend([[r[0],r[1]+dy,r[2]-s*.8]for dy in (.60,1.80,3.1)])
 candidates={'outdoor-west':extra}
 for name,b in bounds.items():
  if name in prev.BOUNDS:continue
  a,c=np.array(b,float);q=[]
  for x in np.linspace(a[0]+.30,c[0]-.30,4):
   for z in np.linspace(a[2]+.30,c[2]-.30,4):
    for y in np.linspace(a[1]+.40,c[1]-.30,3):q.append([float(x),float(y),float(z)])
  candidates[name]=q
 allpts=pts+[p for seq in candidates.values()for p in seq]
 def textpts(p,vs):p.write_text(''.join(' '.join(map(str,q))+'\n'for q in vs))
 p=cap/'west-scout.txt';textpts(p,allpts);sc=cap/'west.scout';run([solver,'--scout',cap/'mixed.f32',cap,cap/'capture-sky.bin',p,sc,cap/'moving-native-triangles.txt']);s=np.loadtxt(sc).reshape(-1,3)
 require(len(s)==len(allpts),'scout count')
 write(out/'scout-receipt.json',{'positions':allpts,'scout':s.tolist(),'oldCount':116,'candidateCounts':{k:len(v)for k,v in candidates.items()}})
 require(np.all((s[:116,0]>.25)&(s[:116,1]<.30)),'old probe newly blocked')
 ix=list(range(116));off=116;newlabels=[]
 for name,q in candidates.items():
  target=46 if name=='outdoor-west'else 8
  chosen=select_farthest(q,s[off:off+len(q)],target,.30);ix.extend(off+j for j in chosen);newlabels.extend([name]*target);off+=len(q)
 pts=[allpts[i]for i in ix];labels=labels+newlabels;require(len(pts)==234 and len(labels)==234,'probe count limit')
 write(out/'selected-probes.json',{'positions':pts,'domain':labels,'scoutIndices':ix,'scout':s[ix].tolist()})
 p=cap/'west-points.txt';textpts(p,pts);raw=cap/'west-radiance.f32';start=time.monotonic();run([solver,cap/'mixed.f32',cap,cap/'capture-sky.bin',p,raw,64,32,128,4,cap/'moving-native-triangles.txt']);seconds=time.monotonic()-start
 A=np.fromfile(raw,'<f4').reshape(len(pts),32,64,4);require(np.isfinite(A).all()and A.min()>=0 and A.max()<65504,'radiance invalid')
 sh,E,Esh=projection(A);rep=[7,34,53,64,80,98,115,*range(116,162,7),*range(162,234,8)]
 rp=cap/'west-replicate.txt';textpts(rp,[pts[i]for i in rep]);rr=cap/'replicate.f32';run([solver,cap/'mixed.f32',cap,cap/'capture-sky.bin',rp,rr,64,32,256,4,cap/'moving-native-triangles.txt']);R=np.fromfile(rr,'<f4').reshape(len(rep),32,64,4);require(np.isfinite(R).all()and R.min()>=0,'replicate invalid')
 _,Er,_=projection(R);relative=np.linalg.norm(E[rep]-Er,axis=-1)/np.maximum(np.linalg.norm(Er,axis=-1),.02)
 z=gzip.compress(A.astype('<f2').tobytes(),6,mtime=0);(out/'west-neighborhood-radiance.bin.gz').write_bytes(z)
 r=dict(schema='yomichi/west-neighborhood-physical-pilot/1',sourceManifestSHA256=SOURCE,sourceTriangles=FACECOUNT,sourceArtSHA256=source['sourceArtSHA256'],sourceRegistrySHA256=source['registrySHA256'],inputDigest=info['inputDigest'],canonicalGeometry=info['canonicalGeometry'],mixedSHA256=sha((cap/'mixed.f32').read_bytes()),solverSHA256=sha(solver.read_bytes()),positions=pts,domains=labels,roomBounds=bounds,spp=128,bounces=4,traceSeconds=seconds,radianceShape=list(A.shape),radianceSHA256=sha(z),radianceRawSHA256=sha(gzip.decompress(z)),replicateSPP=256,independentReplicateIndices=rep,replicateRelativeL2Median=float(np.median(relative)),replicateRelativeL2P90=float(np.quantile(relative,.9)),replicateRelativeL2Max=float(relative.max()),SHProjectionAbsP95=float(np.quantile(abs(E-Esh),.95)),runtimeApproval=False)
 write(out/'west-neighborhood-probes.json',{'report':r,'irradianceSH9':sh.reshape(len(pts),27).tolist()});print(json.dumps({k:v for k,v in r.items()if k not in ('positions','domains')},indent=2),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();sp=p.add_subparsers(dest='cmd',required=True);a=sp.add_parser('stage');[a.add_argument(n,type=Path)for n in ('site','art','more','westdir','yarddir','loopdir','packer','solver','out')];b=sp.add_parser('capture');[b.add_argument(n,type=Path)for n in ('cap','solver','previous','out')];q=p.parse_args()
 if q.cmd=='stage':stage(q.site,q.art,q.more,q.westdir,q.yarddir,q.loopdir,q.packer,q.solver,q.out)
 else:capture(q.cap,q.solver,q.previous,q.out)
