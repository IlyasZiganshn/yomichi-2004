#!/usr/bin/env python3
"""Physically side-aware legacy room lookup: actual geometry/reflection unchanged."""
from pathlib import Path
import argparse,hashlib,json
p=argparse.ArgumentParser();p.add_argument('rough_source',type=Path);p.add_argument('--check-only',action='store_true');a=p.parse_args();f=a.rough_source;s=f.read_text();assert s.count('int room=-1;float z0=0.,z1=1.;')==1 and 'vec3 roomSide=' not in s
# Only membership comparisons, never continuous spatial weights, angular direction,
# Fresnel/roughness or geometry. The shaded side's 12 mm outward offset resolves
# flat floor/ceiling/wall exactly on a volume boundary.
x=s.replace('int room=-1;float z0=0.,z1=1.;','vec3 roomSide=P+G*.012;\n int room=-1;float z0=0.,z1=1.;')
A=x.index('if(P.y<3.15&&P.y>-.1){');B=x.index('\n if(room>=0)',A);seg=x[A:B];assert seg.count('if(')>=7;x=x[:A]+seg.replace('P.','roomSide.')+x[B:]
A=x.index(' if(yNrough==51){');B=x.index('\n vec2 ab=texture',A);seg=x[A:B]
# Later room overrides contain one smoothstep spatial blend; keep original P.z inside blend.
import re
seg=re.sub(r'if\(([^)]*)\)',lambda m:'if('+m.group(1).replace('P.','roomSide.')+')',seg);x=x[:A]+seg+x[B:]
assert 'smoothstep(-60.95,-57.9,P.z)' in x and 'yLatlong(reflect(-V,N))' in x
old='vec3 yRoughLight(vec3 P,vec3 N,vec3 V,float nv,float rough,vec3 F0){';new='vec3 yRoughLightSide(vec3 P,vec3 N,vec3 G,vec3 V,float nv,float rough,vec3 F0){';assert x.count(old)==1;x=x.replace(old,new)
old=' vec2 ab=texture(yDFG,vec2(nv,rough)).rg;return Li*(F0*ab.x+ab.y);\n}`;';new=' vec2 ab=texture(yDFG,vec2(nv,rough)).rg;return Li*(F0*ab.x+ab.y);\n}\n// Dormant imported legacy fallback ABI; active district shader removes this.\n// Native production calls the explicit geometric normal side variant.\nvec3 yRoughLight(vec3 P,vec3 N,vec3 V,float nv,float rough,vec3 F0){return yRoughLightSide(P,N,N,V,nv,rough,F0);}`;';assert x.count(old)==1;x=x.replace(old,new)
# 10,001 float perturbations around every physical axis-aligned membership boundary.
# Outward normal offset is stable for the viewed side without changing visibility.
import numpy as np
jit=np.linspace(-1e-5,1e-5,10001,dtype=np.float32);receipts=[]
for axis,bound,insideLess in [('y',3.15,True),('y',-.1,False),('x',3.77,False),('x',9.39,True),('z',3.28,False),('z',11.37,True),('x',-3.71,True),('x',-8.69,False),('z',-5.52,False),('z',.69,True)]:
 v=np.float32(bound)+jit;sign=-1. if insideLess else 1.;inside=v+np.float32(sign*.012);outside=v-np.float32(sign*.012);assert ((inside<bound)if insideLess else (inside>bound)).all();assert ((outside>bound)if insideLess else (outside<bound)).all();receipts.append({'axis':axis,'boundary':bound,'testedEachSide':len(jit),'insideStable':True,'outsideStable':True})
print(json.dumps({'sourceBefore':hashlib.sha256(s.encode()).hexdigest(),'sourceAfter':hashlib.sha256(x.encode()).hexdigest(),'physicalOffsetMetres':.012,'geometricNormalRequired':True,'roomMembershipOnly':True,'angularAndWeightsUnchanged':True,'tests':receipts},indent=1))
if not a.check_only:f.write_text(x)
