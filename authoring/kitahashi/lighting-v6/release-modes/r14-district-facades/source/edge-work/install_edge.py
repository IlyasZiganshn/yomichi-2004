from pathlib import Path
import shutil,os
root=Path(__import__('sys').argv[1]).resolve(); here=Path(__file__).resolve().parent
for f in ['district-edge.mjs','edge-light-coeff.mjs','edge-scene.bin.gz','edge-layout.json']:
 shutil.copy2(here/f,root/f)
for mode in ['','evening','night']:
 d=root/mode
 p=d/'render.js';s=p.read_text();prefix='../' if mode else './'
 # Atomic replacement breaks hardlinks to original root copy.
 src=f"import {{createDistrictEdge}} from '{prefix}district-edge.mjs?v=edge1';\n"
 if s.startswith(src):continue
 s=src+s
 anchor="assertGraphics(g,'модели и свет');"
 assert s.count(anchor)==1
 s=s.replace(anchor,anchor+"const districtEdge=await createDistrictEdge(g,{program,arrays,profile:PROFILE,optics,skyGLSL,bytes});assertGraphics(g,'окрестности квартала');")
 anchor="g.enable(g.DEPTH_TEST);imports.draw(vM,vP,clip,false,passMirror,cullM);"
 assert s.count(anchor)==1
 s=s.replace(anchor,"g.enable(g.DEPTH_TEST);districtEdge.draw(vM,vP,clip,time);imports.draw(vM,vP,clip,false,passMirror,cullM);")
 tmp=p.with_suffix('.edge.tmp');tmp.write_text(s);os.replace(tmp,p)
 # Do not override parent's release version; candidate can keep current URL.
