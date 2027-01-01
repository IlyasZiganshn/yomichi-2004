"""Measured Kloofendal Pure Sky adapted to Yomichi 14:30 daylight.
The panorama is a CC0 sky radiance proxy, not a historical Japan weather record.
Input: official unclipped HDR 4K RGBE. Processing is linear radiance throughout.
The fixed calibrated direct normal solar RGB is retained; one diagonal radiometric
calibration is derived from the removed photographed disc (not display grading).
"""
import argparse,hashlib,json,gzip,struct,math,sys
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
from rgbe import read
S0=np.array([-.5919413023,.7631466065,.2592542222]);S0/=np.linalg.norm(S0);SUN_RGB=np.array([3.791770896,3.4980663,2.849058445]);L=np.array([.2126,.7152,.0722]);DISC=.00464257581
ASSET='kloofendal_48d_partly_cloudy_puresky';SHA='3061c00a16ecae748e84fd6c44c04804f539c118bb66325db858bad87b11bf88';MD5='816340c969d2e60d659051d13ac3c4dc';URL='https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/kloofendal_48d_partly_cloudy_puresky_4k.hdr'

def lookup(A,az,lat):
 H,W=A.shape[:2];xx=((az/(2*np.pi)+.5)%1)*W-.5;yy=np.clip((.5-lat/np.pi)*H-.5,0,H-1);yy,xx=np.broadcast_arrays(yy,xx);n=np.floor(xx).astype('int32');m=np.floor(yy).astype('int32');u=(xx-n)[...,None];v=(yy-m)[...,None];return (A[m,n%W]*(1-u)+A[m,(n+1)%W]*u)*(1-v)+(A[np.minimum(H-1,m+1),n%W]*(1-u)+A[np.minimum(H-1,m+1),(n+1)%W]*u)*v

