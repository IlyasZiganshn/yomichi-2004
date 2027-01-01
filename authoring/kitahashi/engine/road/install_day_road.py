"""Run on final-stage Aki dist (before or after imports installer)."""
from pathlib import Path
import sys,shutil
this=Path(__file__).resolve().parent; d=Path(sys.argv[1]);t=d/'render.js';s=t.read_text()
if 'createDayRoad' not in s:
 def one(a,b):
  global s
  if s.count(a)!=1:raise ValueError('final renderer road hook '+a[:90])
  s=s.replace(a,b)
 s="import {createDayRoad,roadGLSL} from './day-road.mjs';\n"+s
 one('const lit=II+material+probeGLSL+', 'const lit=II+material+roadGLSL+probeGLSL+')
 one('let dielectric=await loadRough(g,bytes);','let road=await createDayRoad(g);let dielectric=await loadRough(g,bytes);')
 one("g.useProgram(main);bindTex(14,", "g.useProgram(main);road.bind(main);bindTex(14,") if "g.useProgram(main);bindTex(14," in s else one("g.useProgram(main);imports.bindShadow(main);bindTex(14,", "g.useProgram(main);imports.bindShadow(main);road.bind(main);bindTex(14,")
 one('float nl=max(dot(N,sunDir),0.),nv=max(dot(N,V),.001);','if(tile==1&&n.y>.78&&p.y<.6){vec3 oldC=C,oldN=N;measurePavement(p,n,clr,oldC,oldN,C,N,m);}\nfloat nl=max(dot(N,sunDir),0.),nv=max(dot(N,V),.001);')
 t.write_text(s)
shutil.copy2(this/'day-road.mjs',d/'day-road.mjs');shutil.copytree(this/'pack',d/'materials'/'road',dirs_exist_ok=True)
c=d/'CREDITS.txt';v=c.read_text();tag='Daylight road scans'
if tag not in v:c.write_text(v+'\n'+tag+': Asphalt 04 (Jenelle van Heerden, Sergej Majboroda) and Asphalt 02 (Rob Tuytel), Poly Haven, public domain CC0 1.0. https://polyhaven.com/a/asphalt_04 · https://polyhaven.com/a/asphalt_02 . Full sources and transformations: materials/road/MATERIAL-SOURCES.json\n')
print('Installed measured day-road materials.')
