from pathlib import Path
import sys
p=Path(__file__).resolve().parents[1]/'proof/link_shaders.py';base=p.read_text().split('d=Path(sys.argv[1]);')[0];exec(base)
d=Path(sys.argv[1]);k=(d/'photographer-render.mjs').read_text();cross=(d/'crossing-render.js').read_text();imp=(d/'imports-render.mjs').read_text()
def cut(s,m):return s[s.index(m)+len(m):].split('`')[0]
head='#version 300 es\nprecision highp float;precision highp int;\n';dyn=cut(cross,'export const dynamicShadowGLSL=`');stat=cut(imp,'export const importedShadowGLSL=`');v=head+cut(k,'const vsrc=H+`');f=head+dyn+stat+cut(k,'H+dyn+imp+`');print(json.dumps(dict(renderer=fn(G,'glGetString',B,U)(0x1F01).decode(),HoshinoSunDepth=program(v,head+'void main(){}'),HoshinoNormalMappedGGX=program(v,f),actualCombinedAtlasFunctions=('photographerVisibility' in f and 'residentVisibility'in f and 'crossingVisibility'in f),pixelDraw=False)))
