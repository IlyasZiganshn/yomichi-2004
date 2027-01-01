"""Restore the original area's sub-pixel solar visibility on retained native geometry.
No new imported shadows are stamped here: those use the engine's independent viewport.
Computed in staging, replacing only samples invalidated after scene surgery.
"""
from pathlib import Path
import gzip,struct,json,sys,os,shutil,subprocess,hashlib,time
import numpy as np
from pack_mixed import FACE
D=Path(__file__).resolve().parent

def main(dist,cap,out):
 dist,cap,out=map(lambda q:Path(q).resolve(),[dist,cap,out]);out.mkdir(parents=True,exist_ok=True);q=json.loads((cap/'capture-input.json').read_text());N=q['byModel']['legacy'];t=time.monotonic();K=int(os.getenv('YOMI_SUN_SPP','24'));threads=int(os.getenv('YOMI_THREADS','3'))
 # This is a contiguous *named* prefix, never nearest geometry or an unrelated
 # earlier build. Keep the same material IDs and exact decoded textures.
 for f,stride in [('mixed.f32',48),('face-info.bin',FACE.itemsize)]:
  with (cap/f).open('rb') as old:(out/f).write_bytes(old.read(N*stride))
 F=np.memmap(out/'face-info.bin',mode='r',dtype=FACE);mx=int(max(F['mi']))+1;src=cap/'optical-materials.bin';
 with src.open('rb')as f:
  h,M,I,nt=struct.unpack('<4I',f.read(16));mats=f.read(M*248);L=0
  for i in range(mx):
   for slot in range(4):L=max(L,struct.unpack_from('<i',mats,i*248+88+slot*40)[0]+1)
  with (out/'optical-materials.bin').open('wb')as o:
   o.write(struct.pack('<4I',h,mx,L,N)+mats[:mx*248]);
   for i in range(L):
    dim=f.read(8);w,h=struct.unpack('<2I',dim);o.write(dim+f.read(w*h*4))
 shutil.copyfile(cap/'capture-sky.bin',out/'capture-sky.bin');
 if (cap/'lighting-profile.bin').exists():shutil.copyfile(cap/'lighting-profile.bin',out/'lighting-profile.bin')
 raw0=gzip.decompress((dist/'ground-sun.bin.gz').read_bytes());raw1=gzip.decompress((dist/'imports/ground-receivers.bin.gz').read_bytes());profile=q.get('lightingProfile');day=np.array([-.5919413022675578,.7631466064581747,.2592542221857912]);sameSun=bool(not profile or (np.max(abs(np.array(profile['solarDirection'])-day))<1e-7 and abs(profile['solarDiskRadiusRad']-.00464257581)<1e-8))
 if profile:raw1=raw1[:12]+bytes(len(raw1)-12) # V6 fresh geometry/profile: retain source reference, NEVER stale solar visibility
 (out/'original.raw').write_bytes(raw0);(out/'masked.raw').write_bytes(raw1);subprocess.run(['c++','-std=c++17','-O3','-pthread',D/'rebuild_ground.cpp','-o',out/'rebuild-ground'],check=True);subprocess.run(list(map(str,[out/'rebuild-ground',out,out/'masked.raw',out/'original.raw',out/'fresh.raw',K,threads])),check=True);new=(out/'fresh.raw').read_bytes();assert len(new)==len(raw1);a=np.frombuffer(raw0,'u1',offset=12).reshape(-1,2);b=np.frombuffer(raw1,'u1',offset=12).reshape(-1,2);c=np.frombuffer(new,'u1',offset=12).reshape(-1,2);originallyValid=b[:,1]>0;now=(~originallyValid)&(c[:,1]>0);assert np.array_equal(c[originallyValid],b[originallyValid]);delta=np.abs(c[now,0].astype(int)-a[now,0].astype(int));outf=out/'ground-receivers.bin.gz';outf.write_bytes(gzip.compress(new,compresslevel=6,mtime=0));report={'geometryDigest':q['inputDigest'],'lightingProfile':profile,'sameHistoricalSolarDirectionAndDisk':sameSun,'allLegacyReceiverVisibilityRecomputed':bool(profile),'legacyTriangles':int(N),'spp':K,'originallyValidAndUnchanged':int(originallyValid.sum()),'physicallyRestored':int(now.sum()),'missingNoPavement':int((c[:,1]==0).sum()),'over10pctDifferentFrom5c':int((delta>25).sum()),'staticImportedCasters':0,'bytes':outf.stat().st_size,'sha256':hashlib.sha256(outf.read_bytes()).hexdigest(),'seconds':round(time.monotonic()-t,2)};(out/'ground-report.json').write_text(json.dumps(report,indent=1));print(report)
if __name__=='__main__':main(*sys.argv[1:4])
