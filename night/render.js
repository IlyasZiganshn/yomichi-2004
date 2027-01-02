import {createFarTerrain} from '../terrain-far.mjs?v=r28phys';
import {createDistrictEdge} from '../district-edge.mjs?v=r24latedepth';
import {compatible,graphicsBudget,assertGraphics,drainGpu} from './gpu-budget.mjs?v=r11';
import {PROFILE} from './lighting-profile.mjs?v=r46physical';
import {mixedSunGLSL} from './mixed-sun.mjs?v=r46physical';
import {frameTiming} from './frame-timing.mjs';
import {createDayRoad,roadGLSL} from './day-road.mjs?v=r16';
import {createImportsRenderer, importedShadowGLSL} from './imports-render.mjs?v=r46physical';
import {createCrossingRenderer,dynamicShadowGLSL} from './crossing-render.js?v=r46physical';
import {packets}from './chunks.js?v=kosen16';
import {loadKosenMask} from '../kosen-static.mjs?v=r39source';
import {planarGLSL,makePlanars} from './planars.mjs?v=r12';
import {daylightGain,transferGLSL} from './photographic.mjs';
import {roughGLSL,loadRough} from './rough-ibl.mjs?v=r12';
import {probeGLSL,skyGLSL,nightSkyDisplayGLSL,loadOptics} from './optical-module.js?v=r46physical';
import {normalize,cross,mul,look,persp,ortho}from './math.js';
const SUN=normalize(PROFILE.solarDirection),WHITE=PROFILE.solarEoverPi;const II='#version 300 es\nprecision highp float;precision highp int;\n';
const unpack=II+`layout(location=0)in vec3 aPos;layout(location=1)in vec4 aNormFlag;layout(location=2)in vec2 aUv;layout(location=3)in vec4 aColorTile;
out vec2 yBary;out vec3 p;out vec3 n;out vec2 uv;out vec3 clr;flat out int kind;flat out int tile;flat out int tri;uniform mat4 mvp;uniform float time;uniform float repairStroke;
void main(){p=aPos;kind=int(round(aNormFlag.w*127.));tile=int(round(aColorTile.w*255.));tri=gl_VertexID/3;if((tri>=204320&&tri<204360)||(tri>=204360&&tri<204392))p.y+=repairStroke;int corner=gl_VertexID%3;yBary=vec2(corner==1?1.:0.,corner==2?1.:0.);n=normalize(aNormFlag.xyz);uv=aUv;clr=aColorTile.rgb;
if(kind==2||tile==20){float sway=sin(aPos.x*.79+aPos.z*.48+time*1.7)*.005+sin(aPos.x*2.08-time*1.08)*.002;p.x+=sway*smoothstep(1.3,5.,p.y);p.z+=sway*.38;}
gl_Position=mvp*vec4(p,1.);}`;
const material= `in vec2 yBary;in vec3 p;in vec3 n;in vec3 clr;in vec2 uv;flat in int kind;flat in int tile;flat in int tri;
uniform highp sampler2DArray colorTex;uniform highp sampler2DArray surfaceTex;uniform vec3 mean[24];`;
const depths=II+material+`void main(){if(kind==1)discard;if(kind==2&&tile>=8&&texture(colorTex,vec3(uv,float(tile))).a<.5)discard;}`;
const lit=II+material+roadGLSL+probeGLSL+roughGLSL+skyGLSL+planarGLSL+dynamicShadowGLSL+importedShadowGLSL+`uniform highp sampler2D sm;uniform highp sampler2DArray yGroundSun;uniform vec2 yGroundZ;uniform float yGroundWest;uniform highp sampler2D irradiance;uniform highp sampler2D ySurface;uniform vec3 eye;uniform mat4 lm;uniform vec3 sunDir;uniform vec3 sunRGB;uniform float sRes;uniform int triCount;uniform float atmWet;uniform int transparentOnly;
out vec4 outColor;
${mixedSunGLSL('yGroundSun')}
const float PI=3.14159265;
vec3 lin(vec3 c){return mix(c/12.92,pow((c+.055)/1.055,vec3(2.4)),step(vec3(.04045),c));}
vec3 sky(vec3 v){return ySky(normalize(v));}
float visibility(vec3 P,vec3 N){
 vec2 measured=yMixedSun(P,n);if(kind==2||kind==1)measured=vec2(1.,0.);
 if(measured.y>.999)return measured.x*crossingVisibility(P,N);
 float x0=-6.,xl=12.,z0=yGroundZ.x,zl=yGroundZ.y;float gy=(P.z-z0)/zl,sl=floor(gy);
 if(textureSize(yGroundSun,0).z>=4&&P.z< -37.&&P.z>= -72.&&P.x>=yGroundWest&&P.x<14.&&(P.z< -52.||P.x< -6.||P.x>=6.)){sl=P.x< -2.?2.:3.;x0=sl<3.?yGroundWest:-2.;xl=sl<3.?-2.-yGroundWest:16.;z0=-72.;zl=35.;gy=(P.z-z0)/zl;}else{gy-=sl;if(sl>=2.)sl=-1.;}vec2 guv=vec2((P.x-x0)/xl,gy);
 if((tile==1||tile==6||tile==7)&&n.y>.82&&guv.x>.001&&guv.x<.999&&sl>=0.&&sl<float(textureSize(yGroundSun,0).z)){
  vec2 field=textureGrad(yGroundSun,vec3(guv,sl),vec2(dFdx(P.x)/xl,dFdx(P.z)/zl),vec2(dFdy(P.x)/xl,dFdy(P.z)/zl)).rg;float h=-.16+.62*(field.g*255.-1.)/254.;
  if(field.g>.003 && abs(h-P.y)<.022)return mix(field.r*importedVisibility(P,N),measured.x,measured.y)*crossingVisibility(P,N);
 }
 vec4 v=lm*vec4(P+N*.016,1.);vec3 c=v.xyz*.5+.5;float sum=0.;float bias=.00016+.00032*(1.-clamp(dot(N,sunDir),0.,1.));for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)sum+=yDepthCompare(sm,vec3(c.xy+vec2(x,y)/sRes,c.z-bias));return mix(sum/9.*importedVisibility(P,N),measured.x,measured.y)*crossingVisibility(P,N);}
void main(){if(dot(yClip,vec4(p,1.))<0.)discard;if((transparentOnly==0&&kind==1)||(transparentOnly==1&&kind!=1))discard;
vec4 t=texture(colorTex,vec3(uv,float(tile)));if(kind==2&&tile>=8&&t.a<.5)discard;vec3 m=texture(surfaceTex,vec3(uv,float(tile))).rgb;
vec3 C=lin(clamp((tile>=14&&tile<=19)?t.rgb:clr*(tile==0?vec3(1.):t.rgb/max(mean[tile],vec3(.1))),.008,1.));vec2 ySignDx=dFdx(uv),ySignDy=dFdy(uv);if(tile>=14&&tile<=19)C=ySignPaint(uv,tile,ySignDx,ySignDy);vec3 N=normalize(n),V=normalize(eye-p);if(dot(N,V)<0.)N=-N;
vec3 dp1=dFdx(p),dp2=dFdy(p);vec2 du=dFdx(uv),dv=dFdy(uv);float det=du.x*dv.y-du.y*dv.x;vec3 T=dp1*dv.y-dp2*du.y;T-=N*dot(N,T);
if(abs(det)>.0000001&&dot(T,T)>.000000000001&&tile!=0){T=normalize(T)*sign(det);vec3 B=normalize(cross(N,T))*sign(det);vec2 xy=(m.rg*2.-1.)*.64;N=normalize(T*xy.x+B*xy.y+N*sqrt(max(.02,1.-dot(xy,xy))));}
if(tile==1&&n.y>.78&&p.y<.6){vec3 oldC=C,oldN=N;measurePavement(p,n,clr,oldC,oldN,C,N,m);}
float nl=max(dot(N,sunDir),0.),nv=max(dot(N,V),.001);ivec2 wh=textureSize(irradiance,0);vec4 field=texelFetch(irradiance,ivec2(tri%wh.x,tri/wh.x),0);vec4 opposite=texelFetch(irradiance,ivec2((tri+triCount)%wh.x,(tri+triCount)/wh.x),0);if(kind==2&&dot(n,V)<0.){vec4 temp=field;field=opposite;opposite=temp;}if(field.a<0.){int k=int(-field.a-1.),j=2*triCount+k;ivec2 atlas=textureSize(ySurface,0);vec4 rect=texelFetch(irradiance,ivec2(j%wh.x,j/wh.x),0);vec2 coord=(rect.xy+.5+clamp(yBary,vec2(0.),vec2(1.))*(rect.z-1.))/vec2(atlas);field.rgb=textureLod(ySurface,coord,0.).rgb;}float shadow=visibility(p,N);
vec3 H=normalize(sunDir+V);float nh=max(dot(N,H),0.),vh=max(dot(V,H),0.);float r=kind==1?.10:kind==4?.37:clamp(m.b,.32,.98);if(atmWet>0.&&tile==1){r=mix(r,.17,atmWet);C*=mix(1.,.58,atmWet);}
float a=r*r,a2=a*a,d=nh*nh*(a2-1.)+1.;float D=a2/max(PI*d*d,.0000001);
float G=2.*nl/max(.001,nl+sqrt(a2+(1.-a2)*nl*nl))*2.*nv/max(.001,nv+sqrt(a2+(1.-a2)*nv*nv));vec3 F0=kind==4?mix(vec3(.38),C,.35):vec3(.038);vec3 F=F0+(1.-F0)*pow(1.-vh,5.);
vec3 L=C*(field.rgb+sunRGB*nl*shadow)*(1.-F0)+sunRGB*PI*nl*shadow*D*G*F/max(.002,4.*nl*nv);
if(kind==2){L+=vec3(.024,.084,.010)*(opposite.rgb+sunRGB*max(dot(-N,sunDir),0.)*max(shadow,opposite.a));}
if(kind!=4&&kind!=1)L+=yRoughLightSide(p,N,dot(n,V)<0.?-normalize(n):normalize(n),V,nv,r,F0);
if(kind==4){vec3 R=reflect(-V,N);vec3 glossy=yReflection(p,R,r);vec3 Fv=F0+(1.-F0)*pow(1.-nv,5.);L+=glossy*Fv;}
if(kind==1){float f=.04258+.95742*pow(1.-nv,5.);float R=2.*f/(1.+f);vec3 capture=yMirroredGlass(p,V,N,.07);float T=(1.-R)*.994;outColor=vec4(capture*R/max(1.-T,.00001),1.-T);return;}
float depth=length(p-eye);L=mix(L,sky(normalize(p-eye)),1.-exp(-depth*.00085));outColor=vec4(max(L,vec3(0.)),1.);}`;
const full=II+`out vec2 uv;void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));uv=p;gl_Position=vec4(p*2.-1.,0.,1.);}`;
const atmosphere=II+nightSkyDisplayGLSL+`in vec2 uv;out vec4 o;uniform vec3 fw,rt,up,sunDir;uniform float aspect,tanF;void main(){vec2 k=uv*2.-1.;vec3 d=normalize(fw+rt*k.x*tanF*aspect+up*k.y*tanF);float g=max(dot(d,sunDir),0.);
float antialias=max(.0000004,fwidth(g));float disk=smoothstep(.99998922-antialias,.99998922+antialias,g);
vec3 s=yNightSky(d)+disk*vec3(0.000000000000,0.000000000000,0.000000000000);
o=vec4(min(vec3(60000.),s),0.);}`;
const tonemap=II+transferGLSL+`in vec2 uv;out vec4 o;uniform sampler2D scene;uniform sampler2D meter;uniform vec2 viewUV;uniform float exposure;uniform float yScreenAA;
// The HDR alpha marks sky (0) versus opaque geometry (1); blended
// glass may have intermediate alpha. It is evidence, not sample-perfect coverage.
vec4 scenePixel(vec2 q){vec2 t=1./vec2(textureSize(scene,0));return textureLod(scene,clamp(q,t*.5,viewUV-t*.5),0.);}
vec3 mapPixel(vec2 q,float scale){return yPhotographic(scenePixel(q).rgb*scale);}
float screenLuma(vec3 c){return dot(c,vec3(.299,.587,.114));}
vec3 reconstructEdge(vec2 q,float scale){
 vec4 c0=scenePixel(q);vec3 C=yPhotographic(c0.rgb*scale);if(yScreenAA<.001)return C;
 vec2 t=1./vec2(textureSize(scene,0));vec2 dx=vec2(t.x,0.),dy=vec2(0.,t.y);
 vec4 a0=scenePixel(q+dy),b0=scenePixel(q-dy),d0=scenePixel(q+dx),e0=scenePixel(q-dx);
 vec3 A=yPhotographic(a0.rgb*scale),B=yPhotographic(b0.rgb*scale),D=yPhotographic(d0.rgb*scale),E=yPhotographic(e0.rgb*scale);
 float c=screenLuma(C),n=screenLuma(A),s=screenLuma(B),e=screenLuma(D),w=screenLuma(E);
 float lo=min(c,min(min(n,s),min(e,w))),hi=max(c,max(max(n,s),max(e,w))),span=hi-lo;
 if(span<max(.0312,.125*hi))return C;
 vec4 ne0=scenePixel(q+dx+dy),nw0=scenePixel(q-dx+dy),se0=scenePixel(q+dx-dy),sw0=scenePixel(q-dx-dy);
 float alo=min(c0.a,min(min(a0.a,b0.a),min(d0.a,e0.a))),ahi=max(c0.a,max(max(a0.a,b0.a),max(d0.a,e0.a)));
 alo=min(alo,min(min(ne0.a,nw0.a),min(se0.a,sw0.a)));ahi=max(ahi,max(max(ne0.a,nw0.a),max(se0.a,sw0.a)));
 // Do not filter a purely celestial footprint. In particular, never reinterpret
 // catalog stars as unresolved material detail. This retains the original point flux sampling.
 if(ahi<=.0001)return C;
 vec3 NE=yPhotographic(ne0.rgb*scale),NW=yPhotographic(nw0.rgb*scale),SE=yPhotographic(se0.rgb*scale),SW=yPhotographic(sw0.rgb*scale);
 float ne=screenLuma(NE),nw=screenLuma(NW),se=screenLuma(SE),sw=screenLuma(SW);
 float lmean=(2.*(n+s+e+w)+ne+nw+se+sw)/12.;
 float ratio=clamp(abs(c-lmean)/max(span,1e-6),0.,1.);
 float sub=smoothstep(.30,.94,ratio);
 vec3 neighbourhood=(2.*(A+B+D+E)+NE+NW+SE+SW)/12.;
 float gx=(ne+2.*e+se)-(nw+2.*w+sw),gy=(ne+2.*n+nw)-(se+2.*s+sw);
 float normalAmount=length(vec2(gx,gy));
 vec2 grad=normalize(vec2(gx,gy)+vec2(1e-12));
 vec2 along=vec2(-grad.y,grad.x)*t*.35;
 // Geometry-bound increase; low-contrast surface detail still uses exact early-out.
 float cover=smoothstep(.12,.65,ahi-alo)*smoothstep(.30,.75,ahi);
 float bright=smoothstep(.55,.82,hi)*smoothstep(.16,.38,span)*smoothstep(.30,.68,ratio)*smoothstep(.50,.95,c0.a);
 float strength=mix(yScreenAA,min(1.,1.85*yScreenAA),max(cover,bright));
 // Estimate subpixel shape from existing alpha samples. Diagonal steps and
 // thin silhouettes receive a bounded single-source-texel reconstruction.
 float amean=(2.*(a0.a+b0.a+d0.a+e0.a)+ne0.a+nw0.a+se0.a+sw0.a)/12.;
 float ax=(ne0.a+2.*d0.a+se0.a)-(nw0.a+2.*e0.a+sw0.a),ay=(ne0.a+2.*a0.a+nw0.a)-(se0.a+2.*b0.a+sw0.a);
 float diagonal=2.*abs(ax*ay)/max(1e-6,ax*ax+ay*ay);
 float covSub=smoothstep(.34,.78,abs(c0.a-amean));
 float silhouetteBlend=cover*(.42*covSub+.12*diagonal)*strength;
 vec3 edgeAligned=.5*(mapPixel(q-along,scale)+mapPixel(q+along,scale));
 float edgeBlend=normalAmount>span*.8?.16:0.;
 // Original display-domain filter away from the targeted edges.
 vec3 oldKeep=mix(C,edgeAligned,edgeBlend*yScreenAA);
 vec3 original=mix(oldKeep,neighbourhood,.72*sub*yScreenAA);
 // Coverage integrates *linear radiance*, before camera transfer. Avoid
 // averaging already tone-mapped pixels (which underestimates small bright samples).
 float gate=max(cover,bright);
 if(gate<=.001)return original;
 vec3 nHDR=(2.*(a0.rgb+b0.rgb+d0.rgb+e0.rgb)+ne0.rgb+nw0.rgb+se0.rgb+sw0.rgb)/12.;
 vec3 eHDR=.5*(scenePixel(q-along).rgb+scenePixel(q+along).rgb);
 vec3 keepHDR=mix(c0.rgb,eHDR,edgeBlend*strength);
 float blendWeight=min(.64,max(.72*sub*strength,silhouetteBlend));
 vec3 resolved=yPhotographic(mix(keepHDR,nHDR,blendWeight)*scale);
 return mix(original,resolved,gate);
}
void main(){vec2 m=textureLod(meter,vec2(.5),0.).rg;float autoEV=(m.x+m.y/255.)*30.000000000000+(-7.019908796275);float scale=exposure>0.?exposure*129275.665282975970:exp2(autoEV);
o=vec4(reconstructEdge(uv*viewUV,scale),1.);}`;
function program(g,v,f){let p=g.createProgram();for(const [type,src]of [[g.VERTEX_SHADER,v],[g.FRAGMENT_SHADER,f]]){let s=g.createShader(type);g.shaderSource(s,src);g.compileShader(s);if(!g.getShaderParameter(s,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(s));g.attachShader(p,s);}g.linkProgram(p);if(!g.getProgramParameter(p,g.LINK_STATUS))throw Error(g.getProgramInfoLog(p));return p}
async function bytes(url){let r=await fetch(url);if(!r.ok)throw Error(r.status+' '+url);let b=await r.arrayBuffer();if(new URL(url,location.href).pathname.endsWith('.gz')&&new Uint8Array(b)[0]===31&&new Uint8Array(b)[1]===139)b=await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();return b}
export async function openScene(canvas,notify){const g=canvas.getContext('webgl2',{alpha:false,antialias:false,depth:true,powerPreference:'default',preserveDrawingBuffer:false});if(!g)throw Error('Для этой версии нужен WebGL 2. Включите аппаратное ускорение браузера.');const budget=graphicsBudget(g);let hdr=!!g.getExtension('EXT_color_buffer_float');if(PROFILE.kind==='night'&&!hdr)throw Error('Ночной режим требует HDR WebGL2');
const gsBytes=await bytes('imports/ground-receivers.bin.gz'),hSun=new DataView(gsBytes);const sw=hSun.getUint32(4,true),shh=hSun.getUint32(8,true);
const gm=hSun.getUint32(0,true),glayers=gm===0x384e5553?8:gm===0x374e5553?7:gm===0x364e5553?6:(gm===0x344e5553||gm===0x354e5553)?4:gm===0x324e5553?2:1;
if((gm!==0x314e5553&&gm!==0x324e5553&&gm!==0x344e5553&&gm!==0x354e5553&&gm!==0x364e5553&&gm!==0x374e5553&&gm!==0x384e5553)||gsBytes.byteLength!==12+sw*shh*2*glayers)throw Error('Неверная карта солнечного диска');
const gsTex=g.createTexture();g.bindTexture(g.TEXTURE_2D_ARRAY,gsTex);g.texImage3D(g.TEXTURE_2D_ARRAY,0,g.RG8,sw,shh,glayers,0,g.RG,g.UNSIGNED_BYTE,new Uint8Array(gsBytes,12));g.generateMipmap(g.TEXTURE_2D_ARRAY);
for(let [k,x] of [[g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D_ARRAY,k,x);
const W=await fetch('world.json?v=r39source').then(r=>r.json());notify('Загружаем улицу и физическое освещение '+PROFILE.kind+'…');const [geo,ir,back,images]=await Promise.all([bytes('scene.bin.gz'),bytes('light.bin.gz'),bytes('leaf-back.bin.gz'),Promise.all(W.materials.map(async(_,i)=>await Promise.all(['c','n'].map(async c=>{let r=await fetch('maps/'+i+'-'+c+'.webp');if(!r.ok)throw Error('Недоступен материал '+i);return createImageBitmap(await r.blob(),{colorSpaceConversion:'none',premultiplyAlpha:'none',...(compatible?{resizeWidth:256,resizeHeight:256,resizeQuality:'high'}:{})});}))))]);
assertGraphics(g,'основные данные');if(geo.byteLength!==W.vertexBytes||ir.byteLength!==W.tris*16)throw Error('Данные улицы и нативного освещения относятся к разным сборкам');notify('Подготавливаем поверхности…');
let road=await createDayRoad(g);let dielectric=await loadRough(g,bytes);let optics=await loadOptics(g,bytes,program,II,full,W.displaySky);let main=program(g,unpack,lit),depth=program(g,unpack,depths),sSky=program(g,full,atmosphere),ton=program(g,full,tonemap);let va=g.createVertexArray();g.bindVertexArray(va);let vb=g.createBuffer();g.bindBuffer(g.ARRAY_BUFFER,vb);g.bufferData(g.ARRAY_BUFFER,geo,g.STATIC_DRAW);[[0,3,g.FLOAT,false,0],[1,4,g.BYTE,true,12],[2,2,g.FLOAT,false,16],[3,4,g.UNSIGNED_BYTE,true,24]].forEach(([i,size,type,norm,off])=>{g.enableVertexAttribArray(i);g.vertexAttribPointer(i,size,type,norm,28,off)});g.bindVertexArray(null);
const kosenMask=await loadKosenMask(geo,W,'../kosen-static-mask.json','5cdf8dfdc7ff9caf5edd5480a4d709715d7931ebbc43f64da306f884fbd4c769');const blockerField=kosenMask.field;const groups=packets(g,geo,W.tris,va,blockerField,kosenMask.ids);let drawn=0;
const mapEdge=compatible?256:512;let arrays=[0,1].map((a)=>{const t=g.createTexture();g.bindTexture(g.TEXTURE_2D_ARRAY,t);g.texStorage3D(g.TEXTURE_2D_ARRAY,1+Math.log2(mapEdge),g.RGBA8,mapEdge,mapEdge,images.length);for(let i=0;i<images.length;i++){g.texSubImage3D(g.TEXTURE_2D_ARRAY,0,0,0,i,mapEdge,mapEdge,1,g.RGBA,g.UNSIGNED_BYTE,images[i][a]);images[i][a].close();}g.generateMipmap(g.TEXTURE_2D_ARRAY);g.texParameteri(g.TEXTURE_2D_ARRAY,g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR);g.texParameteri(g.TEXTURE_2D_ARRAY,g.TEXTURE_MAG_FILTER,g.LINEAR);let aniso=g.getExtension('EXT_texture_filter_anisotropic');if(aniso)g.texParameterf(g.TEXTURE_2D_ARRAY,aniso.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(4,g.getParameter(aniso.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));return t});
const sr=await bytes('surface-field.bin.gz'),si=new DataView(sr),sMagic=si.getUint32(0,true),sk=si.getUint32(8,true),ss=si.getUint32(12,true),sc=si.getUint32(16,true),isFine=sMagic===0x33534659,sOff=20+(isFine?16:4)*sk,sw0=isFine?ss:ss*sc,sh0=isFine?sc:Math.ceil(sk/sc)*ss;
if((sMagic!==0x32534659&&!isFine)||si.getUint32(4,true)!==W.tris||(!isFine&&(ss!==14||sc!==64))||sk<1||sk>W.tris||sw0<1||sh0<1||sw0>g.getParameter(g.MAX_TEXTURE_SIZE)||sh0>g.getParameter(g.MAX_TEXTURE_SIZE)||sr.byteLength!==sOff+sw0*sh0*8)throw Error('Неверная карта рассеянного света квартала');
const ids=new Uint32Array(sk),sRects=new Float32Array(sk*4),seen=new Set();let fineCharts=0;
for(let i=0;i<sk;i++){let id,x,y,z;if(isFine){let off=20+i*16;id=si.getUint32(off,true);x=si.getUint32(off+4,true);y=si.getUint32(off+8,true);z=si.getUint32(off+12,true);}else{id=si.getUint32(20+i*4,true);x=i%sc*ss;y=Math.floor(i/sc)*ss;z=ss;}
 if(id>=W.tris||seen.has(id)||z<2||z>128||x+z>sw0||y+z>sh0)throw Error('Неверный адрес физической карты стены');seen.add(id);ids[i]=id;sRects.set([x,y,z,0],i*4);if(z>14)fineCharts++;}
const sTex=g.createTexture();g.bindTexture(g.TEXTURE_2D,sTex);g.texImage2D(g.TEXTURE_2D,0,g.RGBA16F,sw0,sh0,0,g.RGBA,g.HALF_FLOAT,new Uint16Array(sr,sOff));for(let [k,v]of [[g.TEXTURE_MIN_FILTER,g.LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D,k,v);
let rad=g.createTexture(),rw=1024,rh=Math.ceil((W.tris*2+sk)/rw);g.bindTexture(g.TEXTURE_2D,rad);let pdata=new Float32Array(rw*rh*4);pdata.set(new Float32Array(ir));for(let i=0;i<ids.length;i++)pdata[4*ids[i]+3]=-i-1;let hv=new Uint16Array(back);for(let i=0;i<hv.length;i++){let h=hv[i],e=h>>10&31,m=h&1023;pdata[W.tris*4+i]=(h&32768?-1:1)*(e?Math.pow(2,e-15)*(1+m/1024):m*5.960464477539063e-8);}pdata.set(sRects,W.tris*8);g.texImage2D(g.TEXTURE_2D,0,g.RGBA32F,rw,rh,0,g.RGBA,g.FLOAT,pdata);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.NEAREST);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.NEAREST);
let Nres=Math.min(budget.shadowLimit,g.getParameter(g.MAX_TEXTURE_SIZE)),sh=g.createTexture(),sf=g.createFramebuffer();g.bindTexture(g.TEXTURE_2D,sh);g.texStorage2D(g.TEXTURE_2D,1,g.DEPTH_COMPONENT24,Nres,Nres);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_COMPARE_MODE,g.NONE);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_COMPARE_FUNC,g.LEQUAL);for(let [p,v]of [[g.TEXTURE_MIN_FILTER,g.NEAREST],[g.TEXTURE_MAG_FILTER,g.NEAREST],[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D,p,v);g.bindFramebuffer(g.FRAMEBUFFER,sf);g.framebufferTexture2D(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.TEXTURE_2D,sh,0);g.drawBuffers([g.NONE]);g.readBuffer(g.NONE);if(g.checkFramebufferStatus(g.FRAMEBUFFER)!=g.FRAMEBUFFER_COMPLETE)throw Error('Shadow framebuffer incomplete');
const locations=new WeakMap();const U=(p,n)=>{let m=locations.get(p);if(!m){m=new Map();locations.set(p,m);}if(!m.has(n))m.set(n,g.getUniformLocation(p,n));return m.get(n);};let mirrors=makePlanars(g,geo,mul,U);let mid=[0,3,-11],lpos=mid.map((x,i)=>x+SUN[i]*85),lm=mul(ortho(54,49,10,160),look(lpos,SUN.map(x=>-x)));const moving=await createCrossingRenderer(g,{bytes,program,U,probeGLSL,skyGLSL,roughGLSL,optics,dielectric,SUN,WHITE,lm,sm:sh,sRes:Nres});const imports=await createImportsRenderer(g,{program,measuredSun:gsTex,blockerField,probeGLSL,skyGLSL,roughGLSL,dynamicShadowGLSL,optics,dielectric,moving,SUN,WHITE,lm,sm:sh,sRes:Nres});
assertGraphics(g,'модели и свет');const districtEdge=await createDistrictEdge(g,{program,arrays,profile:PROFILE,optics,dielectric,edgeField:imports.bindEdgeField,skyGLSL,bytes});assertGraphics(g,'окрестности квартала');const farTerrain=await createFarTerrain(g,{program,profile:PROFILE,optics,skyGLSL});assertGraphics(g,'физический горизонт');let sfDirty=true,lastRepairShadow=0;let target=g.createFramebuffer(),ct=g.createTexture(),dr=g.createRenderbuffer(),ww=0,hh=0,frames=0,ex=1.;
function bindTex(i,target,t){g.activeTexture(g.TEXTURE0+i);g.bindTexture(target,t)}
const sampleChoices=Array.from(g.getInternalformatParameter(g.RENDERBUFFER,hdr?g.RGBA16F:g.RGBA8,g.SAMPLES)||[]).filter(n=>n>1&&n<=4&&Array.from(g.getInternalformatParameter(g.RENDERBUFFER,g.DEPTH_COMPONENT24,g.SAMPLES)||[]).includes(n)).sort((a,b)=>b-a);
let aw=0,ah=0,samples=1,colorMulti=null,depthMulti=null,multiFbo=null,allocs=0;let viewUV=[1,1];
function resize(w,h,W,H){ww=w;hh=h;viewUV=[w/W,h/H];if(W===aw&&H===ah)return;aw=W;ah=H;allocs++;w=W;h=H;
if(canvas.width!==w)canvas.width=w;if(canvas.height!==h)canvas.height=h;g.bindTexture(g.TEXTURE_2D,ct);g.texImage2D(g.TEXTURE_2D,0,hdr?g.RGBA16F:g.RGBA8,w,h,0,g.RGBA,hdr?g.HALF_FLOAT:g.UNSIGNED_BYTE,null);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.LINEAR);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.LINEAR);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE);g.bindRenderbuffer(g.RENDERBUFFER,dr);g.renderbufferStorage(g.RENDERBUFFER,g.DEPTH_COMPONENT24,w,h);g.bindFramebuffer(g.FRAMEBUFFER,target);g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,ct,0);g.framebufferRenderbuffer(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.RENDERBUFFER,dr);if(g.checkFramebufferStatus(g.FRAMEBUFFER)!=g.FRAMEBUFFER_COMPLETE)throw Error('Display framebuffer incomplete');
 // Reuse persistent renderbuffers; no allocations caused by the adaptive
 // clock. Keep antialias cost bounded (max 28 MiB); preserve HDR first.
 const gpuInfo=g.getExtension('WEBGL_debug_renderer_info'),software=gpuInfo&&/swiftshader|llvmpipe|software rasterizer/i.test(g.getParameter(gpuInfo.UNMASKED_RENDERER_WEBGL));samples=(budget.disableMSAA||software?[]:sampleChoices).find(n=>W*H*n*(hdr?12:8)<=28*1024*1024)||1;
 if(samples>1){
  if(!multiFbo){multiFbo=g.createFramebuffer();colorMulti=g.createRenderbuffer();depthMulti=g.createRenderbuffer();}
  g.bindFramebuffer(g.FRAMEBUFFER,multiFbo);g.bindRenderbuffer(g.RENDERBUFFER,colorMulti);g.renderbufferStorageMultisample(g.RENDERBUFFER,samples,hdr?g.RGBA16F:g.RGBA8,W,H);g.framebufferRenderbuffer(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.RENDERBUFFER,colorMulti);
  g.bindRenderbuffer(g.RENDERBUFFER,depthMulti);g.renderbufferStorageMultisample(g.RENDERBUFFER,samples,g.DEPTH_COMPONENT24,W,H);g.framebufferRenderbuffer(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.RENDERBUFFER,depthMulti);
  if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)samples=1;
 }
 g.bindFramebuffer(g.FRAMEBUFFER,target);}
