import json,hashlib
from thin_glass import calibrate
sha=lambda b:hashlib.sha256(b).hexdigest()
def apply_registry(model,digest,j,registry):
 r=registry.get('models',{}).get(model)
 if not r:return {}
 assert r['sourceSha256']==digest
 approved={}
 for q in r['materials']:
  i=q['materialIndex'];m=j['materials'][i];p=j['meshes'][q['meshIndex']]['primitives'][q['primitiveIndex']]
  assert sha(json.dumps(m,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode())==q['originalMaterialSHA256']
  assert p['material']==i and m['name']==q['materialName'] and m['name'] not in approved and bool(m.get('doubleSided',False))==q['originalDoubleSided']
  assert m.get('alphaMode')=='BLEND' and not m.get('extras',{}).get('yomichiDielectric') and not p.get('extras',{}).get('yomichiDielectricSheets') and p.get('mode',4)==4
  f=m['pbrMetallicRoughness'];assert f.get('metallicFactor',1)==0 and not any(k in f for k in ('baseColorTexture','metallicRoughnessTexture')) and not m.get('normalTexture')
  tag=q['tag'];ior=m.get('extensions',{}).get('KHR_materials_ior',{}).get('ior',1.5);alpha=f['baseColorFactor'][3];count=(j['accessors'][p['indices']]['count']if 'indices'in p else j['accessors'][p['attributes']['POSITION']]['count'])//6
  assert tag['sheetCount']==count==len(q['sheets']) and alpha==tag['sourceAlpha'] and ior==tag['ior'] and tag['sourceTopology']=='single-open-plane' and tag['kind']=='clear-thin-sheet' and tag['version']==1
  assert all(abs(t-calibrate(alpha,ior))<1e-8 for t in tag['opticalDepth']) and len(tag['opticalDepth'])==3
  assert all(s['firstIndex']==6*k and s['indexCount']==6 for k,s in enumerate(q['sheets']))
  m['doubleSided']=True;m.setdefault('extras',{})['yomichiDielectric']=tag;approved[m['name']]=(ior,tag['opticalDepth'][0])
 return approved
