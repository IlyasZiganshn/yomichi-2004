from pathlib import Path
import sys,shutil
p,out=map(Path,sys.argv[1:3]);s=p.read_text()
def sub(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b,1)
sub("import {probeGLSL","import {roughGLSL,loadRough} from './rough-ibl.mjs';\nimport {probeGLSL")
sub("material+probeGLSL+skyGLSL+", "material+probeGLSL+roughGLSL+skyGLSL+")
sub("if(kind==4){vec3 R=reflect", "if(kind!=4&&kind!=1)L+=yRoughLightSide(p,N,dot(n,V)<0.?-normalize(n):normalize(n),V,nv,r,F0);\nif(kind==4){vec3 R=reflect")
sub("let optics=await loadOptics","let dielectric=await loadRough(g,bytes);let optics=await loadOptics")
sub("g.useProgram(main);optics.bind(main);","g.useProgram(main);optics.bind(main);dielectric.bind(main);")
out.write_text(s);shutil.copy(Path(__file__).with_name('rough-ibl.mjs'),out.parent/'rough-ibl.mjs')
