#!/usr/bin/env python3
"""Measure actual emissive GLB triangle area and compare approximate lumen flux.

Scope: diffuse/Lambertian front faces of the exact rendered/baked Hinata fixture.
Not a measured luminaire photometric distribution: glass, reflector and spectral
transmission are not manufacturer measured. Do not turn this into an ambient boost.
"""
import argparse,gzip,hashlib,json,math,struct
from pathlib import Path
import numpy as np

EXPECTED='9fca3e975b840e0c25207783fa7b0254296bb38a58d441f86d005e720ee24207'
SOURCE='https://panasonic.jp/lamp/products/FL40SSEXN37/spec.html'
REC709=np.array([.2126,.7152,.0722])
def audit(path,profile):
 raw=gzip.decompress(path.read_bytes())
 digest=hashlib.sha256(raw).hexdigest()
 assert digest==EXPECTED, 'wrong rendered and baked asset'
 magic,version,size=struct.unpack_from('<4sII',raw)
 assert (magic,version,size)==(b'glTF',2,len(raw))
 n,typ=struct.unpack_from('<I4s',raw,12); assert typ==b'JSON'
 doc=json.loads(raw[20:20+n]); nb,typ=struct.unpack_from('<I4s',raw,20+n);assert typ==b'BIN\0'
 buf=raw[28+n:28+n+nb];area=0.;count=0;emission=None;allpos=[]
 for p in doc['meshes'][0]['primitives']:
  m=doc['materials'][p['material']]
  if m['name']!='daylight fluorescent glass':continue
  assert not m.get('doubleSided',False) and 'indices' not in p and p['mode']==4
  emission=np.array(m['emissiveFactor'])*m['extensions']['KHR_materials_emissive_strength']['emissiveStrength']
  a=doc['accessors'][p['attributes']['POSITION']];v=doc['bufferViews'][a['bufferView']]
  assert a['componentType']==5126 and a['type']=='VEC3' and a['count']%3==0 and 'byteStride' not in v
  pts=np.frombuffer(buf,dtype='<f4',count=a['count']*3,offset=v['byteOffset']+a.get('byteOffset',0)).astype(float).reshape(-1,3,3)
  areas=np.linalg.norm(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]),axis=1)*.5
  assert np.all(areas>0)
  area+=areas.sum();count+=len(pts);allpos.extend(pts.reshape(-1,3))
 assert count==256 and .43<area<.45
 unit=json.loads(profile.read_text())['radianceUnitCdPerM2Approx']
 luminance=float(emission@REC709)*unit
 flux=math.pi*luminance*area
 return {'schema':'yomichi/fixture-photometry/1','sourceGLBSHA256':digest,'actualEmissiveTriangles':count,'actualLuminousAreaM2':area,'emissionLinearRGB':emission.tolist(),'sceneLuminanceUnitCdM2Approx':unit,'luminanceCdM2Approx':luminance,'fluxLmApprox':flux,'lumensPerTubeApprox':flux/4,'manufacturerReference':SOURCE,'referenceLmPerLamp':3560,'referenceNumberOfTubes':4,'referenceTotalLm':14240,'ratioToReference':flux/14240,'scope':'Nominal bare lamp flux using Lambertian triangle emission and existing approximate scene unit; no reflector/age/IES measurement. Do not increase emissive output to brighten the room.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('glb',type=Path);p.add_argument('profile',type=Path);a=p.parse_args()
 print(json.dumps(audit(a.glb,a.profile),indent=2))
