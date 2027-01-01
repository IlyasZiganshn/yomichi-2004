#!/usr/bin/env python3
"""Patch the authoritative V5 engine-next installer before building V6.
Zero-sun (<-18°) exact profile may omit range gate. Exact low evening sun
region 0 may be all-shadow only with a profile-bound independent opaque-ray
proof and original native full integration; all other region gates unchanged.
No change to dimensional/source/physical receipt checks.
"""
from pathlib import Path
import sys
src,dst=map(Path,sys.argv[1:3]);s=src.read_text();assert not dst.exists()
a="levels=np.unique(p[:,:,0][valid])\n if len(levels)<8 or levels[0]>120 or levels[-1]<248:raise ValueError('mixed solar field lacks a physical lit/shade/penumbra range '+str(k))"
b="""levels=np.unique(p[:,:,0][valid])
 profile_path=d/'lighting-profile.json';night_no_sun=False
 if profile_path.is_file():
  profile=json.loads(profile_path.read_text());rec=receipt.get('lightingProfile',{})
  night_no_sun=(profile.get('kind')=='night' and profile.get('version')==1 and max(profile['solarEoverPi'])==0 and profile['solarDirection'][1]<-0.3090169943749474 and rec.get('sourceSHA256')==sha256(profile_path.read_bytes()).hexdigest())
 evening_all_shadow=False
 if (profile_path.is_file() and k==0 and profile.get('kind')=='evening'
     and profile.get('version')==1 and 0<profile.get('solarElevationDegrees',0)<=5
     and max(profile['solarEoverPi'])>0 and len(levels)==1 and int(levels[0])==0):
  proof_path=source.parent/'all-shadow-independent-receipt.json'
  if proof_path.is_file():
   proof=json.loads(proof_path.read_text());profile_sha=sha256(profile_path.read_bytes()).hexdigest()
   binding=(proof.get('status')=='PASS' and proof.get('region')==0
     and proof.get('profileSHA256')==rec.get('sourceSHA256')==profile_sha
     and proof.get('geometryDigest')==receipt.get('geometryDigest')==irr.get('inputDigest')
     and proof.get('canonicalGeometry')==receipt.get('canonicalGeometry')
     and proof.get('rawSHA256')==receipt.get('rawHash')==sha256(raw).hexdigest()
     and proof.get('gzipSHA256')==receipt.get('sha256')==sha256(packed).hexdigest()
     and proof.get('nativeReportSHA256')==sha256((source.parent/'mixed-ground-report.json').read_bytes()).hexdigest()
     and proof.get('validTexels')==int(valid.sum()) and proof.get('minVisibility')==proof.get('maxVisibility')==0
     and proof.get('solarElevationDegrees')==profile.get('solarElevationDegrees')
     and proof.get('spatialStrata')==[32,48])
   one=proof.get('allShadowCheck',{});two=proof.get('setbackCheck',{})
   n=one.get('sampleCount',0)
   corroborated=(n>=32*48 and two.get('sampleCount')==n
     and one.get('actualFiniteDiskRays',0)>=81*n and two.get('actualFiniteDiskRays',0)>=81*n
     and one.get('clearRays')==0 and two.get('clearRays')==0
     and two.get('minBlockRangeM',0)>.05
     and min(one.get('receiverHeightMatches',0),two.get('receiverHeightMatches',0))>=.98*n
     and all(isinstance(x.get('sha256'),str) and len(x['sha256'])==64 for x in [one,two]))
   evening_all_shadow=binding and corroborated
 if not night_no_sun and not evening_all_shadow and (len(levels)<8 or levels[0]>120 or levels[-1]<248):raise ValueError('mixed solar field lacks a physical lit/shade/penumbra range '+str(k))
 if evening_all_shadow:print('exact all-shadow evening region 0 physically corroborated by independent finite disk rays; region 1 retains full range requirement')
 if night_no_sun:print('exact zero-sun astronomical night: geometric visibility retained, no lit/shade range claim')"""
assert s.count(a)==1;s=s.replace(a,b);dst.write_text(s)
