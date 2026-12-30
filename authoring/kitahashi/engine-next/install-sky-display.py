#!/usr/bin/env python3
"""V3 optional measured angular display texture, same sky for native solver."""
from pathlib import Path
import hashlib,gzip,json,shutil,sys
d=Path(sys.argv[1]).resolve();src=Path(sys.argv[2]).resolve()
if d.name in {'candidate-v2-play','v2stage','fixture'}:
 raise SystemExit('Never inject new radiometry into frozen or comparison builds')
manifest=json.loads((src/'sky-display.json').read_text())
assert manifest['encoding']=='rgba16f-linear'
w,h=manifest['width'],manifest['height']
assert isinstance(w,int) and isinstance(h,int) and 1<=w<=2048 and 1<=h<=2048
assert manifest['bin']=='sky-display.bin.gz'
high=src/manifest['bin'];raw=gzip.decompress(high.read_bytes())
assert len(raw)==w*h*8 and hashlib.sha256(high.read_bytes()).hexdigest()==manifest['sha256']
# Do not install a high display sky from a different native/path-traced bake.
assert (d/'sky-angular.bin.gz').read_bytes()==(src/'sky-angular.bin.gz').read_bytes(),'The low angular source differs: install matching physical transport first'
for file in ('sky-display.json','sky-display.bin.gz','sky-radiance.json'):shutil.copy2(src/file,d/file)
p=d/'world.json';j=json.loads(p.read_text());j['displaySky']='sky-display.json';p.write_text(json.dumps(j,separators=(',',':'))+'\n')
p=d/'optical-module.js';s=p.read_text()
s=s.replace("loadOptics(g,bytes,program,II,full){","loadOptics(g,bytes,program,II,full,displayManifest=null){")
anchor="const probe=g.createTexture();"
assert s.count(anchor)==1
s=s.replace(anchor,"""let displaySky=skyTex;
 if(displayManifest){
  if(displayManifest!=='sky-display.json')throw Error('Invalid display sky path');
  const r=await fetch(displayManifest);if(!r.ok)throw Error('Missing measured HDR daylight');
  const j=await r.json(),w=j.width,h=j.height;
  if(j.encoding!=='rgba16f-linear'||j.bin!=='sky-display.bin.gz'||!Number.isInteger(w)||!Number.isInteger(h)||w<1||h<1||w>g.getParameter(g.MAX_TEXTURE_SIZE)||h>g.getParameter(g.MAX_TEXTURE_SIZE))throw Error('Invalid display sky metadata');
  const raw=await bytes(j.bin);if(raw.byteLength!==w*h*8)throw Error('Invalid display sky size');
  displaySky=g.createTexture();g.bindTexture(g.TEXTURE_2D,displaySky);g.texImage2D(g.TEXTURE_2D,0,g.RGBA16F,w,h,0,g.RGBA,g.HALF_FLOAT,new Uint16Array(raw));g.generateMipmap(g.TEXTURE_2D);
  for(let [k,v]of [[g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,g.REPEAT],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D,k,v);
 }
 const probe=g.createTexture();""")
a="bindSky(p){g.activeTexture(g.TEXTURE7);g.bindTexture(g.TEXTURE_2D,skyTex);"
assert s.count(a)==1
s=s.replace(a,"bindSky(p,display=false){g.activeTexture(g.TEXTURE7);g.bindTexture(g.TEXTURE_2D,display?displaySky:skyTex);")
p.write_text(s)
p=d/'render.js';s=p.read_text()
assert s.count('loadOptics(g,bytes,program,II,full)')==1 and s.count('optics.bindSky(sSky)')==1
p.write_text(s.replace('loadOptics(g,bytes,program,II,full)','loadOptics(g,bytes,program,II,full,W.displaySky)').replace('optics.bindSky(sSky)','optics.bindSky(sSky,true)'))
print(f'Measured display sky {w}x{h}; matching old 96x48 transport retained, separate display sampler reuse.')
