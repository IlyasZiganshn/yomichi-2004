from pathlib import Path
import re
D=Path('r21-curb')
for mode in ['', 'evening','night']:
 for f in ['render.js','main.js','index.html','imports-render.mjs','town-field.mjs','contact-atlas.mjs','optical-module.js','night-sky-cube.mjs']:
  p=D/mode/f
  if p.exists():
   s=p.read_text()
   # Existing physical/light-loading cache keys changed only for this staged candidate.
   s=s.replace('r20physical','r21curb').replace('r20glass','r21curb')
   p.write_text(s)
