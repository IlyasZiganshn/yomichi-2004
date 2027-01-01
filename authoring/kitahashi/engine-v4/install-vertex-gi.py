#!/usr/bin/env python3
"""Isolated v4 runtime draft, never on public/frozen V2 or sealed V3."""
from pathlib import Path
import sys,shutil
d=Path(sys.argv[1]).resolve();home=Path(__file__).resolve().parent
if d.name in {'candidate-v2-play','v2stage','v3-sealed','v3-cooked-partial','v3-authored','fixture'}:raise SystemExit('Frozen V2/V3 forbidden')
def ch(s,a,b):
 if s.count(a)!=1:raise ValueError('surface irradiance anchor changed: '+a[:100]+' count='+str(s.count(a)))
 return s.replace(a,b)
p=d/'imports-gltf.mjs';s=p.read_text()
s=ch(s,'nodes.push({geom:primitive(nd.mesh,j),matrix:mt});','nodes.push({geom:primitive(nd.mesh,j),matrix:mt,nodeIndex:i,meshIndex:nd.mesh,primitiveIndex:j});')
p2=d/'imports-render.mjs';r=p2.read_text();r="import {loadVertexGI} from './vertex-gi.mjs';\n"+r
r=ch(r,'const vertex=head+','const depthVertex=head+')
anchor='const sampling='
gi="""const vertex=depthVertex.replace('layout(location=13)in vec4 pr;','layout(location=13)in vec4 pr;layout(location=14)in float bakedBase;uniform highp sampler2D iVertexGI;')
 .replace('out vec3 wp,wn;out vec4 wt,col;out vec2 uv0,uv1;flat out vec4 field;',@BT@out vec3 wp,wn;out vec4 wt,col;out vec2 uv0,uv1;flat out vec4 field;
 out vec4 giFront,giBack;
 vec4 iGISample(int k){ivec2 wh=textureSize(iVertexGI,0);return texelFetch(iVertexGI,ivec2(k%wh.x,k/wh.x),0);}
@BT@)
 .replace('gl_Position=vM*p;',@BT@giFront=vec4(0.);giBack=vec4(0.);if(bakedBase>=0.){int at=int(bakedBase+.5)+2*gl_VertexID;giFront=iGISample(at);giBack=iGISample(at+1);}gl_Position=vM*p;
@BT@);
"""
r=ch(r,anchor,gi.replace("@BT@",chr(96))+anchor)
r=ch(r,'depthProgram=program(g,vertex,shadow)','depthProgram=program(g,depthVertex,shadow)')
r=ch(r,'uniform mat4 oldLM;uniform highp sampler2DShadow oldShadow;','in vec4 giFront,giBack;uniform mat4 oldLM;uniform highp sampler2DShadow oldShadow;')
r=ch(r,"float ao=mix(1.,texture(aoTex,tx(3,uvSet.w)).r,material.w);vec3 ambient=C.rgb*(1.-f0)*(1.-metal)*E;",
'''// Perspective-correct irradiance evaluated at the authored smooth normal.
 // Exact two-sided surface selection. Only actual indirect diffuse changes.
 vec4 baked=gl_FrontFacing?giFront:giBack;float measured=smoothstep(.55,.999,baked.a);
 if(measured>.00001)E=mix(E,max(vec3(0.),baked.rgb/max(.001,baked.a)),measured);
 float ao=mix(1.,texture(aoTex,tx(3,uvSet.w)).r,material.w);vec3 ambient=C.rgb*(1.-f0)*(1.-metal)*E;''')
r=ch(r,'vec3 L=direct+(ambient+sp)*ao+emFactor*texture(emTex,tx(4,uvEm)).rgb;',
'''// Measured diffuse already contains actual modeled contact occlusion.
 // Do not multiply it by the same authored macro-AO a second time.
 // Keep authored AO on probe-based specular and entirely unmeasured rows.
 vec3 indirect=(ambient+sp)*ao;if(measured>.00001)indirect=ambient*mix(ao,1.,measured)+sp*ao;
 vec3 L=direct+indirect+emFactor*texture(emTex,tx(4,uvEm)).rgb;''')
r=ch(r,'pfield=irr.positions,town=await createTownField(g,base,irr);','pfield=irr.positions,town=await createTownField(g,base,irr),vertexGI=await loadVertexGI(g,doc,irr,base);')
r=ch(r,'for(const ob of doc.instances){let model=table.get(ob.model);','for(let instanceIndex=0;instanceIndex<doc.instances.length;instanceIndex++){let ob=doc.instances[instanceIndex],model=table.get(ob.model);')
r=ch(r,'near[0][0],b[0],k,sign]),box,center,','near[0][0],b[0],k,sign,vertexGI.offset(instanceIndex,ob.model,node)]),box,center,')
r=ch(r,'for(let b of batches){\n  let geom=b.geom;','vertexGI.assertUsed();\n for(let b of batches){\n  let geom=b.geom;')
r=ch(r,'new Float32Array(b.rows.length*29)','new Float32Array(b.rows.length*30)')
r=ch(r,'g.vertexAttribPointer(i,size,g.FLOAT,false,116,off*4);g.vertexAttribDivisor(i,1);}','g.vertexAttribPointer(i,size,g.FLOAT,false,120,off*4);g.vertexAttribDivisor(i,1);}\n  g.enableVertexAttribArray(14);g.vertexAttribPointer(14,1,g.FLOAT,false,120,116);g.vertexAttribDivisor(14,1);')
r=ch(r,'b.staging.set(rows[j].data,j*29);','b.staging.set(rows[j].data,j*30);')
r=ch(r,'0,rows.length*29);','0,rows.length*30);')
r=ch(r,'town.bind(U);bindShadow(pr);','town.bind(U);vertexGI.bind(U);bindShadow(pr);')
r=ch(r,'textureStorage:gpu.stats(),primitives:','textureStorage:gpu.stats(),surfaceIrradiance:vertexGI.stats(),primitives:')
if '--check-only' in sys.argv:print('V4 vertex source ABI anchors valid; no writes performed.');sys.exit(0)
p.write_text(s);p2.write_text(r);shutil.copy2(home/'vertex-gi.mjs',d/'vertex-gi.mjs')
print('V4 per-instance two-sided surface irradiance source staged; requires physical receipt + actual QA.')
