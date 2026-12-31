#!/usr/bin/env python3
"""Generate source-locked physical emissive overrides on existing actual fixture triangles.
No meshes or world positions created/modified. Source geometry is audited at every run.
Day untouched. Evening/night overrides are chosen fixture operating states, not claims about
measured real 2004 operating schedules or exact bulb brands. Source light output assumptions
are explicit, physically calibrated; transport must trace actual emissive triangles.
"""
from pathlib import Path
import argparse,hashlib,json,math,shutil
import numpy as np
from audit_emitters import audit,decode
from sky_profiles import DAY_UNIT_CD,LUMA
# total effective fixture luminous exitance (lumens) per source placement, CCT(K), enabled at 22:00
# Sources: Panasonic HF80X 3400 lm /3900K; use conservative 0.65 luminaire transmission.
# Philips TL-D 36W/840 actual 3350 lm /4000 K. Tungsten-equivalent source output 485/810 lm;
# smaller paper/diffuser fixtures choose effective 250-500lm (not exact manufacturer claim).
POLICY={
 ('hoshino-twin-fluorescent','Light'):(6700.,4000,True,'Two actual 1.14m tube faces; 3350 lm per 36W-equivalent visible fluorescent tube; photographer late workroom'),
 ('kitahashi-gate','MAT_ARC_Lamp'):(700.,2700,True,'Two actual small gate lamp diffusers, 350 lm effective/fixture'),
 ('arcade-entry','MAT_ARC_Lamp'):(2300.,4000,True,'One actual fluorescent fixture and two actual side diffusers, plausible shared neutral-white exitance'),
 ('arcade-span','MAT_ARC_Lamp'):(4600.,4000,True,'Two actual long fixtures and four side diffusers; repeated span doubles entry flux'),
 ('suzuran-light','MAT_SG_Light_suzuran-three'):(6630.,3900,True,'Three actual globes, each 3400lm-class 80W mercury fluorescent lamp at 65% globe transmission'),
 ('banner-light','MAT_SG_Light_banner-lantern'):(500.,2700,True,'Actual lantern diffuser; modest tungsten-class effective exitance'),
 ('green-booth','MAT_PhoneBooth_phone-booth-green_CeilingLight'):(700.,4000,True,'Actual small public phone booth fluorescent ceiling diffuser'),
 ('aki-hinata','MAT_CLS_Lamp'):(1050.,4000,False,'Three actual small shop fixtures, dusk only (night shutter schedule assumption)'),
 ('aki-hoshino','MAT_KK_Lamp'):(1050.,3000,True,'Three actual front/upper visible lamp surfaces, late occupied building'),
 ('aki-kikuya','MAT_DN_Lamp'):(2000.,3000,True,'Five actual ramen-room diffusers, late-open local restaurant assumption'),
 ('aki-imai','MAT_HSR_Lamp'):(1400.,3000,False,'Two actual room diffuser surfaces; workshop dusk only'),
 ('aki-imai','MAT_KB_Lamp'):(1400.,4000,False,'Two actual workshop fixtures; dusk only'),
 ('aki-nakatani','MAT_HTB_Lamp'):(250.,2700,True,'Actual small domestic entry lamp diffuser'),
 ('aki-arakawa','MAT_HSA_Lamp'):(1750.,3000,True,'Five actual domestic lamps, occupied residence'),
 ('aki-komatsu','MAT_PF_Lamp'):(12600.,4000,False,'Seven large actual fluorescent panels + four small stock fixtures; closed at 22:00 assumption'),
 ('aki-tada','MAT_HTB_Lamp'):(1100.,3000,False,'Three actual household/shop fixtures, dusk only'),
}
# These inherited source models had nonzero emission without proof of an on lamp.
# Parked bicycles have dynamo lamps not turning; donor window texture not actual area light.
OFF={('mamachari-child','MAT_Bike_Lamp'),('mamachari-carrier','MAT_Bike_Lamp'),('arch-machiya','WindowLight_Mat'),('arch-timber','Windows')}

