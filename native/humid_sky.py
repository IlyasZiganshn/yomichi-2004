"""Clear-sky radiance generator, original implementation (E/π authoring units).
Preetham, Shirley, Smits, SIGGRAPH 1999, App. A. Values are a scene model, not historical weather observations.
Use example: python humid_sky.py out/day-sky.bin [--turbidity 3.6 --direct-lux 88000].
Same sky must be used for the visible background, reflected light, transmission, native solve and CPU reference.
"""
import argparse, struct, sys, math
from pathlib import Path
import numpy as np
ap=argparse.ArgumentParser();ap.add_argument('out');ap.add_argument('--turbidity',type=float,default=3.6);ap.add_argument('--direct-lux',type=float,default=88000);args=ap.parse_args()
T=args.turbidity;normalLux=args.direct_lux
assert 2<=T<=6 and normalLux>0
S=np.array([-.5919413,.7631466,.2592542]);sun=np.array([3.791770896,3.4980663,2.849058445]);luma=np.array([.2126,.7152,.0722]);th=math.acos(S[1]);I=np.array([th**3,th**2,th,1])
XY=[np.array([[.00165,-.00374,.00208,0],[-.02902,.06377,-.03202,.00394],[.11693,-.21196,.06052,.25885]]),np.array([[.00275,-.00610,.00316,0],[-.04214,.08970,-.04153,.00516],[.15346,-.26756,.06670,.26688]])]
Yz=1000*((4.0453*T-4.9710)*math.tan((4/9-T/120)*(math.pi-2*th))-.2155*T+2.4192)
zx,zy=[np.array([T*T,T,1])@k@I for k in XY]
co=[(.1787*T-1.4630,-.3554*T+.4275,-.0227*T+5.3251,.1206*T-2.5771,-.0670*T+.3703),(-.0193*T-.2592,-.0665*T+.0008,-.0004*T+.2125,-.0641*T-.8989,-.0033*T+.0452),(-.0167*T-.2608,-.0950*T+.0092,-.0079*T+.2102,-.0441*T-1.6537,-.0109*T+.0529)]
mu=(np.arange(48)+.5)/48;az=(np.arange(96)+.5)/96*2*np.pi;y=mu[:,None];si=np.sqrt(1-y*y);dot=si*np.cos(az)*S[0]+y*S[1]+si*np.sin(az)*S[2];g=np.arccos(np.clip(dot,-1,1))
def F(cosZ,ang,co):
 A,B,C,D,E=co
 return (1+A*np.exp(B/np.maximum(.004,cosZ)))*(1+C*np.exp(D*ang)+E*np.cos(ang)**2)
Y,x,yC=[z*F(y,g,k)/F(1,th,k)for z,k in zip((Yz,zx,zy),co)]
xyz=np.stack((x*Y/yC,Y,(1-x-yC)*Y/yC),axis=2)
rgb=np.maximum(0,xyz@np.array([[3.2406,-1.5372,-.4986],[-.9689,1.8758,.0415],[.0557,-.2040,1.0570]]).T)*((sun@luma)*math.pi/normalLux)
E=(rgb*y[...,None]).mean((0,1))*2;Yr=(E+sun*S[1])@luma;out=Path(args.out);out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(struct.pack('<III',0x31594b53,96,48)+rgb.astype('<f4').tobytes());print('modeled zenith cd/m2',Yz,'direct normal lux',normalLux,'diffuse horizontal lux',E@luma*normalLux/(sun@luma),'integrated sky E/pi',E,'gray key',1/Yr,'far sky',rgb[19,71], 'luma(Y) ref',Yr)
