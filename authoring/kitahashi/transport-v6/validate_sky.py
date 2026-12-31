"""Read-only validation of the actual source-locked photometric daylight.
No external data download, no tone map, no synthetic sun, no scene render.
"""
from pathlib import Path
import argparse,gzip,hashlib,json,math,re
import numpy as np
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sky(path,W,H):
 raw=gzip.decompress(path.read_bytes());assert len(raw)==W*H*8
 a=np.frombuffer(raw,'<f2').reshape(H,W,4).astype(np.float64)
 assert np.isfinite(a).all() and np.min(a[...,:3])>=0
 mu=(np.arange(H)+.5)/H;E=2*np.mean(a[...,:3]*mu[:,None,None],axis=(0,1))
 return E,a[...,:3]
def validate(D,source):
 D=Path(D);source=Path(source);p=json.loads((D/'sky-radiance.json').read_text());d=json.loads((D/'sky-display.json').read_text())
 assert p['license']=='CC0-1.0' and p['sourceSHA256']=='3061c00a16ecae748e84fd6c44c04804f539c118bb66325db858bad87b11bf88'
 assert sha(D/'sky-angular.bin.gz')==p['angular']['sha256'] and sha(D/d['bin'])==p['detail']['sha256']==d['sha256']
 L,a=sky(D/'sky-angular.bin.gz',96,48);H,b=sky(D/d['bin'],d['width'],d['height'])
 discrepancy=float(np.max(abs(L-H)/np.maximum(H,1e-9)));assert discrepancy<.002,(L,H)
 native=source.read_text()
 s=np.asarray([float(x)for x in re.search(r'constexpr V defaultSunDir=\{([^}]+)\}',native).group(1).replace('f','').split(',')]);s/=np.linalg.norm(s)
 E=np.asarray([float(x)for x in re.search(r'constexpr V defaultSunEoverPi=\{([^}]+)\}',native).group(1).replace('f','').split(',')])
 radius=float(re.search(r'constexpr float defaultDiscRadius=([0-9.]+)f',native).group(1))
 assert np.max(abs(s-p['targetSolarDirection']))<1e-6 and np.max(abs(E-p['targetSunRGB_EoverPi']))<1e-6 and abs(math.degrees(radius)-.266)<.0001
 # Sky disc has been removed: even peak remaining angular radiance far
 # below the explicitly separate calibrated physical solar-disk radiance.
 disc=E/(math.sin(radius)**2);ratio=float(np.max(b.max(axis=(0,1))/disc));assert ratio<.01
 return {'source':p['source'],'sourceSHA256':p['sourceSHA256'],'license':p['license'],'angularSHA256':sha(D/'sky-angular.bin.gz'),'displaySHA256':sha(D/d['bin']),'independentAngularHorizontalEoverPiRGB':L.tolist(),'independentDisplayHorizontalEoverPiRGB':H.tolist(),'maxRelativeCosineError':discrepancy,'sunDirection':s.tolist(),'sunEoverPi':E.tolist(),'sunAngularRadiusDegrees':math.degrees(radius),'remainingSkyPeakOverSeparateSunDisk':ratio,'fullPenumbraWidthMetersAtOccluderSeparation':{str(x):2*x*math.tan(radius)for x in [.1,1,5,10]},'nightPolicy':'Separate real astronomical/night-sky source and geometry-locked night transport; do not display stars in daylight or reuse day GI for a dark sky.'}
if __name__=='__main__':
 q=argparse.ArgumentParser();q.add_argument('sky',type=Path);q.add_argument('native',type=Path);q.add_argument('--out',type=Path);a=q.parse_args();r=validate(a.sky,a.native);s=json.dumps(r,indent=2);print(s)
 if a.out:a.out.write_text(s+'\n')