def cct_rgb(T):
 # Standard Planckian locus approximation in CIE xy, convert XYZ->linear sRGB.
 # CCT is an approximate chromaticity for fluorescent/mercury phosphor, NOT spectrum.
 if T<4000:x=-.2661239e9/T**3-.2343580e6/T**2+.8776956e3/T+.179910
 else:x=-3.0258469e9/T**3+2.1070379e6/T**2+.2226347e3/T+.240390
 if T<2222:y=-1.1063814*x**3-1.34811020*x*x+2.18555832*x-.20219683
 elif T<4000:y=-.9549476*x**3-1.37418593*x*x+2.09137015*x-.16748867
 else:y=3.0817580*x**3-5.87338670*x*x+3.75112997*x-.37001483
 xyz=np.array([x/y,1.,(1-x-y)/y]);rgb=np.maximum(0,np.array([[3.2404542,-1.5371385,-.4985314],[-.969266,1.8760108,.041556],[.0556434,-.2040259,1.0572252]])@xyz);return rgb/(rgb@LUMA)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def generate(raw,base,out):
 q=json.loads((base/'lighting-profile.json').read_text());kind=q['kind'];assert kind in ['evening','night'];assert 'emissiveOverrides'not in q
 out.mkdir(parents=True,exist_ok=False);aud=audit(raw);d=json.loads((raw/'imports/placements.json').read_text());models={m['id']:m for m in d['models']};entries=[]
 for name,label in sorted(POLICY.keys()|OFF):
  if name not in models:raise RuntimeError('missing exact source emitter '+name)
  row=models[name];j,_=decode(raw/'imports'/row['url']);mats=[m for m in j['materials'] if m.get('name')==label];assert len(mats)==1;m=mats[0];old=m.get('emissiveFactor',[0]*3);oldStrength=m.get('extensions',{}).get('KHR_materials_emissive_strength',{}).get('emissiveStrength',1)
  if (name,label) in OFF:
   assert max(old)>0;entry={'modelId':name,'materialName':label,'sourceMaterialSHA256':hashlib.sha256(canon(m)).hexdigest(),'originalEmissiveFactor':old,'originalEmissiveStrength':oldStrength,'emissionRGB':[0,0,0],'reason':'No proven powered luminaire on parked bicycle or inherited donor emissive window; disable accidental illumination.'};entries.append(entry);continue
  # Source lamps are opaque diffuse visible material only. Never treat window/opal/lens BLEND as area light.
  assert m.get('alphaMode','OPAQUE')=='OPAQUE' and max(old)==0 and not m.get('emissiveTexture') and m.get('pbrMetallicRoughness',{}).get('metallicFactor',1)==0
  fixtures=aud[name][label]['placements'];assert fixtures and all(p['areaM2']>0 for p in fixtures);areas=np.array([p['areaM2'] for p in fixtures]);assert areas.max()/areas.min()<1.10,'different source scales need per-instance calibrated emission'
  lum,K,noct,reason=POLICY[name,label];active=kind=='evening' or noct;effLum=lum if active else 0;cd=effLum/(math.pi*areas.mean());rgb=cct_rgb(K)*cd/DAY_UNIT_CD
  entry={'modelId':name,'materialName':label,'sourceMaterialSHA256':hashlib.sha256(canon(m)).hexdigest(),'originalEmissiveFactor':old,'originalEmissiveStrength':oldStrength,'emissionRGB':rgb.tolist(),'sourceAreaM2PerInstance':areas.tolist(),'sourceEmitterComponentsPerInstance':[len(p['components'])for p in fixtures],'sourceEmitterTrianglesPerInstance':[p['triangles'] for p in fixtures],'estimatedFluxLmPerInstance':effLum,'temperatureK':K,'effectiveLuminanceCdM2':cd,'operating':active,'reason':reason};entries.append(entry)
  assert abs((rgb@LUMA)*DAY_UNIT_CD*math.pi*areas.mean()-effLum)<1e-5
 q['emissiveOverrides']=entries;q['emissiveCalibration']='Approximate specified luminous flux on exact visible source diffuser/lamps only. Lambertian radiance Φ/(π*A), CCT chromaticity approximated; no local site measurement, no added point fill. Override RGB is in original day radiance units; apply profile radianceScale exactly once.'
 if kind=='night':q['camera']['minEV']=min(-6,q['camera']['baseEV']-24);q['camera']['histMax']=12.;q['camera']['lowLightAdaptation']='Physical local lamp exposure may be far lower than natural sky exposure; allow wide EV range.'
 for f in ['sky-angular.bin.gz','sky-display.bin.gz','sky-display.json','sky-radiance.json']:shutil.copyfile(base/f,out/f)
 (out/'lighting-profile.json').write_text(json.dumps(q,indent=2,ensure_ascii=False)+'\n');(out/'emitter-audit.json').write_text(json.dumps(aud,indent=2))
 active=[e for e in entries if e.get('operating')];flux=sum(e['estimatedFluxLmPerInstance']*len(e['sourceAreaM2PerInstance']) for e in active);print(kind,'exact overrides',len(entries),'active materials',len(active),'fixtures',sum(sum(e['sourceEmitterComponentsPerInstance']) for e in active),'source estimated flux lm',flux,'profileSHA256',hashlib.sha256((out/'lighting-profile.json').read_bytes()).hexdigest())
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('base',type=Path);p.add_argument('out',type=Path);a=p.parse_args();generate(a.raw,a.base,a.out)
