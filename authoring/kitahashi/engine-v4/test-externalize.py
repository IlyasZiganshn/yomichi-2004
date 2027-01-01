#!/usr/bin/env python3
from pathlib import Path
import importlib.util,tempfile,struct,hashlib,json
spec=importlib.util.spec_from_file_location('externalize',Path(__file__).with_name('externalize-fallback.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
# Tiny valid GLTF triangle + a synthetic cooked image payload. This verifies
# binary views/URI/semantic proof, not image rendering or compression quality.
from PIL import Image
import io
o=io.BytesIO();Image.new('RGB',(2,2),(50,60,70)).save(o,format='PNG');img=o.getvalue();origin=struct.pack('<9f',0,0,0,1,0,0,0,1,0)
j={'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0}],'meshes':[{'primitives':[{'attributes':{'POSITION':0},'material':0}]}],'materials':[{'pbrMetallicRoughness':{'baseColorTexture':{'index':0}}}],'textures':[{'source':0}],'images':[{'bufferView':1,'mimeType':'image/png','extras':{'yomichiRaster':{'id':'a'*64,'refs':{'0':{'s':'b'*64}}}}}],'buffers':[{'byteLength':len(origin)+len(img)}],'bufferViews':[{'buffer':0,'byteOffset':0,'byteLength':len(origin)},{'buffer':0,'byteOffset':len(origin),'byteLength':len(img)}],'accessors':[{'bufferView':0,'componentType':5126,'count':3,'type':'VEC3','min':[0,0,0],'max':[1,1,0]}]}
b=m.glb(j,origin+img)
with tempfile.TemporaryDirectory()as t:
 p=Path(t);out,report=m.externalized(b,'architecture/wall.glb.gz',p,{})
 q,c=m.split(out);assert q['images'][0]['uri'].startswith('../texture-fallback/') and 'bufferView' not in q['images'][0]
 assert q['bufferViews'][1]['byteLength']==4 and m.get_view(c,q['bufferViews'][0])==origin
 file=p/Path(q['images'][0]['uri']).name;assert file.read_bytes()==img
 assert report['fallbackImageRefs']==1 and report['nonimageViews']==1
print('Synthetic valid-source transport, exact non-image / UV references / fallback bytes + safe URI PASS')
