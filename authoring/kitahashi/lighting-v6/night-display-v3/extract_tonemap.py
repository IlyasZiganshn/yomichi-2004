import re,argparse
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('render',type=Path);p.add_argument('transfer',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
s=a.render.read_text();ph=a.transfer.read_text();II='#version 300 es\nprecision highp float;precision highp int;\n'
full=re.search(r'const full=II\+`([^`]+)`;',s).group(1);tonemap=re.search(r'const tonemap=II\+transferGLSL\+`([^`]+)`;',s).group(1);transfer=re.search(r'export const transferGLSL=`([^`]+)`;',ph).group(1);a.out.mkdir()
(a.out/'tonemap.vert').write_text(II+full);(a.out/'tonemap.frag').write_text(II+transfer+tonemap)
