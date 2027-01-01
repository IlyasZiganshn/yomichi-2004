import shutil,json,sys,hashlib
from pathlib import Path
dest=Path(sys.argv[1]);src=Path('r16-root/sign-r16')
data=json.load(open(src/'receipt.json'))
fn='sign-originals-r16.webp'
shader='''// Source aspect signage atlas; explicit derivatives and extruded borders avoid FXC gradient loops or mip bleeding.
vec3 ySignPaint(vec2 q,int tile,vec2 dx,vec2 dy){
 vec4 r=vec4(16.,16.,992.,108.);
 if(tile==15)r=vec4(16.,172.,768.,105.);
 else if(tile==16)r=vec4(16.,312.,768.,82.);
 else if(tile==17)r=vec4(816.,172.,128.,256.);
 else if(tile==18)r=vec4(816.,460.,160.,288.);
 else if(tile==19)r=vec4(16.,440.,768.,256.);
 vec2 scale=(r.zw-vec2(1.))/1024.;
 vec2 tex=(r.xy+vec2(.5))/1024.+clamp(q,vec2(0.),vec2(1.))*scale;
 vec2 gx=dx*scale,gy=dy*scale;
 float span=max(length(gx),length(gy));
 float factor=min(1.,(8./1024.)/max(span,.000001));
 return textureGrad(dayRoadColor,vec3(tex,2.),gx*factor,gy*factor).rgb;
}
'''
for mode in ('','evening','night'):
 p=dest/mode
 target=p/'materials/road'/fn;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src/fn,target)
 t=p/'day-road.mjs';s=t.read_text();assert "uniform highp sampler2DArray dayRoadSurface;" in s
 s=s.replace("uniform highp sampler2DArray dayRoadSurface;","uniform highp sampler2DArray dayRoadSurface;\n"+shader,1)
 s=s.replace("['surface0-color.webp','surface1-color.webp']","['surface0-color.webp','surface1-color.webp','"+fn+"']",1)
 old="return createImageBitmap(await resp.blob(),{colorSpaceConversion:'none',premultiplyAlpha:'none',imageOrientation:'none'});"
 new="let blob=await resp.blob();if(n==='"+fn+"'){const a=await blob.arrayBuffer(),h=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a)),v=>v.toString(16).padStart(2,'0')).join('');if(h!=='"+data['atlasSHA256']+"')throw Error('Sign atlas hash mismatch');}return createImageBitmap(blob,{colorSpaceConversion:'none',premultiplyAlpha:'none',imageOrientation:'none'});"
 assert old in s;s=s.replace(old,new,1);t.write_text(s)
 r=p/'render.js';s=r.read_text()
 assert "from './day-road.mjs';" in s;s=s.replace("from './day-road.mjs';","from './day-road.mjs?v=r16';",1)
 a="vec3 C=lin(clamp((tile>=14&&tile<=19)?t.rgb:clr*(tile==0?vec3(1.):t.rgb/max(mean[tile],vec3(.1))),.008,1.));"
 assert a in s
 s=s.replace(a,"vec3 C=lin(clamp((tile>=14&&tile<=19)?t.rgb:clr*(tile==0?vec3(1.):t.rgb/max(mean[tile],vec3(.1))),.008,1.));vec2 ySignDx=dFdx(uv),ySignDy=dFdy(uv);if(tile>=14&&tile<=19)C=ySignPaint(uv,tile,ySignDx,ySignDy);",1)
 r.write_text(s)
