from pathlib import Path
import math,os,subprocess,sys
P=Path(__file__).resolve().parent;T=P.parent;B,Q=map(lambda p:Path(p).resolve(),sys.argv[1:3]);x,y,z=.12,1.605,-27.40
for name,target in [('east',(50,2.25,-29.10)),('west',(-54,2.25,-31.28))]:
 o=Q/(name+'-portal');subprocess.run(list(map(str,[T/'transport','camera',B/'bake-input.f32',B/'optics.bin',T/'day-sky.bin',o.with_suffix('.pfm'),480,270,18,4,3,x,y,z,*target,66])),env=dict(os.environ,YOMI_REFERENCE_MAPS=str(Q/'materials')),check=True);subprocess.run(['python',str(T/'develop.py'),str(o.with_suffix('.pfm')),str(o.with_suffix('.png')),'--curve','daylight','--ev','.03984'],check=True)
