"""Recalculate legacy receivers on the exact mixed BVH. Leaves the immutable
published build alone. Requires output of bake_district.py for *same* dist.
Ship colour fields only after measured seam and visual verification.
"""
import os,sys,json,struct,gzip,subprocess,time,hashlib,collections
import numpy as np
from pathlib import Path
from pack_mixed import oldD
from shared_receivers import reconcile
HERE=Path(__file__).resolve().parent
jd=np.dtype([('id','<i4'),('side','<i4'),('u','<f4'),('v','<f4')]);
def main(d,cap,out):
 d,cap,out=map(lambda x:Path(x).resolve(),[d,cap,out]);out.mkdir(exist_ok=True,parents=True);spp=int(os.getenv('YOMI_LEGACY_SPP','96'));threads=int(os.getenv('YOMI_THREADS','3'));nphase=int(os.getenv('YOMI_LP_PHASE','7114'));t=time.monotonic();raw=lambda p:gzip.decompress((d/p).read_bytes());V=np.frombuffer(raw('scene.bin.gz'),oldD).reshape(-1,3);N=len(V);pos=V['p'].mean(1);flags=V['flag'][:,0];retained=flags!=-1;key=json.loads((cap/'capture-input.json').read_text());assert retained.sum()==key['byModel']['legacy'];ix=np.cumsum(retained)-1;active=retained&(flags!=1);front=np.flatnonzero(active);back=np.flatnonzero(active&(flags==2)); f=np.frombuffer(raw('light.bin.gz'),'<f4').reshape(-1,4).copy();b=np.frombuffer(raw('leaf-back.bin.gz'),'<f2').reshape(-1,4).copy();assert len(f)==len(b)==N;f[~active]=0;b[~(active&(flags==2))]=0
 atlas=raw('surface-field.bin.gz');magic,n,k,S,cols=struct.unpack_from('<5I',atlas);assert n==N and S==14 and cols==64;allids=np.frombuffer(atlas,'<u4',k,20);oldA=np.frombuffer(atlas,'<f2',offset=20+4*k).reshape(-1,S*cols,4);keep=active[allids];ids=allids[keep];ii,jj=np.where(np.indices((S,S)).sum(0)<=S-1);nsp=len(ii);ajax=np.repeat(ix[ids],nsp);J=np.zeros(len(front)+len(back)+len(ajax),dtype=jd);J['id']=np.r_[ix[front],ix[back],ajax];J['side']=np.r_[np.ones(len(front)),np.full(len(back),-1),np.ones(len(ajax))];J['u'][:len(front)+len(back)]=-1;J['u'][len(front)+len(back):]=np.tile(.00025+.99925*jj/(S-1),len(ids));J['v'][len(front)+len(back):]=np.tile(.00025+.99925*ii/(S-1),len(ids));J.tofile(out/'jobs.bin')
 if os.getenv('YOMI_REPACK_ONLY')=='1':
  # Repacking is only permitted after an exact completed run of the same scene.
  prior=json.loads((out/'legacy-field-report.json').read_text());assert prior['inputDigest']==key['inputDigest'] and prior['directionsPerReceiver']==spp and prior['positions']==len(J) and (out/'fields.raw').stat().st_size==len(J)*16
 else:
  subprocess.run(['c++','-O3','-std=c++17','-pthread',HERE/'legacy_receiver.cpp','-o',out/'legacylight'],check=True);print('Aki receiver jobs:',len(front),len(back),len(ids),'atlas triangles,',len(J),'total receivers',len(J)*spp,'paths',flush=True);subprocess.run(list(map(str,[out/'legacylight',cap,out/'jobs.bin',out/'fields.raw',spp,threads,nphase])),check=True)
 z=np.fromfile(out/'fields.raw','<f4').reshape(-1,4);assert len(z)==len(J) and np.isfinite(z).all() and z.min()>=0 and z.max()<65504;L=z[:len(front)];B=z[len(front):len(front)+len(back)];NF=z[len(front)+len(back):].reshape(len(ids),nsp,4);weld=reconcile(V['p'],ids,S,ii,jj,NF);old=f[front,:3].copy();f[front]=L;b[back]=B;gz=lambda p,s:(out/p).write_bytes(gzip.compress(s,compresslevel=6,mtime=0));gz('light.bin.gz',f.astype('<f4').tobytes());gz('leaf-back.bin.gz',b.astype('<f2').tobytes());K=len(ids);A=np.ones((((K+cols-1)//cols)*S,cols*S,4),'<f2');
 for i in range(K):
  iy,ixx=divmod(i,cols);p=A[iy*S:iy*S+S,ixx*S:ixx*S+S,:3];p[ii,jj]=NF[i,:,:3];off=(ii+jj<S-1);p[S-1-ii[off],S-1-jj[off]]=NF[i,off,:3]
  # At the diagonal a GPU bilinear sample also sees one texel *outside* the
  # triangle. Extrapolate that guard row from the two shared edge samples and
  # the interior sample so bilinear exactly recovers edge-linear interpolation.
  # The padding is allowed signed FP16, never itself a physical light sample.
  for xx in range(S-1):
   yy=S-2-xx;p[yy+1,xx+1]=p[yy+1,xx].astype('f4')+p[yy,xx+1].astype('f4')-p[yy,xx].astype('f4')
 gz('surface-field.bin.gz',struct.pack('<5I',magic,N,K,S,cols)+ids.astype('<u4').tobytes()+A.tobytes());report={'technique':'Metric surface irradiance from sourced mixed-scene materials, same four-bounce capture BVH, first surface direct solar kept separate, unchanged source triangle ID addresses.','inputDigest':key['inputDigest'],'lightingProfile':key.get('lightingProfile'),'allRetainedNonGlassReintegrated':True,'legacyFacesOriginal':N,'legacyFacesRetained':int(retained.sum()),'frontFacesReintegrated':len(front),'backFacesReintegrated':len(back),'spatialReceivers':len(ids),'directionsPerReceiver':spp,'positions':len(J),'paths':len(J)*spp,'seconds':(prior.get('seconds',0) if os.getenv('YOMI_REPACK_ONLY')=='1'else round(time.monotonic()-t,2)),'sharedBoundaryIntegration':weld,'oldVsNewMedianAbsRGB':np.median(abs(old-L[:,:3]),axis=0).tolist(),'oldVsNew95AbsRGB':np.percentile(abs(old-L[:,:3]),95,axis=0).tolist(),'hashes':{p:hashlib.sha256((out/p).read_bytes()).hexdigest() for p in ['light.bin.gz','leaf-back.bin.gz','surface-field.bin.gz']}};(out/'legacy-field-report.json').write_text(json.dumps(report,indent=1));print(report,flush=True)
if __name__=='__main__':main(*sys.argv[1:4])