let am=W.averages.flat();while(am.length<72)am.push(1);
let frameFence=null,waitedFrames=0,queuedDt=0;const timing=frameTiming(g,new URL(location.href).searchParams.has('engineProfile'));
function draw(c,time,dt=1/60,immediate=false){
 if(g.isContextLost())return false;
 if(frameFence){
  if(immediate||time===0&&new URL(location.href).searchParams.has('qa'))g.finish();
  const check=g.clientWaitSync(frameFence,0,0);
  if(check===g.TIMEOUT_EXPIRED&&!immediate&&time!==0){waitedFrames++;queuedDt+=dt;return false;}
  g.deleteSync(frameFence);frameFence=null;timing.completed();
 }
 imports.streamStep();timing.frameBegin();dt+=queuedDt;queuedDt=0;let cap=Math.min(devicePixelRatio||1,1.35),desired=cap*(c.scale||1),bound=Math.min(1,Math.sqrt(budget.displayPixels/Math.max(1,canvas.clientWidth*canvas.clientHeight*desired*desired))),eff=desired*bound,w=Math.max(2,Math.round(canvas.clientWidth*eff*(c.pixelScale||1))),h=Math.max(2,Math.round(canvas.clientHeight*eff*(c.pixelScale||1)));const Wd=Math.max(w,Math.round(canvas.clientWidth*eff)),Hd=Math.max(h,Math.round(canvas.clientHeight*eff));resize(w,h,Wd,Hd);let P=[c.x,c.y,c.z],cp=Math.cos(c.pitch),f=normalize([Math.sin(c.yaw)*cp,Math.sin(c.pitch),-Math.cos(c.yaw)*cp]),rt=normalize(cross(f,[0,1,0])),up=cross(rt,f);let mvp=mul(persp(c.fov*Math.PI/180,w/h),look(P,f));g.disable(g.BLEND);bindTex(0,g.TEXTURE_2D_ARRAY,arrays[0]);bindTex(1,g.TEXTURE_2D_ARRAY,arrays[1]);bindTex(3,g.TEXTURE_2D,rad);
if(Math.hypot(c.x+16.034,c.z+60.945)<6&&Math.abs((c.repair?.offsetY||0)-lastRepairShadow)>.095){lastRepairShadow=c.repair?.offsetY||0;sfDirty=true;}
timing.begin('shadow');if(sfDirty){g.bindFramebuffer(g.FRAMEBUFFER,sf);g.viewport(0,0,Nres,Nres);g.enable(g.DEPTH_TEST);g.depthMask(true);g.clear(g.DEPTH_BUFFER_BIT);g.useProgram(depth);g.uniform1i(U(depth,'colorTex'),0);g.uniformMatrix4fv(U(depth,'mvp'),false,lm);g.uniform1f(U(depth,'time'),0);g.uniform1f(U(depth,'repairStroke'),c.repair?.offsetY||0);g.bindVertexArray(va);groups.draw(0,lm);sfDirty=false;}
imports.crank(c.crankAngle||0);moving.renderShadow(c.crossing);timing.end('shadow');
function drawView(vM,vP,vf,vrt,vup,clip,Wv,Hv,passMirror,cullM=vM){
g.viewport(0,0,Wv,Hv);g.clear(g.DEPTH_BUFFER_BIT);g.disable(g.DEPTH_TEST);g.useProgram(sSky);optics.bindSky(sSky,true);g.bindVertexArray(null);for(let [k,x]of [['fw',vf],['rt',vrt],['up',vup],['sunDir',SUN]])g.uniform3fv(U(sSky,k),x);g.uniform1f(U(sSky,'aspect'),Wv/Hv);g.uniform1f(U(sSky,'tanF'),Math.tan(c.fov*Math.PI/360));g.drawArrays(g.TRIANGLES,0,3);
g.enable(g.DEPTH_TEST);farTerrain.draw(vM,vP,clip);districtEdge.draw(vM,vP,clip,time);imports.draw(vM,vP,clip,false,passMirror,cullM);
g.bindVertexArray(va);g.useProgram(main);imports.bindShadow(main);road.bind(main);bindTex(14,g.TEXTURE_2D,sTex);g.uniform1i(U(main,'ySurface'),14);optics.bind(main);dielectric.bind(main);moving.bindShadow(main);bindTex(10,g.TEXTURE_2D_ARRAY,gsTex);g.uniform1f(U(main,"yGroundWest"),gm===0x354e5553||gm===0x364e5553||gm===0x374e5553||gm===0x384e5553?-21:-18);g.uniform2f(U(main,"yGroundZ"),glayers>=2?-52:-26,glayers>=2?34:42);g.uniform1i(U(main,"yGroundSun"),10);if(passMirror)mirrors.disable(main);else mirrors.bind(main);g.uniform4fv(U(main,'yClip'),clip);bindTex(2,g.TEXTURE_2D,sh);for(let[k,i]of[['colorTex',0],['surfaceTex',1],['sm',2],['irradiance',3]])g.uniform1i(U(main,k),i);g.uniform3fv(U(main,'mean[0]'),am);g.uniform3fv(U(main,'eye'),vP);g.uniform3fv(U(main,'sunDir'),SUN);g.uniform3fv(U(main,'sunRGB'),WHITE);g.uniformMatrix4fv(U(main,'mvp'),false,vM);g.uniformMatrix4fv(U(main,'lm'),false,lm);g.uniform1f(U(main,'sRes'),Nres);g.uniform1i(U(main,'triCount'),W.tris);g.uniform1f(U(main,'time'),time);g.uniform1f(U(main,'repairStroke'),c.repair?.offsetY||0);g.uniform1f(U(main,'atmWet'),0);g.uniform1i(U(main,'transparentOnly'),0);const ct=groups.draw(0,cullM,vP,!passMirror,imports.occluded);if(!passMirror)drawn=ct;moving.draw(c.crossing,vM,vP,clip,imports.bindShadow);
 // The original native terrain replacement is opaque. Draw it only after
 // actual native + imported buildings and dynamic train depth: hidden soil
 // fragments never execute the expensive material shader.
 imports.draw(vM,vP,clip,false,passMirror,cullM,true);districtEdge.draw(vM,vP,clip,time,true);
 g.useProgram(main);g.bindVertexArray(va);bindTex(0,g.TEXTURE_2D_ARRAY,arrays[0]);bindTex(1,g.TEXTURE_2D_ARRAY,arrays[1]);bindTex(3,g.TEXTURE_2D,rad);
 imports.bindShadow(main);road.bind(main);optics.bind(main);dielectric.bind(main);moving.bindShadow(main);bindTex(14,g.TEXTURE_2D,sTex);bindTex(10,g.TEXTURE_2D_ARRAY,gsTex);bindTex(2,g.TEXTURE_2D,sh);if(passMirror)mirrors.disable(main);else mirrors.bind(main);
}
timing.begin('mirrors');mirrors.render(P,f,rt,up,mvp,aw,ah,hdr,v=>drawView(v.mvp,v.P,v.f,v.rt,v.up,v.clip,v.w,v.h,true,v.cullM));timing.end('mirrors');timing.begin('main');
g.bindFramebuffer(g.FRAMEBUFFER,samples>1?multiFbo:target);drawView(mvp,P,f,rt,up,[0,0,0,0],w,h,false);
if(W.glassCount){g.uniform1i(U(main,'transparentOnly'),1);g.enable(g.BLEND);g.blendFunc(g.SRC_ALPHA,g.ONE_MINUS_SRC_ALPHA);g.depthMask(false);drawn+=groups.draw(1,mvp,P,true,imports.occluded);g.depthMask(true);g.disable(g.BLEND);}
imports.draw(mvp,P,[0,0,0,0],true,false);
if(samples>1){g.bindFramebuffer(g.READ_FRAMEBUFFER,multiFbo);g.bindFramebuffer(g.DRAW_FRAMEBUFFER,target);g.blitFramebuffer(0,0,w,h,0,0,w,h,g.COLOR_BUFFER_BIT,g.NEAREST);}
timing.end('main');timing.begin('post');optics.meter(ct,dt,viewUV);g.viewport(0,0,aw,ah);g.bindFramebuffer(g.FRAMEBUFFER,null);g.disable(g.DEPTH_TEST);g.bindVertexArray(null);g.useProgram(ton);optics.bindMeter(ton);bindTex(4,g.TEXTURE_2D,ct);g.uniform1i(U(ton,'scene'),4);g.uniform2fv(U(ton,'viewUV'),viewUV);g.uniform1f(U(ton,'exposure'),c.lockExposure??-1);const yAAFlags=new URL(location.href).searchParams;g.uniform1f(U(ton,'yScreenAA'),yAAFlags.get('qa')==='1'&&yAAFlags.has('noScreenAA')?0:PROFILE.kind==='night'?.45:samples>1?.45:1.);g.drawArrays(g.TRIANGLES,0,3);frames++;timing.end('post');frameFence=g.fenceSync(g.SYNC_GPU_COMMANDS_COMPLETE,0);g.flush();timing.submittedFrame();return true;}
return {world:W,draw,needsDetail:imports.needsDetail,firstFrame:async c=>{if(!draw(c,0,0))throw Error('WebGL не отправил первый кадр');await drainGpu(g,'первый кадр');imports.refreshDetails([c.x,c.y,c.z]);return true;},lightingProfile:PROFILE,frameTiming:timing.stats,resetTiming:timing.reset,readMeter:()=>optics.readMeter(),diagnostics:()=>({frames,waitedFrames,hdr,tris:W.tris,bytes:W.vertexBytes,visibleTris:drawn,spatialCells:groups.count,mirrors:mirrors.stats(),staticCulling:groups.stats(),fb:[ww,hh],display:[aw,ah],hdrSamples:samples,nativeWallAtlas:{encoding:isFine?'YFS3':'YFS2',charts:sk,fineCharts,width:sw0,height:sh0},displayAllocations:allocs,districtEdge:districtEdge.stats(),farTerrain:farTerrain.stats(),people:{active:0},crossing:moving.diagnostics(),imports:imports.stats(),frameTiming:timing.stats(),contextLost:g.isContextLost(),glError:g.getError()})};}
