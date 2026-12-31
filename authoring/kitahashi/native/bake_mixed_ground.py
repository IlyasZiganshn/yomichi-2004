"""Render the extra Kitahashi + courtyard receiver maps from exact mixed geometry.
The stored solar fraction is already both legacy and imported static visibility.
Multiply only independent dynamic occlusion in the shader. Runtime layer geometry
and header match the engine integration contract.
"""
from pathlib import Path
import argparse,gzip,json,struct,subprocess,time,hashlib
import numpy as np
from geometry_lock import optical_lock
from pack_mixed import oldD
D=Path(__file__).resolve().parent

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('dist',type=Path);p.add_argument('capture',type=Path);p.add_argument('out',type=Path);p.add_argument('--width',type=int,default=640);p.add_argument('--height',type=int,default=1536);p.add_argument('--solar',type=int,default=32);p.add_argument('--threads',type=int,default=3);q=p.parse_args();dist,cap,out=[x.resolve()for x in (q.dist,q.capture,q.out)];out.mkdir(exist_ok=True,parents=True);lock=json.loads((cap/'optical-lock.json').read_text());report=json.loads((cap/'capture-report.json').read_text());assert optical_lock(dist)['canonicalGeometry']==lock['canonicalGeometry'],'Re-bake authoritative scene before estimating new sun receiver geometry';W,H=q.width,q.height;V=np.frombuffer(gzip.decompress((dist/'scene.bin.gz').read_bytes()),dtype=oldD).reshape(-1,3);keep=V['flag'][:,0]!=-1;ids=np.cumsum(keep)-1
 # Original pump mesh is animated by these precise immutable triangle IDs in
 # render.js. No old moving fixture shadow stamped under a replacement position.
 oldIds=[i for i in range(204320,min(204392,len(keep))) if keep[i]];removed=[int(ids[i]) for i in oldIds];(out/'moving-native-triangles.txt').write_text(''.join(str(i)+'\n'for i in removed));t=time.monotonic();subprocess.run(['c++','-O3','-std=c++17','-pthread',D/'mixed_ground.cpp','-o',out/'mixed-ground'],check=True);proc=subprocess.run(list(map(str,[out/'mixed-ground',cap,out/'mixed-ground.raw',W,H,q.solar,q.threads,out/'moving-native-triangles.txt'])),check=True,capture_output=True,text=True);m=json.loads(proc.stdout.strip().splitlines()[-1]);raw=(out/'mixed-ground.raw').read_bytes();assert struct.unpack_from('<4I',raw)==(0x314d5359,W,H,2) and len(raw)==16+W*H*2*2;a=np.frombuffer(raw,'u1',offset=16).reshape(2,H,W,2);valid=a[...,1]>0;assert m['validReceivers']==int(valid.sum()) and m['partialTransmission']==int((valid&(a[...,0]>0)&(a[...,0]<255)).sum()) and np.all(a[~valid]==0);b=out/'mixed-ground.bin.gz';b.write_bytes(gzip.compress(raw,compresslevel=6,mtime=0));summ=[]
 for r in range(2):
  v=valid[r];shadow=a[r,:,:,0][v];z=-.30+1.10*(a[r,:,:,1][v].astype(float)-1)/254
  summ.append({'valid':int(v.sum()),'total':int(v.size),'fullSun':int((shadow==255).sum()),'umbra':int((shadow==0).sum()),'partial':int(((shadow>0)&(shadow<255)).sum()),'heightRange':[float(z.min()),float(z.max())]if z.size else None,'meanVisibility':float(shadow.mean()/255)if len(shadow) else None})
 data={'geometryDigest':report['geometryDigest'],'canonicalGeometry':lock['canonicalGeometry'],'lightingProfile':report.get('lightingProfile'),'noSkyDependence':'profile-bound direct-solar disk and physical opacity only; sky retained in exact source lock','width':W,'height':H,'layers':2,'regions':[{'layer':0,'name':'Kitahashi','u':'(z-4)/32','v':'(x-8)/60','boundsXZ':[8,4,68,36]},{'layer':1,'name':'Aki court / north','u':'(x+23)/38','v':'(z+74)/39','boundsXZ':[-23,-74,15,-35]}],'encoding':'RG8 red finite solar visibility; green zero invalid otherwise 1+round(254*(height+0.30)/1.10)','solarSamples':q.solar,'exactMovingNativeOldFaceIdsExcluded':oldIds,'nativeStaticAndGltfStaticIncluded':True,'dynamicModelsIncluded':False,'rawHash':hashlib.sha256(raw).hexdigest(),'sha256':sha(b),'bytes':b.stat().st_size,'seconds':round(time.monotonic()-t,2),'counters':m,'regionStats':summ,'productionABI':W==640 and H==1536};(out/'mixed-ground-report.json').write_text(json.dumps(data,indent=1));print(data)
if __name__=='__main__':main()
