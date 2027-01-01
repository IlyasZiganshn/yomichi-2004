"""Exact approved clear-sheet source material tags. Never classify BLEND by name
heuristics. Incoherent Fresnel+Beer, neutral optical depth, source roughness.
"""
import math,json
REGISTRY={
 'aki-hoshino':('Hoshino fixed display / single actual dielectric surface',4),
 'arch-kyoto-gate':('Recess glass',48),
}
def calibrate(alpha,ior):
 f=((ior-1)/(ior+1))**2;t=min((1-f)/(1+f),1-alpha);d=(1-f)**2
 assert 0<t<=1
 A=2*t/(d+math.sqrt(d*d+4*t*t*f*f))
 return max(0.,-math.log(min(1.,A)))
def rt(c,n,tau):
 c=abs(c);ct=math.sqrt(max(0.,1-(1-c*c)/(n*n)))
 if c<=1e-7:return 1.,0.
 F=.5*((c-n*ct)/(c+n*ct))**2+.5*((n*c-ct)/(n*c+ct))**2
 if F>=1-1e-12:return 1.,0.
 A=math.exp(-tau/max(ct,.001));D=(1-F)**2;den=1-F*F*A*A
 return F+D*F*A*A/den,D*A/den
def tag_material(model,m):
 p=m['pbrMetallicRoughness'];name,count=REGISTRY[model]
 assert m['name']==name and m.get('alphaMode')=='BLEND' and m.get('doubleSided') is True
 assert p.get('metallicFactor',1)==0 and not any(k in p for k in ('baseColorTexture','metallicRoughnessTexture')) and not m.get('normalTexture')
 alpha=p['baseColorFactor'][3];ior=m.get('extensions',{}).get('KHR_materials_ior',{}).get('ior',1.5);tau=calibrate(alpha,ior)
 return {'version':1,'kind':'clear-thin-sheet','ior':ior,'opticalDepth':[tau]*3,'sourceAlpha':alpha,'sourceMaterialName':name,'sourceTopology':'single-open-plane','sheetCount':count,'effectiveRoughReflection':'source GGX macro R, straight parallel transmission; no tint; geometric thickness unmeasured unless source donor supplied'}
def verify_tag(model,m):
 d=m.get('extras',{}).get('yomichiDielectric');assert model in REGISTRY and d
 expected=tag_material(model,m)
 for k,v in expected.items():
  if k=='opticalDepth':assert len(d[k])==3 and max(abs(x-y)for x,y in zip(d[k],v))<1e-6
  elif k=='effectiveRoughReflection':continue
  else:assert d[k]==v,(model,k,d[k],v)
 return expected['ior'],expected['opticalDepth'][0]
