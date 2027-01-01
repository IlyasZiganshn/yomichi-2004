from pathlib import Path
import json,hashlib,shutil,re
base=Path('r19-visual');out=Path('glass-r20/delta');out.mkdir(exist_ok=True)
registry=Path('glass-r20/glass-registry.json').read_bytes();digest=hashlib.sha256(registry).hexdigest()
reg=json.loads(registry)
def write(rel,text):
 p=out/rel;p.parent.mkdir(exist_ok=True,parents=True)
 p.write_bytes(text if isinstance(text,bytes)else text.encode())
write('imports/glass-registry.json',registry)
for mode in ['','evening/','night/']:
 def load(f):return(base/(mode+f)).read_text()
 doc=json.loads(load('imports/placements.json'));doc['glassRegistry']={'url':('../../imports/'if mode else '')+'glass-registry.json','sha256':digest,'version':1}
 write(mode+'imports/placements.json',json.dumps(doc,ensure_ascii=False,separators=(',',':'))+'\n')
 s=load('imports-gltf.mjs')
 old='emissiveOverrides=[])'
 assert s.count(old)==1;s=s.replace(old,'emissiveOverrides=[],glassRegistry=null)')
 old='const {d,bin}=split(raw);'
 patch=old+'''
 if(glassRegistry){
  if(glassRegistry.sourceSha256!==expectedSourceSha256||!Array.isArray(glassRegistry.materials))throw Error('Glass registry source mismatch '+expectedModelId);
  const used=new Set();
  for(const q of glassRegistry.materials){
   const m=d.materials?.[q.materialIndex],p=d.meshes?.[q.meshIndex]?.primitives?.[q.primitiveIndex];
   if(!m||!p||used.has(q.materialIndex)||p.material!==q.materialIndex||m.name!==q.materialName||m.alphaMode!=='BLEND'||!!m.doubleSided!==q.originalDoubleSided||m.extras?.yomichiDielectric||p.extras?.yomichiDielectricSheets||m.pbrMetallicRoughness?.metallicFactor!==0||m.pbrMetallicRoughness?.baseColorTexture||m.pbrMetallicRoughness?.metallicRoughnessTexture||m.normalTexture)throw Error('Invalid exact source glass '+expectedModelId+'/'+q.materialName);
   used.add(q.materialIndex);m.doubleSided=true;m.extras={...m.extras,yomichiDielectric:q.tag};p.extras={...p.extras,yomichiDielectricSheets:q.sheets};
  }
 }
'''
 assert s.count(old)==1;s=s.replace(old,patch)
 old="if(!['Hoshino fixed display / single actual dielectric surface','Recess glass'].includes(out.mat.label)||t.sheetCount!==(out.mat.label==='Recess glass'?48:4)||"
 new="const registered=glassRegistry?.materials?.find(q=>q.materialName===out.mat.label&&q.meshIndex===mi&&q.primitiveIndex===pi);const count=registered?.tag?.sheetCount??(out.mat.label==='Recess glass'?48:out.mat.label==='Hoshino fixed display / single actual dielectric surface'?4:0);if(!count||t.sheetCount!==count||"
 assert s.count(old)==1;s=s.replace(old,new)
 old="!q.center.every(Number.isFinite))throw Error('Invalid thin dielectric sheet ranges');"
 new="!q.center.every(Number.isFinite)||(registered&&(!Array.isArray(q.bounds)||q.bounds.length!==2||!q.bounds.every(p=>Array.isArray(p)&&p.length===3&&p.every(Number.isFinite))||q.bounds[0].some((x,i)=>x>q.bounds[1][i]))))throw Error('Invalid thin dielectric sheet ranges');"
 assert s.count(old)==1;s=s.replace(old,new)
 write(mode+'imports-gltf.mjs',s)
 s=load('imports-render.mjs')
 old="const [doc,irr]=await Promise.all([json(base),json(new URL('./irradiance.json?v=r19visual',base))]);"
 patch=old+f'''
 const glassRef=doc.glassRegistry,glassExpected='{digest}';
 if(!glassRef||glassRef.sha256!==glassExpected||glassRef.version!==1||irr.glassRegistrySHA256!==glassExpected||!['glass-registry.json','../../imports/glass-registry.json'].includes(glassRef.url))throw Error('Glass registry does not match physical transport');
 const grURL=new URL(glassRef.url,base);grURL.searchParams.set('v','r20glass');
 const grRes=await fetch(grURL);if(!grRes.ok)throw Error('Missing glass source registry');const grBytes=await grRes.arrayBuffer(),grHash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',grBytes)),x=>x.toString(16).padStart(2,'0')).join('');
 if(grHash!==glassExpected)throw Error('Glass registry bytes mismatch');const glass=JSON.parse(new TextDecoder().decode(grBytes));if(glass.version!==1||Object.keys(glass.models).length!==23||Object.entries(glass.models).some(([id,q])=>!doc.models.some(m=>m.id===id&&m.sourceSha256===q.sourceSha256)))throw Error('Glass registry model identities');
'''
 assert s.count(old)==1;s=s.replace(old,patch)
 old="row.id,PROFILE.emissiveOverrides||[]);";assert s.count(old)==1;s=s.replace(old,"row.id,PROFILE.emissiveOverrides||[],glass.models[row.id]||null);")
 s=s.replace("thinReference=flags.get('qa')==='1'&&flags.has('thinGlassReference'),","thinReference=flags.get('qa')==='1'&&flags.has('thinGlassReference'),thinTwoPass=flags.get('qa')==='1'&&flags.has('thinGlassTwoPass'),")
 old="outColour=vec4(max(vec3(0.),reflected+directR),0.);return;}"
 assert s.count(old)==1;s=s.replace(old,"outColour=vec4(max(vec3(0.),reflected+directR),iThinPass==3?1.-rt.y:0.);return;}")
 old="row.dynamic=node.geom.mat.label==='Kitahashi | physical rotary grip';"
 assert s.count(old)==1;s=s.replace(old,"row.sheets=node.geom.thinSheets?.map(q=>({...q,worldCenter:transform(m,q.center),worldBox:q.bounds?corners(q.bounds,m):null}))||null;"+old)
 old="if(b.geom.thinSheets&&!thinReference){for(const q of b.geom.thinSheets){let c=transform(r.matrix,q.center);list.push([b,[r],{count:q.indexCount,ranges:[{first:q.firstIndex,count:q.indexCount}]},dist(c)]);}}"
 new="if(r.sheets&&!thinReference){for(const q of r.sheets){if(q.worldBox&&!visible(q.worldBox,f,clip))continue;list.push([b,[r],{count:q.indexCount,ranges:[{first:q.firstIndex,count:q.indexCount}]},dist(q.worldCenter)]);}}"
 assert s.count(old)==1;s=s.replace(old,new)
 old="g.uniform1i(U('iThinPass'),1);g.blendFuncSeparate(g.ZERO,g.SRC_COLOR,g.ZERO,g.ONE);n=issue(b,rows,mirror,sub);\n    g.uniform1i(U('iThinPass'),2);g.blendFuncSeparate(g.ONE,g.ONE,g.ZERO,g.ONE);issue(b,rows,mirror,sub);"
 new="if(thinTwoPass){g.uniform1i(U('iThinPass'),1);g.blendFuncSeparate(g.ZERO,g.SRC_COLOR,g.ZERO,g.ONE);n=issue(b,rows,mirror,sub);g.uniform1i(U('iThinPass'),2);g.blendFuncSeparate(g.ONE,g.ONE,g.ZERO,g.ONE);issue(b,rows,mirror,sub);}else{g.uniform1i(U('iThinPass'),3);g.blendFuncSeparate(g.ONE,g.ONE_MINUS_SRC_ALPHA,g.ZERO,g.ONE);n=issue(b,rows,mirror,sub);}"
 assert s.count(old)==1;s=s.replace(old,new)
 for name in ['imports-gltf.mjs','placements.json','irradiance.json']:
  s=re.sub(re.escape(name)+r'\?v=[\w-]+',name+'?v=r20glass',s)
 write(mode+'imports-render.mjs',s)
 for name,link in [('render.js','imports-render.mjs'),('main.js','render.js'),('index.html','main.js')]:
  s=load(name);s,n=re.subn(re.escape(link)+r'\?v=[\w-]+',link+'?v=r20glass',s);assert n==1,(name,n);write(mode+name,s)
print('runtime delta complete; requires physical transport bound to registry SHA; not functional until fresh lighting and manifests.')
