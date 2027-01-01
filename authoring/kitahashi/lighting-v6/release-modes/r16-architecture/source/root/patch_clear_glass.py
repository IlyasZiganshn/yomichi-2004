import sys
from pathlib import Path
dest=Path(sys.argv[1])
for mode in ('','evening','night'):
 root=dest/mode
 p=root/'imports-gltf.mjs';s=p.read_text()
 a="const localEmissive=emissiveOverrides.filter(e=>e.modelId===expectedModelId),usedEmissive=new Set();"
 assert a in s
 s=s.replace(a,a+"""
 // Only clear, physically closed pane sets with audited manifold box topology.
 // Preserve geometry, depth behavior, and prior measured single-sheet path.
 const actualClosedClear=new Set(['aki-hinata|MAT_CLS_Glass','aki-arakawa|MAT_HSA_Glass','aki-kikuya|MAT_DN_Glass','aki-hoshino|MAT_KK_Glass','aki-komatsu|MAT_PF_Glass','arch-takeout|lambert3']);
""",1)
 a="return {label:m.name||'material',thinDielectric:"
 assert a in s
 s=s.replace(a,"return {label:m.name||'material',closedClear:actualClosedClear.has(expectedModelId+'|'+m.name)&&m.alphaMode==='BLEND'&&!m.extras?.yomichiDielectric,thinDielectric:",1);p.write_text(s)
 p=root/'imports-render.mjs';s=p.read_text()
 assert "uniform int iThinPass,iContactOn;" in s;s=s.replace("uniform int iThinPass,iContactOn;","uniform int iThinPass,iContactOn,iClosedClear;",1)
 a="vec3 measuredDiffuse=C.rgb*(1.-f0)*(1.-metal)*baked.rgb;"
 assert a in s
 s=s.replace(a,"""// Closed clear glass draws one Fresnel interface per actual face.
 // The prior diffuse-alpha path gave glass a cloudy opaque surface and stamped the solar shadow on it.
 // Thin dielectric sheets keep their separate already measured two-pass path.
 if(iClosedClear==1){
  float slab=iThinRT(dot(Ng,V),1.5,0.).x;
  float fresnel=slab/max(.0001,2.-slab),opacity=clamp(fresnel+.002*(1.-fresnel),.001,1.);
  vec3 specDirect=sunRGB*nl*sh*(3.141593*D*Vis*F);
  outColour=vec4(max(vec3(0.),(sp+specDirect)/opacity),opacity);return;
 }
 """+a,1)
 a="g.uniform1i(U('alphaBlend'),m.mode==='BLEND'?1:0);"
 assert a in s;s=s.replace(a,a+"g.uniform1i(U('iClosedClear'),m.closedClear?1:0);",1);p.write_text(s)
