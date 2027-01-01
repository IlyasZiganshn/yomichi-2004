import numpy as np,json
from pathlib import Path
r=np.random.default_rng(20040816);N=1000000;c=r.uniform(0,1,(N,1));tau=r.uniform(0,.25,(N,1));ior=1.5;ct=np.sqrt(1-(1-c*c)/ior**2);f=.5*((c-ior*ct)/(c+ior*ct))**2+.5*((ior*c-ct)/(ior*c+ct))**2;a=np.exp(-tau/ct);den=1-f*f*a*a;R=f+(1-f)**2*f*a*a/den;T=(1-f)**2*a/den
background=r.uniform(0,16,(N,3));refl=r.uniform(0,16,(N,3))*R;direct=r.uniform(0,3,(N,3))*R
exact=background*T+refl+direct
# Actual two operations in RGBA16F: destination attenuated and rounded, then
# reflection added and rounded. Premium single pass RGB is premultiplied
# emitted/reflected radiance, alpha is 1-T; same physical equation one blend.
dst=background.astype(np.float16).astype(np.float64)
two=((dst*T).astype(np.float16).astype(float)+refl+direct).astype(np.float16).astype(float)
one=(dst*(1-(1-T))+refl+direct).astype(np.float16).astype(float)
reference=dst*T+refl+direct
err2=abs(two-reference);err1=abs(one-reference)
out={'cases':N,'FresnelIOR':ior,'RplusTMax':float((R+T).max()),'Rmin':float(R.min()),'Tmin':float(T.min()),'Tmax':float(T.max()),'float64EquationMaxAbs':float(abs((dst*T+refl+direct)-(dst*(1-(1-T))+refl+direct)).max()),'HDR16FTwoPassErrorP99':float(np.quantile(err2,.99)),'HDR16FOnePassErrorP99':float(np.quantile(err1,.99)),'oneVsTwoAbsP99':float(np.quantile(abs(one-two),.99)),'oneVsTwoMaxAbs':float(abs(one-two).max()),'scope':'Mathematical/half-float reference only; actual GPU blend, visual and Windows compilation QA remain required.'}
assert out['RplusTMax']<=1+1e-12 and out['float64EquationMaxAbs']<1e-12 and out['HDR16FOnePassErrorP99']<=out['HDR16FTwoPassErrorP99']
Path('glass-r20/optics-equivalence.json').write_text(json.dumps(out,indent=2));print(out)
