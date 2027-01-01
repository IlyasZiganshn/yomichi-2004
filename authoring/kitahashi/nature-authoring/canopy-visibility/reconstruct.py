"""Reconstruct ALL locked pre-cook model derivatives from the original adapted GLBs. Arguments: <pre-visibility source asset root containing nature and courtyard> <fresh output directory>. C++17 and NumPy/Pillow required; no network or site writes."""
from pathlib import Path
import sys,os,shutil,subprocess,hashlib,json,tempfile,importlib.util
P=Path(__file__).resolve().parent;src,dst=map(Path,sys.argv[1:3]);assert not dst.exists(),'Fresh output required';dst.mkdir(parents=True);facts=json.loads((P/'asset-lock.json').read_text())['models']
with tempfile.TemporaryDirectory()as tmp:
 t=Path(tmp);shutil.copyfile(P/'bake_canopy.py',t/'bake_canopy.py');subprocess.run(['c++','-O3','-std=c++17','-fopenmp',str(P/'canopy.cpp'),'-o',str(t/'canopy')],check=True);spec=importlib.util.spec_from_file_location('model_ao',t/'bake_canopy.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 for j in facts:
  sf=src/j['asset'];df=dst/j['asset'];assert hashlib.sha256(sf.read_bytes()).hexdigest()==j['authoredInputSHA256'],j['asset'];df.parent.mkdir(parents=True,exist_ok=True);r=mod.build(sf,df,j['raysPerSample']);assert r['outputSHA']==j['modelForNativeCaptureAndGPUCookSHA256'],r;print(j['asset'],r['outputSHA'],flush=True)
