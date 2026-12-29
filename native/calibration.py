"""Exposure key from the original angular daylight, no hand-selected screen pixels."""
from pathlib import Path
import numpy as np
A=np.fromfile(Path(__file__).with_name('day-sky.bin'),offset=12,dtype='<f4').reshape(48,96,3).astype(float)
mu=(np.arange(48)+.5)/48;sky=2*(A*mu[:,None,None]).mean(axis=(0,1)); sun=np.array([3.791770896,3.4980663,2.849058445])*.7631466065
Y=np.dot([.2126,.7152,.0722],sun+sky);g=1/Y
print('cosine sky integral / π:',sky,'projected sun:',sun,'gray incident Y:',Y,'camera scalar:',g)
def encode(x):return 12.92*x if x<.0031308 else 1.055*x**(1/2.4)-.055
for rho in [.03,.06,.18,.5,.9]:
 print('dry neutral card reflectance %.2f'%rho, 'luminance before calibration:',round(rho*Y,4),'neutral srgb (18% card check):',round(255*encode(min(1.,rho))))
assert abs(g-.2469419)<1e-5
