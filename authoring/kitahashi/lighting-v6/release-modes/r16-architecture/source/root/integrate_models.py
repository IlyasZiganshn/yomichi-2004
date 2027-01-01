from pathlib import Path
import json,struct,gzip,hashlib,shutil,sys,os
import numpy as np
B=Path('r16-base');D=Path(os.environ.get('R16_DEST','r16-integration'))
def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n')
def sha(b):return hashlib.sha256(b).hexdigest()
def unpack(p):
 c=p.read_bytes();a=gzip.decompress(c);n=struct.unpack_from('<I',a,12)[0];g=json.loads(a[20:20+n]);return c,a,g,a[28+n:]
def accessor(g,b,i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];ct={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']];n={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];dt=np.dtype(ct);o=v.get('byteOffset',0)+a.get('byteOffset',0);stride=v.get('byteStride',n*dt.itemsize)
 assert not a.get('sparse'),('bound chart sparse accessor',i)
 return np.ndarray((a['count'],n),dtype=dt,buffer=b,offset=o,strides=(stride,dt.itemsize)).tobytes()
def chart_check(id,old,new,entries):
 _,_,od,ob=old;_,_,nd,nb=new;report=[]
 for e in entries:
  if e['modelId']!=id:continue
  ni,mi,pi=e['nodeIndex'],e['meshIndex'],e['primitiveIndex'];o=od['meshes'][mi]['primitives'][pi];n=nd['meshes'][mi]['primitives'][pi]
  assert od['nodes'][ni]==nd['nodes'][ni],(id,'node changed',ni)
  assert n['attributes'].get('_YOMI_LIGHT_UV')==e['uvAccessor'],(id,'wrong chart accessor',e)
  for key in ('POSITION','NORMAL','TEXCOORD_0','_YOMI_LIGHT_UV'):
   if key not in o['attributes']:continue
   assert accessor(od,ob,o['attributes'][key])==accessor(nd,nb,n['attributes'][key]),(id,key,'bound chart geometry changed',ni,mi,pi)
  if 'indices' in o:assert accessor(od,ob,o['indices'])==accessor(nd,nb,n['indices']),(id,'index changed',pi)
  report.append([ni,mi,pi,e['vertexCount']])
 return report
def files():
 d={'ky-shop':Path('r16-root/kiosk-r16/shop.glb.gz')}
 for f in ('near','horizon'):
  for row in json.load(open(f'r16-kyoto/out/{f}-receipt.json')):d[row['modelId']]=Path('r16-kyoto/out')/row['file']
 if Path('r16-root/extra-models.json').exists():
  d.update({k:Path(v) for k,v in json.load(open('r16-root/extra-models.json')).items()})
 return d
def main():
 base=json.load(open(B/'imports/placements.json'));table={m['id']:m for m in base['models']}
 cp=json.load(open(B/'imports/contact-atlas.json'))['entries']
 out={};newmat={};paths={};rpt=[]
 for id,p in files().items():
  m=table[id];oldpath=B/'imports'/m['url'].split('?')[0];orig=unpack(oldpath);new=unpack(p);c,a,g,b=new
  bound=chart_check(id,orig,new,cp)
  folder=oldpath.parent.name;name=id.replace('arch-','')+'-r16.glb.gz';target=D/'imports'/folder/name;target.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(p,target)
  newm=dict(m);newm.update(url=f'{folder}/{name}?v=r16',sourceSha256=sha(a),decodedBytes=len(a),transferBytes=len(c))
  if not bound:newm['adaptedSourceSha256']=sha(a);newm.pop('embeddedFallbackSourceSha256',None)
  # For bound charts, adapted source remains provenance identity; the actual packed source SHA is independently checked.
  newmat[id]={x.get('name','material') for x in g['materials']}
  for im in g.get('images',[]):
   if 'uri' in im:
    uri=im['uri'];assert not uri.startswith(('http:','https:')),(id,uri)
    if not uri.startswith('data:'):
     assert (target.parent/uri).exists(),(id,'missing image',uri)
     ident=im.get('extras',{}).get('yomichiRaster',{}).get('id')
     if '/facade-model-maps/' in str((target.parent/uri).resolve()):assert ident==sha((target.parent/uri).read_bytes()),(id,'bad shared map',uri)
  for mode in ('evening','night'):
   pro=json.load(open(B/mode/'lighting-profile.json'))
   for e in pro.get('emissiveOverrides',[]):
    if e['modelId']!=id:continue
    mm=[m for m in g['materials'] if m.get('name')==e['materialName']]
    assert len(mm)==1 and mm[0].get('emissiveFactor',[0,0,0])==e['originalEmissiveFactor'] and mm[0].get('extensions',{}).get('KHR_materials_emissive_strength',{}).get('emissiveStrength',1)==e['originalEmissiveStrength'],(id,'source luminaire changed',e['materialName'])
  out[id]=newm;paths[id]=str(target.relative_to(D))
  rpt.append({'model':id,'path':paths[id],'raw':sha(a),'gzip':sha(c),'bytes':len(c),'preservedContactPrimitives':bound,'materials':len(g['materials'])})
 # One shared registry. Drop only genuinely removed facade rules from changed models.
 reg=json.load(open(B/'imports/facade-surfaces/materials.json'));removed=[r for r in reg['rules'] if r['model'] in newmat and r['material'] not in newmat[r['model']]]
 reg['rules']=[r for r in reg['rules'] if r not in removed]
 if Path('r16-root/facade-patch.json').exists():
  edits=json.load(open('r16-root/facade-patch.json'));by={(r['model'],r['material']):r for r in reg['rules']}
  for e in edits:
   k=(e['model'],e['material']);assert k in by,k;by[k].update({k:v for k,v in e.items() if k not in ('model','material')})
 dump(D/'imports/facade-surfaces/materials.json',reg)
 for mode in ('','evening','night'):
  src=B/mode/'imports/placements.json';dst=D/mode/'imports/placements.json';doc=json.load(open(src))
  for i,m in enumerate(doc['models']):
   if m['id'] not in out:continue
   a=dict(out[m['id']]);a['url']=('../../imports/' if mode else '')+a['url'];doc['models'][i]=a
  assert doc['instances']==base['instances'];dump(dst,doc)
 # For profile modes of the immutable main source, cache-bust only changed data entry.
 for mode in ('','evening','night'):
  root=D/mode
  for name in ('index.html','main.js','render.js','imports-render.mjs','imports-gltf.mjs'):
   p=root/name;s=p.read_text();s=s.replace('?v=r15','?v=r16');p.write_text(s)
 dump(Path('r16-root/integration-receipt.json'),{'models':rpt,'removedFacadeRules':removed,'unchangedInstances':len(base['instances'])})
 print('models',len(rpt),'compressed MiB',round(sum(r['bytes'] for r in rpt)/2**20,3),'removed rules',len(removed))
if __name__=='__main__':main()
