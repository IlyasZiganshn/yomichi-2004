from pathlib import Path
import re
D=Path('r22-south')
for mode in ['', 'evening','night']:
 for f in ['render.js','main.js','index.html','imports-render.mjs','town-field.mjs','contact-atlas.mjs','optical-module.js','night-sky-cube.mjs']:
  p=D/mode/f
  if p.exists():
   s=p.read_text()
   # Existing physical/light-loading cache keys changed only for this staged candidate.
   s=s.replace('r20physical','r22south').replace('r20glass','r22south').replace('r21curb','r22south')
   s=s.replace("'./mixed-sun.mjs'","'./mixed-sun.mjs?v=r22south'");p.write_text(s)
