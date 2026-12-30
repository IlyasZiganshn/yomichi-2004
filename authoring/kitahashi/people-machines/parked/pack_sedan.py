"""Keep the authoritative vehicle's geometry and materials. Replace the foreign
plates with fictional Kitahashi registration, normalized UVs and no real plate identifier.
Needs sibling original generic compact GLB packer from initial props import.
"""
from pathlib import Path
import io,sys,struct,json,hashlib,importlib.util,shutil,copy
from PIL import Image,ImageDraw,ImageFont
import numpy as np
R=Path(__file__).resolve().parent
def put(out,g,bb):
 js=json.dumps(g,separators=(',',':'),ensure_ascii=False).encode();js+=b' '*(-len(js)%4);g0=bytes(bb)+b'\0'*(-len(bb)%4);out.write_bytes(b'glTF'+struct.pack('<II',2,28+len(js)+len(g0))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(g0),b'BIN\0')+g0)
P=R/'build';(P/'source').mkdir(parents=True,exist_ok=True);(P/'intermediate').mkdir(exist_ok=True);(P/'export/imports/district').mkdir(parents=True,exist_ok=True)
if not(P/'source/aki-sedan.glb').exists():(P/'source/aki-sedan.glb').symlink_to(R/'sedan.glb')
from sys import path;path.insert(0,str(R.parent/'resident'));from gltfutil import GL
G=GL(R/'intermediate.glb');g=G.g;bb=bytearray(G.raw[:g['buffers'][0]['byteLength']]);vs=g['bufferViews']
def view(binary,t=None):
 bb.extend(b'\0'*(-len(bb)%4));off=len(bb);bb.extend(binary);v={'buffer':0,'byteOffset':off,'byteLength':len(binary)};idx=len(vs);vs.append(v);v.update({'target':t}if t else {});return idx
for p in g['meshes'][0]['primitives']:
 m=g['materials'][p['material']];pm=m['pbrMetallicRoughness']
 if 'Numberplates' not in m['name']:continue
 pos=G.a(p['attributes']['POSITION']);uv=np.zeros((len(pos),2),'<f4')
 for front in [False,True]:
  mask=(pos[:,2]>0)==front;vsx=pos[mask].copy();assert len(vsx)>0
  # Match mesh normals: reading the rear plate from behind reverses vehicle-local X.
  sx=(vsx[:,0]-vsx[:,0].min())/(vsx[:,0].max()-vsx[:,0].min());uv[mask,0]=sx if front else 1-sx;uv[mask,1]=1-(vsx[:,1]-vsx[:,1].min())/(vsx[:,1].max()-vsx[:,1].min())
 vi=view(uv.tobytes(),34962);p['attributes']['TEXCOORD_0']=len(g['accessors']);g['accessors'].append(dict(bufferView=vi,componentType=5126,count=len(uv),type='VEC2'))
 im=Image.new('RGB',(396,198),'#e3e4d5');d=ImageDraw.Draw(im);font='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc';f=lambda s:ImageFont.truetype(font,s,index=0)
 d.rounded_rectangle((5,5,390,192),radius=12,outline='#9b9d92',width=3);d.text((195,36),'北 橋  ３３',font=f(34),fill='#334e41',anchor='mm');d.text((44,120),'み',font=f(39),fill='#365044',anchor='mm');d.text((229,119),'８６－１８',font=f(64),fill='#2e483c',anchor='mm')
 for x in [52,344]:d.ellipse([x-6,26,x+6,38],fill='#777a72');d.line([x-3,29,x+3,35],fill='#b7b7a3',width=2)
 out=io.BytesIO();im.save(out,format='JPEG',quality=95);im.save(R/'fictional-plate.jpg');iv=view(out.getvalue());idx=len(g['images']);g['images'].append({'bufferView':iv,'mimeType':'image/jpeg','name':'Kitahashi_1986_registration'});t=len(g['textures']);g['textures'].append({'source':idx});pm.update(baseColorTexture={'index':t},metallicFactor=.1,roughnessFactor=.53)
g['buffers'][0]['byteLength']=len(bb);put(P/'intermediate/aki-sedan.glb',g,bb)
pk=R/'compact.py';pk=pk if pk.exists() else R.parent/'tools/package.py';spec=importlib.util.spec_from_file_location('pack',pk);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.R=P;m.dst=P/'export/imports/district';m.pack('aki-sedan')
out=R/'aki-sedan.glb';shutil.copyfile(m.dst/'aki-sedan.glb',out);g=GL(out);sc=g.nodes[0]['scale'][0];mn=np.min([g.a(p['attributes']['POSITION']).min(0)for p in g.g['meshes'][0]['primitives']],0)*sc;mx=np.max([g.a(p['attributes']['POSITION']).max(0)for p in g.g['meshes'][0]['primitives']],0)*sc
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();j=json.loads((R/'metadata.json').read_text());rec={'id':'aki-86-sedan','title':g.g['asset']['extras']['title'],'creator':g.g['asset']['extras']['author'],'page':j['viewerUrl'],'archive':(R/'archive-url.txt').read_text().strip(),'sourceSHA256':h(R/'sedan.glb'),'adaptedSHA256':h(out),'license':'CC BY 4.0','licenseURL':'https://creativecommons.org/licenses/by/4.0/','bytes':out.stat().st_size,'triangles':sum(g.g['accessors'][p['indices']]['count']//3 for p in g.g['meshes'][0]['primitives']),'size':(mx-mn).tolist(),'changes':'Metric 4.26 m body, original tyres ground aligned; real steering wheel plus dashboard/interior mirrored independently into a right-hand-drive domestic cabin. Mineral red aged enamel, clear glass, original upholstery and geometry preserved. Fictional Kitahashi license plates replace foreign registration textures, retaining the source face positions.'}
(R/'aki-sedan-provenance.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2));(R/'AKI-SEDAN-CREDITS.txt').write_text(f"{rec['title']} — {rec['creator']}\n{rec['page']}\nCreative Commons Attribution 4.0 International — {rec['licenseURL']}\n{rec['changes']}\n");print(json.dumps(rec,ensure_ascii=False))
