from pathlib import Path
D=Path('r22-south')
for mode in ['','evening','night']:
 root=D/mode
 p=root/'town-field.mjs';s=p.read_text();assert 'gridLo=[-32,-2,-82]'in s and 'dims=[53,10,66]'in s;s=s.replace('gridLo=[-32,-2,-82]','gridLo=[-48,-2,-82]').replace('dims=[53,10,66]','dims=[61,10,72]').replace("u.searchParams.set('v','r21curb')","u.searchParams.set('v','r22south')");p.write_text(s)
 p=root/'mixed-sun.mjs';s=p.read_text();old="if(min(u.x,u.y)<=0.||max(u.x,u.y)>=1.){u=(P.xz+vec2(23.,74.))/vec2(38.,39.);dx=gx/vec2(38.,39.);dy=gy/vec2(38.,39.);layer=5;}"
 assert old in s;s=s.replace(old,old+"\n if(layer==5&&(min(u.x,u.y)<=0.||max(u.x,u.y)>=1.)&&textureSize("+chr(36)+"{atlas},0).z>=7){u=vec2((P.z-14.)/46.5,(P.x+46.)/61.5);dx=vec2(gx.y/46.5,gx.x/61.5);dy=vec2(gy.y/46.5,gy.x/61.5);layer=6;}") # template interpolation, same source as native/import shaders
 p.write_text(s)
 p=root/'render.js';s=p.read_text();assert 'glayers=gm===0x364e5553?6:'in s;s=s.replace('glayers=gm===0x364e5553?6:','glayers=gm===0x374e5553?7:gm===0x364e5553?6:').replace('gm!==0x364e5553)||','gm!==0x364e5553&&gm!==0x374e5553)||');p.write_text(s)
print('Runtime expanded exact GI field and SUN7 support. Actual source transport still pending.')
