"""Strict, source-pinned registry for the additional near/midrange single planar glass sheets.
No original geometry, opacity, frosted materials or protected source files are changed."""
import numpy as np,json,gzip,hashlib,struct,math,collections
from pathlib import Path
ROOT=Path('r19-visual');OUT=Path('glass-r20');P=json.load(open(ROOT/'imports/placements.json'));models={m['id']:m for m in P['models']}
sha=lambda b:hashlib.sha256(b).hexdigest()
def cal(alpha,ior):
 f=((ior-1)/(ior+1))**2;t=min((1-f)/(1+f),1-alpha);d=(1-f)**2;A=2*t/(d+math.sqrt(d*d+4*t*t*f*f));return max(0.,-math.log(min(1.,A)))
def acc(d,b,i):
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];dt=np.dtype({5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]);k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];o=v.get('byteOffset',0)+a.get('byteOffset',0);p=np.ndarray((a['count'],k),dtype=dt,buffer=b,offset=o,strides=(v.get('byteStride',dt.itemsize*k),dt.itemsize)).copy()
 if a.get('normalized'):p=np.maximum(-1,p.astype(float)/np.iinfo(dt).max)
 return p
data={'version':1,'scope':'New near/midrange exact open planes; horizon models deferred pending visibility budget. No frosted panes, closed volumes, curtains or opaque material replacements. Existing embedded thin tags retained.','models':{}}
for r in json.load(open(OUT/'topology.json'))['rows']:
 name=r['model']
 if not r.get('allSinglePlanes') or name.startswith('horizon-') or name=='arch-kyoto-gate':continue
 source=models[name];raw=gzip.decompress((ROOT/'imports'/source['url'].split('?')[0]).read_bytes());assert sha(raw)==r['sourceSha256']==source['sourceSha256']
 n=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+n]);b=raw[28+n:];m=j['materials'][r['materialIndex']];p=j['meshes'][r['mesh']]['primitives'][r['primitive']];assert p['material']==r['materialIndex'] and m['name']==r['material'] and m.get('alphaMode')=='BLEND' and not m.get('extras',{}).get('yomichiDielectric')
 f=m['pbrMetallicRoughness'];assert float(f['metallicFactor'])==0 and not any(k in f for k in ('baseColorTexture','metallicRoughnessTexture')) and not m.get('normalTexture') and float(f['roughnessFactor'])<.30
 ior=m.get('extensions',{}).get('KHR_materials_ior',{}).get('ior',1.5);alpha=f['baseColorFactor'][3];tau=cal(alpha,ior);list0=[]
 pos=acc(j,b,p['attributes']['POSITION']);ix=acc(j,b,p['indices']).ravel()if 'indices'in p else np.arange(len(pos));assert len(ix)==len(r['components'])*6
 for k in range(len(ix)//6):
  pts=pos[ix[k*6:k*6+6]].astype(float);v=np.unique(np.round(pts/1e-5).astype(np.int64),axis=0,return_index=True)[1];q=pts[v];assert len(q)==4
  _,sv,_=np.linalg.svd(q-q.mean(0),full_matrices=False);assert sv[-1]<3e-5
  # Exactly one planar quad with two shared vertices; no duplicate/opposing sheet.
  n0=np.cross(pts[1]-pts[0],pts[2]-pts[0]);n1=np.cross(pts[4]-pts[3],pts[5]-pts[3]);assert np.linalg.norm(n0)>1e-8 and np.linalg.norm(n1)>1e-8 and np.dot(n0,n1)/(np.linalg.norm(n0)*np.linalg.norm(n1))>.999
  list0.append({'firstIndex':k*6,'indexCount':6,'center':q.mean(0).tolist(),'bounds':[q.min(0).tolist(),q.max(0).tolist()]})
 tag={'version':1,'kind':'clear-thin-sheet','ior':ior,'opticalDepth':[tau]*3,'sourceAlpha':alpha,'sourceMaterialName':m['name'],'sourceTopology':'single-open-plane','sheetCount':len(list0),'effectiveRoughReflection':'source GGX macro R, straight parallel transmission; no tint; geometric thickness unmeasured unless source donor supplied'}
 row=data['models'].setdefault(name,{'sourceSha256':sha(raw),'materials':[]});assert row['sourceSha256']==sha(raw);row['materials'].append({'materialIndex':r['materialIndex'],'materialName':m['name'],'originalDoubleSided':bool(m.get('doubleSided',False)),'originalMaterialSHA256':sha(json.dumps(m,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()),'meshIndex':r['mesh'],'primitiveIndex':r['primitive'],'tag':tag,'sheets':list0})
b=(json.dumps(data,separators=(',',':'),ensure_ascii=False)+'\n').encode();(OUT/'glass-registry.json').write_bytes(b)
report={'models':len(data['models']),'materialRows':sum(len(x['materials'])for x in data['models'].values()),'sheetCount':sum(len(z['sheets'])for x in data['models'].values()for z in x['materials']),'sha256':sha(b),'bytes':len(b),'sources':['https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_transmission/README.md','https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_materials_volume/README.md'],'excluded':'Horizon mass sheets for visibility budget, ambiguous mixed topology incl Tada, frosted/curtains, no name-only classification. No old physical source bytes changed.'}
(OUT/'registry-receipt.json').write_text(json.dumps(report,indent=2));print(report)
