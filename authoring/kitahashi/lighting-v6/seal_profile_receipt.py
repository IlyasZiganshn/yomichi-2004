#!/usr/bin/env python3
"""Independently bind the actual staged rendering inputs to one exact native optical profile.
After native installers and mixed SUN6 append, never use pre-existing receipt from another mode.
No modify/copy except writing requested receipt. Source registry validation from native geometry_lock.
"""
from pathlib import Path
import argparse,gzip,hashlib,json,struct,sys,math
D=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_text())
def receipt(stage,authored,bake,native,contact=None,fine=None):
 s,a,b,n=map(Path,[stage,authored,bake,native]);sys.path.insert(0,str(n));from geometry_lock import optical_lock
 q=load(a/'lighting-profile.json');profile=sha(a/'lighting-profile.json');assert q['kind'] in ('day','evening','night') and sha(s/'lighting-profile.json')==profile
 r=load(b/'main/capture-report.json');lock=load(b/'main/optical-lock.json');actual=optical_lock(a)
 assert actual['canonicalGeometry']==lock['canonicalGeometry']==r['canonicalGeometry'] and actual['components']['lightingProfile']['sourceSHA256']==r['lightingProfile']['sourceSHA256']==profile
 static_components={k:v for k,v in actual['components'].items() if k not in ('sky','lightingProfile','skyDisplay','skyDisplayLayout')}
 static_geometry=hashlib.sha256(json.dumps(static_components,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
 assert r['lightingProfile']['kind']==q['kind'] and r['lightingProfile']['radianceScale']==q['radianceScale'] and r['skyHash']==q['skyAngularSHA256']
 assert all(sha(s/f)==sha(a/f) for f in ['sky-angular.bin.gz','sky-display.bin.gz','sky-display.json','sky-radiance.json'])
 assert sha(s/'sky-angular.bin.gz')==q['skyAngularSHA256'] and sha(s/'sky-display.bin.gz')==q['skyDisplaySHA256']
 for name,x in r['sha256'].items():assert sha(b/'main'/name)==x,f'bad main capture {name}'
 solver=load(b/'native-solver-report.json');assert solver['status']=='PASS'
 source_root=n.parents[2]
 for name,h in solver['source'].items():assert sha(source_root/name)==h,'different native solver source '+name
 for name,h in solver['executables'].items():assert sha(b/name)==h,'different native solver binary '+name
 digest=r['geometryDigest'];assert r['samples']>=64 and r['halfFloatOK'] and r['primaryPaths']>0
 files={}
 def exact(src,rel,expected):
  assert sha(src)==expected==sha(s/rel),f'profile mismatch: {rel}';files[rel]=expected
 legacy=b/'legacy'
 if fine:
  fine=Path(fine);proof=load(fine/'independent-receipt.json');assert proof['status']=='PASS' and proof['inputDigest']==digest and proof['fineFieldSHA256']==sha(fine/'shipping-legacy/surface-field.bin.gz')
  legacy=fine/'shipping-legacy'
 leg=load(legacy/'legacy-field-report.json');assert leg['inputDigest']==digest
 if fine:assert leg['fineWallAtlas']['acceptedTriangleCount']>0 and proof['acceptedTriangles']==leg['fineWallAtlas']['acceptedTriangleCount']
 for f,h in leg['hashes'].items():exact(legacy/f,f,h)
 assert {'light.bin.gz','leaf-back.bin.gz','surface-field.bin.gz'}<=files.keys()
 c=load(b/'compat/compat-report.json');assert c['nativeCaptureDigest']==digest and c['captureSkyHash']==r['skyHash'] and c['canonicalGeometry']==r['canonicalGeometry']
 for f,h in c['sha256'].items():exact(b/'compat'/f,f,h)
 files['dc-ggx.bin.gz']=sha(s/'dc-ggx.bin.gz');assert files['dc-ggx.bin.gz']==c['DFG_Unchanged_GeometryIndependent']
 assert {'probe.json','probe.bin.gz','rough-ibl.bin.gz','rolling/rail-field.bin.gz','rolling/rail-sun-volume.bin.gz'}<=files.keys()
 g=load(b/'legacy-sun/ground-report.json');m=load(b/'mixed-sun/mixed-ground-report.json');assert g['geometryDigest']==m['geometryDigest']==digest and m['canonicalGeometry']==r['canonicalGeometry'] and m['productionABI'] and g['staticImportedCasters']==0
 if q['kind']!='day':assert g['originallyValidAndUnchanged']==0,'stale old solar samples in different sun mode'
 old=b/'legacy-sun/ground-receivers.bin.gz';mix=b/'mixed-sun/mixed-ground.bin.gz';assert sha(old)==g['sha256'] and sha(mix)==m['sha256'];oldRaw=gzip.decompress(old.read_bytes());mixedRaw=gzip.decompress(mix.read_bytes());assert hashlib.sha256(mixedRaw).hexdigest()==m['rawHash']
 assert struct.unpack_from('<3I',oldRaw)==(0x354e5553,640,1536) and struct.unpack_from('<4I',mixedRaw)==(0x314d5359,640,1536,2)
 finalGround=s/'imports/ground-receivers.bin.gz';assert gzip.decompress(finalGround.read_bytes())==struct.pack('<3I',0x364e5553,640,1536)+oldRaw[12:]+mixedRaw[16:];files['imports/ground-receivers.bin.gz']=sha(finalGround)
 assert sha(s/'imports/mixed-ground-report.json')==sha(b/'mixed-sun/mixed-ground-report.json')
 i=load(s/'imports/irradiance.json');raw=load(b/'main/irradiance.json');assert i['inputDigest']==raw['inputDigest']==digest and i['positions']==raw['positions'] and i['sh9']==raw['sh9']
 assert i['radiance']['sourceSha256']==r['sha256']['reflections.bin.gz'] and i['radiance']['bin']=='district-specular.bin.gz' and i['radiance']['sha256']==sha(s/'imports/district-specular.bin.gz');files['imports/irradiance.json']=sha(s/'imports/irradiance.json');files['imports/district-specular.bin.gz']=i['radiance']['sha256']
 d=load(s/'imports/placements.json');assert 'surfaceGI'not in d
 if contact:
  contact=Path(contact);meta=load(contact/'contact-atlas.json');guard=load(contact/'guard-report.json');assert meta['inputDigest']==guard['inputDigest']==digest and meta['canonicalGeometry']==guard['canonicalGeometry']==r['canonicalGeometry'];assert meta['guardReceiptSHA256']==sha(contact/'guard-report.json') and guard['validTexels']>0
  for f in ['contact-atlas.json','contact-atlas.bin.gz']:exact(contact/f,'imports/'+f,sha(contact/f))
  assert d['contactAtlas']=={'url':'contact-atlas.json','sha256':files['imports/contact-atlas.json']}
 else:assert 'contactAtlas'not in d,'contact atlas requires accepted physical heldout receipt'
 return {'version':1,'status':'PASS','profileSHA256':profile,'kind':q['kind'],'nativeInputDigest':digest,'canonicalGeometry':r['canonicalGeometry'],'staticGeometrySHA256':static_geometry,'contactAtlasAccepted':bool(contact),'nativeFineWallsAccepted':bool(fine),'nativeFineWallsReportSHA256':sha(fine/'native-wall-report.json') if fine else None,'nativeReports':{str(f.relative_to(b)):sha(f)for f in [b/'native-solver-report.json',b/'main/capture-report.json',b/'main/optical-lock.json',b/'legacy/legacy-field-report.json',b/'compat/compat-report.json',b/'legacy-sun/ground-report.json',b/'mixed-sun/mixed-ground-report.json']},'files':files}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('stage',type=Path);p.add_argument('authored',type=Path);p.add_argument('bake',type=Path);p.add_argument('output',type=Path);p.add_argument('--native-dir',type=Path,default=D.parent/'native');p.add_argument('--contact',type=Path);p.add_argument('--fine-walls',type=Path);a=p.parse_args();r=receipt(a.stage,a.authored,a.bake,a.native_dir,a.contact,a.fine_walls);assert not a.output.exists();a.output.write_text(json.dumps(r,indent=2)+'\n');print('Exact physical profile receipt',r['kind'],r['nativeInputDigest'],sha(a.output))