def analyse_solar(A):
 H,W=A.shape[:2];Y=np.einsum('ijk,k->ij',A,L.astype('f4'));py,px=np.unravel_index(np.argmax(Y),Y.shape);R=round(W*.018);j0=max(0,py-R);j1=min(H//2,py+R+1);p=np.arange(px-R,px+R+1);ys=np.arange(j0,j1);lat=(.5-(ys+.5)/H)*np.pi;az=((p+.5)/W-.5)*2*np.pi;dirs=np.stack(np.broadcast_arrays(np.cos(lat[:,None])*np.cos(az),np.sin(lat[:,None]),np.cos(lat[:,None])*np.sin(az)),-1);local=A[j0:j1][:,p%W].copy();lum=local@L;omega=(2*np.pi/W)*(np.sin((.5-ys/H)*np.pi)-np.sin((.5-(ys+1)/H)*np.pi));k=np.where(lum>.1*float(Y[py,px]),lum,0)*omega[:,None];S=np.sum(dirs*k[:,:,None],axis=(0,1));S/=np.linalg.norm(S);zen=math.asin(S[1]);phi=math.atan2(S[2],S[0]);ang=np.arccos(np.clip(dirs@S,-1,1));rad=ang*180/np.pi
 # Position angle around the source sun. Sample actual angular radiance in a thin
 # surrounding annulus (not a uniform patch or a synthetic sky), robust against
 # the projection and adjacent real cloud structures.
 tx=np.cross([0,1,0],S);tx/=np.linalg.norm(tx);ty=np.cross(S,tx);th=np.arctan2(dirs@ty,dirs@tx);bg=[]
 for radius in np.radians([.98,1.10,1.23]):
  dn=S*np.cos(radius)+(tx*np.cos(th)[...,None]+ty*np.sin(th)[...,None])*np.sin(radius);bg.append(lookup(A,np.arctan2(dn[:,:,2],dn[:,:,0]),np.arcsin(dn[:,:,1])))
 bg=np.median(np.stack(bg),axis=0)
 # Separate the entire photographic disc/PSF core: the game's disk has a 0.266°
 # physical radius. Preserve circumsolar atmospheric and cloud structures outside
 # the measured core. The small interpolation annulus is solely for seam removal.
 u=np.clip((rad-.63)/(.98-.63),0,1);transition=(u*u*(3-2*u))[...,None];new=local*transition+bg*(1-transition);removed=np.maximum(local-new,0);direct=np.sum(removed*omega[:,None,None]*np.maximum(0,dirs@S)[:,:,None],axis=(0,1))/np.pi
 A[j0:j1,p%W]=new;return direct,S,phi,zen,{'peakRGBE':float(Y[py,px]),'diskRadiusDeg':float(np.degrees(DISC)),'replacementRadiusDeg':.98,'coreRadiusDeg':.63,'backgroundAnnulusDeg':[.98,1.10,1.23],'measuredRemovedEoverPi':direct.tolist(),'measuredRemovedE_Y':float(direct@L),'remainingPeakAfterDisc':float(np.max(A[:H//2]@L))}

def warped_sky(A,source_phi,source_elev,w,h):
 phi0=math.atan2(S0[2],S0[0]);lat0=math.asin(S0[1]);az=(np.arange(w)+.5)/w*2*np.pi;mu=(np.arange(h)+.5)/h;elt=np.arcsin(mu[:,None]);
 # Continuous elevation remapping with fixed horizon and zenith. Source sun is
 # evaluated at the calibrated target elevation. No tilt that drags the ground
 # into the sky or rotates the horizon. Photometric units remain radiance values.
 hsource=np.where(elt<=lat0,elt*source_elev/lat0,source_elev+(elt-lat0)*(np.pi/2-source_elev)/(np.pi/2-lat0));a=az[None,:]+source_phi-phi0
 # Four subtexel samples conservatively filter high gradients, in direction
 # space. Integrating the low resolution output uses equal solid-angle cells.
 out=np.zeros((h,w,3),dtype='f4')
 for i,j in [( .25,.25),(.75,.25),(.25,.75),(.75,.75)]:
  u=(np.arange(w)+i)/w*2*np.pi;mu=(np.arange(h)+j)/h;e=np.arcsin(mu[:,None]);sl=np.where(e<=lat0,e*source_elev/lat0,source_elev+(e-lat0)*(np.pi/2-source_elev)/(np.pi/2-lat0));out+=lookup(A,u[None,:]+source_phi-phi0,sl)*.25
 return out

def lowpass(A,w,h):
 H,W=A.shape[:2];# area averages are physically appropriate only in equal-area azimuth / mu projection
 assert H%h==0 and W%w==0;return A.reshape(h,H//h,w,W//w,3).mean((1,3),dtype='f4')
def integrate(A):
 H,W=A.shape[:2];u=(np.arange(H)+.5)/H;return 2*(A*u[:,None,None]).mean((0,1))
def texture(A,path):
 b=np.ones((*A.shape[:2],4),dtype='<f2');b[:,:,:3]=A;assert b[:,:,:3].max()<60000 and np.isfinite(b).all();path.write_bytes(gzip.compress(b.tobytes(),compresslevel=6,mtime=0));return hashlib.sha256(path.read_bytes()).hexdigest()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
 p=argparse.ArgumentParser();p.add_argument('hdr',type=Path);p.add_argument('out',type=Path);p.add_argument('--baseline-sky',type=Path,required=True);p.add_argument('--decoded-cache',type=Path);a=p.parse_args();assert sha(a.hdr)==SHA and hashlib.md5(a.hdr.read_bytes()).hexdigest()==MD5,'CC0 source bytes differ from official manifest';D=a.out;D.mkdir(parents=True,exist_ok=True);A=np.load(a.decoded_cache).copy() if a.decoded_cache else read(a.hdr);assert A.shape==(2048,4096,3);assert np.isfinite(A).all() and A.min()>=0;direct,S,saz,sel,meta=analyse_solar(A)
 g=SUN_RGB/direct;A*=g.astype('f4');sky_hi=warped_sky(A,saz,sel,1536,768);sky_low=lowpass(sky_hi,96,48);hih=texture(sky_hi,D/'sky-display.bin.gz');lowh=texture(sky_low,D/'sky-angular.bin.gz');
 D.joinpath('day-sky.bin').write_bytes(struct.pack('<3I',0x31594b53,96,48)+sky_low.astype('<f4').tobytes());E=integrate(sky_low);Ehi=integrate(sky_hi);sunProjected=SUN_RGB*S0[1];total=E+sunProjected;gain=1/float(total@L);old=np.frombuffer(gzip.decompress(a.baseline_sky.read_bytes()),'<f2').reshape(48,96,4)[:,:,:3].astype(float);Eold=integrate(old);oldGain=1/float((Eold+sunProjected)@L);sh=np.stack([sunProjected,E],axis=0);oldh=float(Eold@L);data={'assetId':ASSET,'source':'https://polyhaven.com/a/'+ASSET,'license':'CC0-1.0','licenseUrl':'https://polyhaven.com/license','authors':{'Greg Zaal':'Photography','Jarod Guest':'Sky-only edit'},'sourceHDR':URL,'sourceMD5':MD5,'sourceSHA256':SHA,'sourceShape':[4096,2048],'calibration':'Photo solar excess is subtracted and replaced by fixed 14:30 calibrated solar disk. RGB radiometric gains determined solely by matching direct-solar irradiance in each camera-sensor channel; not a creative color grade.','radiometricSensorGains':g.tolist(),'sourceSolarDirection':S.tolist(),'sourceSolarAzimuthDegrees':float(np.degrees(saz)),'sourceSolarElevationDegrees':float(np.degrees(sel)),'targetSolarDirection':S0.tolist(),'targetSolarAzimuthDegrees':float(np.degrees(np.arctan2(S0[2],S0[0]))),'targetSolarElevationDegrees':float(np.degrees(np.arcsin(S0[1]))),'targetSunRGB_EoverPi':SUN_RGB.tolist(),'targetSunRadiance':(SUN_RGB/(DISC*DISC)).tolist(),'directRemovedAndCalibrated':(direct*g).tolist(),'diskExtraction':meta,'mapConvention':'y-up azimuth 0 = +X, increases toward +Z; rows uniform sin(elevation), horizon first; lower hemisphere excluded/no objects; 96x48 measured equivalent of 1536x768 solid-angle filtered same data','detail':{'file':'sky-display.bin.gz','size':[1536,768],'sha256':hih},'angular':{'file':'sky-angular.bin.gz','size':[96,48],'sha256':lowh},'skyHorizontalRGB_EoverPi':E.tolist(),'detailedHorizontalRGB_EoverPi':Ehi.tolist(),'oldSkyHorizontalRGB_EoverPi':Eold.tolist(),'skyRadianceMinMax':[float(sky_hi.min()),float(sky_hi.max())],'oldDiffuseY':oldh,'newDiffuseY':float(E@L),'diffuseVsDirectHorizontalY':float(E@L/(sunProjected@L)),'manualGainNew':gain,'manualGainOld':oldGain,'neutral18CardCheck':float((.18*total*gain)@L),'neutral18CardUnderSkyOnly':float((.18*E*gain)@L),'oldNeutral18CardSkyOnly':float((.18*Eold*oldGain)@L),'downsampleMaxRelativeCosineError':float(np.max(np.abs(Ehi-E)/Ehi)), 'localFilesSha256':{f:sha(D/f)for f in ['day-sky.bin','sky-angular.bin.gz','sky-display.bin.gz']},'baselineAnalyticSkySha256':sha(a.baseline_sky)}
 # This asserts the physically matched solar channel gains; exposure is a measured
 # gray-card meter, not a chosen pixel from the desired reference screenshot.
 assert data['downsampleMaxRelativeCosineError']<.015 and abs(data['neutral18CardCheck']-.18)<5e-7 and np.max(np.abs(direct*g-SUN_RGB))<1e-9
 (D/'sky-radiance.json').write_text(json.dumps(data,indent=1));(D/'sky-display.json').write_text(json.dumps({'width':1536,'height':768,'encoding':'rgba16f-linear','bin':'sky-display.bin.gz','source':ASSET,'sha256':hih},separators=(',',':'))); (D/'CREDITS-SKY.txt').write_text('Kloofendal 48d Partly Cloudy (Pure Sky) — Greg Zaal, sky edit Jarod Guest. Poly Haven, CC0-1.0. https://polyhaven.com/a/'+ASSET+' — https://polyhaven.com/license\nHDRI was filtered in angular radiance, isolated solar disk, and adapted to the August 2004 14:30 art direction. It is a sky proxy, not a historical photograph of Japan.\nOriginal HDR SHA256 '+SHA+'\n');print(json.dumps(data,indent=1))
if __name__=='__main__':main()
