from pathlib import Path
import tempfile,subprocess,json,sys,os
P=Path(__file__).resolve().parents[1];import bake_canopy
with tempfile.TemporaryDirectory()as p:
 T=Path(p);subprocess.run(['g++','-O3','-std=c++17','-fopenmp',str(P/'authoring/canopy.cpp'),'-o',str(T/'canopy')],check=True);bake_canopy.P=T
 A=[]
 for raw in sorted((P/'source').glob('*-raw.glb')):
  n=raw.stem.replace('-raw','');u=bake_canopy.build(raw,P/'pack/nature'/(n+'.glb'),80);A.append(u);print(n,u['triangles'],u['uniquePositionsNormals'],flush=True);(P/'QA/canopy-transport.json').write_text(json.dumps(A,indent=2))
