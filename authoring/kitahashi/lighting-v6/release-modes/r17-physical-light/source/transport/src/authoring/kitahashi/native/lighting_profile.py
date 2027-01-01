"""Explicit authored physical solar profile, shared by all native phases.
No hidden env overrides. Missing file permitted for historical authored scenes,
not V6 production preflight. Wire YLP1 version1 8 LE f32.
"""
from pathlib import Path
import hashlib,json,struct,math
def sha(b):return hashlib.sha256(b).hexdigest()
def source_receipt(dist):
 p=Path(dist)/'lighting-profile.json'
 if not p.exists():return None
 raw=p.read_bytes();j=json.loads(raw);assert j['version']==1 and isinstance(j['kind'],str) and j['kind']
 d=j['solarDirection'];e=j['solarEoverPi'];r=j['solarDiskRadiusRad'];scale=j.get('radianceScale',1)
 assert len(d)==len(e)==3 and all(math.isfinite(x)for x in d+e+[r,scale])
 assert abs(sum(x*x for x in d)-1)<1e-4 and all(0<=x<=1e6 for x in e) and .0001<=r<=.05 and 1<=scale<=65536
 assert j['kind']!='night' or max(e)==0,'night preset cannot retain direct solar energy'
 D=Path(dist);assert sha((D/'sky-angular.bin.gz').read_bytes())==j['skyAngularSHA256']
 meta=json.loads((D/'sky-display.json').read_text());assert sha((D/meta['bin']).read_bytes())==j['skyDisplaySHA256']==meta['sha256']
 q={'sourceSHA256':sha(raw),'kind':j['kind'],'solarDirection':d,'solarEoverPi':e,'solarDiskRadiusRad':r,'radianceScale':scale,'skyAngularSHA256':j['skyAngularSHA256'],'skyDisplaySHA256':j['skyDisplaySHA256']}
 if j.get('emissiveOverrides'):
  ov=emissive_overrides(D);q['emissiveOverrideCount']=len(ov);q['emissiveOverridesSHA256']=sha(canonical(j['emissiveOverrides']))
 return q
def wire(q):return struct.pack('<2I8f',0x31504c59,1,*q['solarDirection'],*q['solarEoverPi'],q['solarDiskRadiusRad'],q['radianceScale'])
def pack(dist,out,hashed):
 p=Path(dist)/'lighting-profile.json';q=source_receipt(dist);f=Path(out)/'lighting-profile.bin'
 if not q:assert not f.exists(),'stale physical profile';return None
 hashed(p);b=wire(q);f.write_bytes(b);return dict(q,nativeWireSHA256=sha(b))

def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def emissive_overrides(dist):
 p=Path(dist)/'lighting-profile.json'
 if not p.exists():return {}
 rows=json.loads(p.read_text()).get('emissiveOverrides',[]);assert isinstance(rows,list) and len(rows)<=256
 out={}
 for r in rows:
  key=(r['modelId'],r['materialName']);assert key not in out and all(isinstance(k,str)and k for k in key)
  h=r['sourceMaterialSHA256'];assert len(h)==64 and all(x in '0123456789abcdef'for x in h)
  e=r['emissionRGB'];orig=r['originalEmissiveFactor'];strength=r['originalEmissiveStrength'];areas=r.get('sourceAreaM2PerInstance')
  assert len(e)==len(orig)==3 and all(math.isfinite(x) and 0<=x<=1e6 for x in e+orig+[strength])
  assert (areas is None and max(e)==0) or (isinstance(areas,list) and areas and all(math.isfinite(x) and x>=0 for x in areas))
  if max(e)>0:assert isinstance(r.get('sourceEmitterTrianglesPerInstance'),list) and len(r['sourceEmitterTrianglesPerInstance'])==len(areas)
  out[key]=r
 return out
def verify_emissive_override(model,material,r):
 assert (model,material.get('name',''))==(r['modelId'],r['materialName']) and sha(canonical(material))==r['sourceMaterialSHA256'],'Source luminaire material identity mismatch'
 assert material.get('emissiveFactor',[0]*3)==r['originalEmissiveFactor']
 assert material.get('extensions',{}).get('KHR_materials_emissive_strength',{}).get('emissiveStrength',1)==r['originalEmissiveStrength']
 if max(r['emissionRGB'])>0:assert material.get('alphaMode','OPAQUE')=='OPAQUE' and 'KHR_materials_unlit'not in material.get('extensions',{}),'Only actual opaque lit emitter triangles'
 return r['emissionRGB']
