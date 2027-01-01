import shutil,sys
from pathlib import Path
base=Path(__file__).resolve().parent
site=Path(sys.argv[1]).resolve()
for name in ('district-edge.mjs','edge-scene.bin.gz','edge-layout.json'):
 shutil.copy2(base/name,site/name)
shutil.copytree(base/'edge-materials',site/'edge-materials',dirs_exist_ok=True)
for mode in ('','evening','night'):
 p=site/mode/'render.js';s=p.read_text();s=s.replace('district-edge.mjs?v=edge1','district-edge.mjs?v=edge16')
 # expose diagnostics without changing existing render paths
 s=s.replace('people:{active:0},crossing:', 'districtEdge:districtEdge.stats(),people:{active:0},crossing:')
 p.write_text(s)
