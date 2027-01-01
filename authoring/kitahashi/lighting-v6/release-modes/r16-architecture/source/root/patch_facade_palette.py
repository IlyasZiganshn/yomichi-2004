from pathlib import Path
from PIL import Image
import numpy as np,json,hashlib,sys
D=Path(sys.argv[1]);root=D/'imports/facade-surfaces';p=root/'materials.json';d=json.load(open(p))
r=json.load(open('commerce-r16/out/rules.json'));lookup={(q['model'],q['material']):q for q in d['rules']}
for q in r['replace']:
 k=q['model'],q['material'];assert k in lookup;k0=lookup[k];d['rules'][d['rules'].index(k0)]=q
for q in r['append']:
 assert (q['model'],q['material']) not in lookup;d['rules'].append(q)
# Preserve calibrated source mean, actual scan microvariation and normals.
# Coated metal is dielectric; the raw scan has median B=.20, not a valid bulk paint response.
src=d['materials']['paintedMetal'];a=np.array(Image.open(root/src['maps']['base']['file']).convert('RGB'),dtype=float)/255
def lin(a):return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
def srgb(a):return np.where(a<=.0031308,a*12.92,1.055*a**(1/2.4)-.055)
l=lin(a);mean=l.mean((0,1));reports={}
for name,target,kws in [('greenMetal',[.12,.17,.16],('cladding-tin_tin','roof-tin_roof_tin')),('grayMetal',[.30,.30,.28],('shutter-open_shutter',))]:
 scale=np.array(target)/mean;new=np.clip(l*scale,0,1);im=Image.fromarray(np.round(srgb(new)*255).astype('uint8'));f=root/(name+'-base.webp');im.save(f,lossless=True,method=6)
 m=dict(src);m['maps']=dict(src['maps']);m['maps']['base']={'file':f.name,'size':list(im.size),'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
 avg=lin(np.array(im,dtype=float)/255).mean((0,1));m['meanLinear']=avg.tolist();d['materials'][name]=m
 for rule in d['rules']:
  if rule['model']=='aki-moriyama' and any(rule['material'].endswith(k) for k in kws):
   rule['scan']=name;rule['tint']=np.minimum(2,np.array(rule['oldMean'])/avg).round(6).tolist();rule['expectedMean']=(np.array(rule['tint'])*avg).round(6).tolist()
   reports[rule['material']]={'tint':rule['tint'],'sourceMean':rule['oldMean'],'newMean':rule['expectedMean'],'scan':name,'dielectricCoating':True}
p.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n')
Path('r16-root/facade-palette-receipt.json').write_text(json.dumps(reports,indent=2)+'\n')
print(reports)
