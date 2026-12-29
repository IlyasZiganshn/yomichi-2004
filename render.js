import {packets}from './chunks.js';
import {planarGLSL,makePlanars} from './planars.mjs';
import {daylightGain,transferGLSL} from './photographic.mjs';
import {roughGLSL,loadRough} from './rough-ibl.mjs';
import {probeGLSL,skyGLSL,loadOptics} from './optical-module.js';
import {normalize,cross,mul,look,persp,ortho}from './math.js';
const SUN=normalize([-.5919413,.7631466,.2592542]),WHITE=[3.791771,3.498066,2.849058];const II='#version 300 es\nprecision highp float;precision highp int;\n';
const unpack=II+`layout(location=0)in vec3 aPos;layout(location=1)in vec4 aNormFlag;layout(location=2)in vec2 aUv;layout(location=3)in vec4 aColorTile;
out vec3 p;out vec3 n;out vec2 uv;out vec3 clr;flat out int kind;flat out int tile;flat out int tri;uniform mat4 mvp;uniform float time;
void main(){p=aPos;kind=int(round(aNormFlag.w*127.));tile=int(round(aColorTile.w*255.));tri=gl_VertexID/3;n=normalize(aNormFlag.xyz);uv=aUv;clr=aColorTile.rgb;
if(kind==2||tile==20){float sway=sin(aPos.x*.79+aPos.z*.48+time*1.7)*.005+sin(aPos.x*2.08-time*1.08)*.002;p.x+=sway*smoothstep(1.3,5.,p.y);p.z+=sway*.38;}
gl_Position=mvp*vec4(p,1.);}`;
const material= `in vec3 p;in vec3 n;in vec3 clr;in vec2 uv;flat in int kind;flat in int tile;flat in int tri;
uniform highp sampler2DArray colorTex;uniform highp sampler2DArray surfaceTex;uniform vec3 mean[24];`;
const depths=II+material+`void main(){if(kind==1)discard;if(kind==2&&tile>=8&&texture(colorTex,vec3(uv,float(tile))).a<.5)discard;}`;
const lit=II+material+probeGLSL+roughGLSL+skyGLSL+planarGLSL+`uniform highp sampler2DShadow sm;uniform highp sampler2DArray yGroundSun;uniform vec2 yGroundZ;uniform highp sampler2D irradiance;uniform vec3 eye;uniform mat4 lm;uniform vec3 sunDir;uniform vec3 sunRGB;uniform float sRes;uniform int triCount;uniform float atmWet;uniform int transparentOnly;
out vec4 outColor;
const float PI=3.14159265;
vec3 lin(vec3 c){return mix(c/12.92,pow((c+.055)/1.055,vec3(2.4)),step(vec3(.04045),c));}
vec3 sky(vec3 v){return ySky(normalize(v));}
float visibility(vec3 P,vec3 N){
 float x0=-6.,xl=12.,z0=yGroundZ.x,zl=yGroundZ.y;float gy=(P.z-z0)/zl,sl=floor(gy);
 if(textureSize(yGroundSun,0).z==4&&P.z< -37.&&P.z>= -72.&&P.x>= -18.&&P.x<14.&&(P.z< -52.||P.x< -6.||P.x>=6.)){sl=P.x< -2.?2.:3.;x0=sl<3.?-18.:-2.;xl=16.;z0=-72.;zl=35.;gy=(P.z-z0)/zl;}else{gy-=sl;if(sl>=2.)sl=-1.;}vec2 guv=vec2((P.x-x0)/xl,gy);
 if((tile==1||tile==6||tile==7)&&n.y>.82&&guv.x>.001&&guv.x<.999&&sl>=0.&&sl<float(textureSize(yGroundSun,0).z)){
  vec2 field=textureGrad(yGroundSun,vec3(guv,sl),vec2(dFdx(P.x)/xl,dFdx(P.z)/zl),vec2(dFdy(P.x)/xl,dFdy(P.z)/zl)).rg;float h=-.16+.62*(field.g*255.-1.)/254.;
  if(field.g>.003 && abs(h-P.y)<.022)return field.r;
 }
 vec4 v=lm*vec4(P+N*.016,1.);vec3 c=v.xyz*.5+.5;float sum=0.;float bias=.00016+.00032*(1.-clamp(dot(N,sunDir),0.,1.));for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)sum+=texture(sm,vec3(c.xy+vec2(x,y)/sRes,c.z-bias));return sum/9.;}
void main(){if(dot(yClip,vec4(p,1.))<0.)discard;if((transparentOnly==0&&kind==1)||(transparentOnly==1&&kind!=1))discard;
vec4 t=texture(colorTex,vec3(uv,float(tile)));if(kind==2&&tile>=8&&t.a<.5)discard;vec3 m=texture(surfaceTex,vec3(uv,float(tile))).rgb;
vec3 C=lin(clamp((tile>=14&&tile<=19)?t.rgb:clr*(tile==0?vec3(1.):t.rgb/max(mean[tile],vec3(.1))),.008,1.));vec3 N=normalize(n),V=normalize(eye-p);if(dot(N,V)<0.)N=-N;
vec3 dp1=dFdx(p),dp2=dFdy(p);vec2 du=dFdx(uv),dv=dFdy(uv);float det=du.x*dv.y-du.y*dv.x;vec3 T=dp1*dv.y-dp2*du.y;T-=N*dot(N,T);
if(abs(det)>.0000001&&dot(T,T)>.000000000001&&tile!=0){T=normalize(T)*sign(det);vec3 B=normalize(cross(N,T))*sign(det);vec2 xy=(m.rg*2.-1.)*.64;N=normalize(T*xy.x+B*xy.y+N*sqrt(max(.02,1.-dot(xy,xy))));}
float nl=max(dot(N,sunDir),0.),nv=max(dot(N,V),.001);ivec2 wh=textureSize(irradiance,0);vec4 field=texelFetch(irradiance,ivec2(tri%wh.x,tri/wh.x),0);vec4 opposite=texelFetch(irradiance,ivec2((tri+triCount)%wh.x,(tri+triCount)/wh.x),0);if(kind==2&&dot(n,V)<0.){vec4 temp=field;field=opposite;opposite=temp;}float shadow=visibility(p,N);
vec3 H=normalize(sunDir+V);float nh=max(dot(N,H),0.),vh=max(dot(V,H),0.);float r=kind==1?.10:kind==4?.37:clamp(m.b,.32,.98);if(atmWet>0.&&tile==1){r=mix(r,.17,atmWet);C*=mix(1.,.58,atmWet);}
float a=r*r,a2=a*a,d=nh*nh*(a2-1.)+1.;float D=a2/max(PI*d*d,.0000001);
float G=2.*nl/max(.001,nl+sqrt(a2+(1.-a2)*nl*nl))*2.*nv/max(.001,nv+sqrt(a2+(1.-a2)*nv*nv));vec3 F0=kind==4?mix(vec3(.38),C,.35):vec3(.038);vec3 F=F0+(1.-F0)*pow(1.-vh,5.);
vec3 L=C*(field.rgb+sunRGB*nl*shadow)*(1.-F0)+sunRGB*PI*nl*shadow*D*G*F/max(.002,4.*nl*nv);
if(kind==2){L+=vec3(.024,.084,.010)*(opposite.rgb+sunRGB*max(dot(-N,sunDir),0.)*max(shadow,opposite.a));}
if(kind!=4&&kind!=1)L+=yRoughLight(p,N,V,nv,r,F0);
if(kind==4){vec3 R=reflect(-V,N);vec3 glossy=yReflection(p,R,r);vec3 Fv=F0+(1.-F0)*pow(1.-nv,5.);L+=glossy*Fv;}
if(kind==1){float f=.04258+.95742*pow(1.-nv,5.);float R=2.*f/(1.+f);vec3 capture=yMirroredGlass(p,V,N,.07);float T=(1.-R)*.994;outColor=vec4(capture*R/max(1.-T,.00001),1.-T);return;}
float depth=length(p-eye);L=mix(L,sky(normalize(p-eye)),1.-exp(-depth*.00085));outColor=vec4(max(L,vec3(0.)),1.);}`;
const full=II+`out vec2 uv;void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));uv=p;gl_Position=vec4(p*2.-1.,0.,1.);}`;
const atmosphere=II+skyGLSL+`in vec2 uv;out vec4 o;uniform vec3 fw,rt,up,sunDir;uniform float aspect,tanF;void main(){vec2 k=uv*2.-1.;vec3 d=normalize(fw+rt*k.x*tanF*aspect+up*k.y*tanF);float g=max(dot(d,sunDir),0.);
float antialias=max(.0000004,fwidth(g));float disk=smoothstep(.99998922-antialias,.99998922+antialias,g);
vec3 s=ySky(d)+disk*vec3(176000.,162300.,132170.);
o=vec4(min(vec3(60000.),s),1.);}`;
const tonemap=II+transferGLSL+`in vec2 uv;out vec4 o;uniform sampler2D scene;uniform sampler2D meter;uniform float exposure;
void main(){vec2 m=texture(meter,vec2(.5)).rg;float autoEV=(m.x+m.y/255.)*7.-4.;float scale=exposure>0.?exposure*${daylightGain.toFixed(9)}:exp2(autoEV);
o=vec4(yPhotographic(texture(scene,uv).rgb*scale),1.);}`;
function program(g,v,f){let p=g.createProgram();for(const [type,src]of [[g.VERTEX_SHADER,v],[g.FRAGMENT_SHADER,f]]){let s=g.createShader(type);g.shaderSource(s,src);g.compileShader(s);if(!g.getShaderParameter(s,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(s));g.attachShader(p,s);}g.linkProgram(p);if(!g.getProgramParameter(p,g.LINK_STATUS))throw Error(g.getProgramInfoLog(p));return p}
async function bytes(url){let r=await fetch(url);if(!r.ok)throw Error(r.status+' '+url);let b=await r.arrayBuffer();if(url.endsWith('.gz')&&new Uint8Array(b)[0]==31)b=await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();return b}
export async function openScene(canvas,notify){const g=canvas.getContext('webgl2',{alpha:false,antialias:false,depth:true,powerPreference:'high-performance',preserveDrawingBuffer:false});if(!g)throw Error('Для этой версии нужен WebGL 2. Включите аппаратное ускорение браузера.');let hdr=!!g.getExtension('EXT_color_buffer_float');
const gsBytes=await bytes('ground-sun.bin.gz'),hSun=new DataView(gsBytes);const sw=hSun.getUint32(4,true),shh=hSun.getUint32(8,true);
const gm=hSun.getUint32(0,true),glayers=gm===0x344e5553?4:gm===0x324e5553?2:1;
if((gm!==0x314e5553&&gm!==0x324e5553&&gm!==0x344e5553)||gsBytes.byteLength!==12+sw*shh*2*glayers)throw Error('Неверная карта солнечного диска');
const gsTex=g.createTexture();g.bindTexture(g.TEXTURE_2D_ARRAY,gsTex);g.texImage3D(g.TEXTURE_2D_ARRAY,0,g.RG8,sw,shh,glayers,0,g.RG,g.UNSIGNED_BYTE,new Uint8Array(gsBytes,12));g.generateMipmap(g.TEXTURE_2D_ARRAY);
for(let [k,x] of [[g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D_ARRAY,k,x);
const W=await fetch('world.json').then(r=>r.json());notify('Загружаем улицу и измеренное освещение…');const [geo,ir,back,images]=await Promise.all([bytes('scene.bin.gz'),bytes('light.bin.gz'),bytes('leaf-back.bin.gz'),Promise.all(W.materials.map(async(_,i)=>await Promise.all(['c','n'].map(async c=>{let r=await fetch('maps/'+i+'-'+c+'.webp');if(!r.ok)throw Error('Недоступен материал '+i);return createImageBitmap(await r.blob(),{colorSpaceConversion:'none',premultiplyAlpha:'none'});}))))]);
if(geo.byteLength!==W.vertexBytes||ir.byteLength!==W.tris*16)throw Error('Данные улицы и нативного освещения относятся к разным сборкам');notify('Подготавливаем поверхности…');
let dielectric=await loadRough(g,bytes);let optics=await loadOptics(g,bytes,program,II,full);let main=program(g,unpack,lit),depth=program(g,unpack,depths),sSky=program(g,full,atmosphere),ton=program(g,full,tonemap);let va=g.createVertexArray();g.bindVertexArray(va);let vb=g.createBuffer();g.bindBuffer(g.ARRAY_BUFFER,vb);g.bufferData(g.ARRAY_BUFFER,geo,g.STATIC_DRAW);[[0,3,g.FLOAT,false,0],[1,4,g.BYTE,true,12],[2,2,g.FLOAT,false,16],[3,4,g.UNSIGNED_BYTE,true,24]].forEach(([i,size,type,norm,off])=>{g.enableVertexAttribArray(i);g.vertexAttribPointer(i,size,type,norm,28,off)});g.bindVertexArray(null);
const groups=packets(g,geo,W.tris,va);let drawn=0;
let arrays=[0,1].map((a)=>{const t=g.createTexture();g.bindTexture(g.TEXTURE_2D_ARRAY,t);g.texStorage3D(g.TEXTURE_2D_ARRAY,10,g.RGBA8,512,512,images.length);for(let i=0;i<images.length;i++){g.texSubImage3D(g.TEXTURE_2D_ARRAY,0,0,0,i,512,512,1,g.RGBA,g.UNSIGNED_BYTE,images[i][a]);images[i][a].close();}g.generateMipmap(g.TEXTURE_2D_ARRAY);g.texParameteri(g.TEXTURE_2D_ARRAY,g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR);g.texParameteri(g.TEXTURE_2D_ARRAY,g.TEXTURE_MAG_FILTER,g.LINEAR);let aniso=g.getExtension('EXT_texture_filter_anisotropic');if(aniso)g.texParameterf(g.TEXTURE_2D_ARRAY,aniso.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(4,g.getParameter(aniso.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));return t});
let rad=g.createTexture(),rw=1024,rh=Math.ceil(W.tris*2/rw);g.bindTexture(g.TEXTURE_2D,rad);let pdata=new Float32Array(rw*rh*4);pdata.set(new Float32Array(ir));let hv=new Uint16Array(back);for(let i=0;i<hv.length;i++){let h=hv[i],e=h>>10&31,m=h&1023;pdata[W.tris*4+i]=(h&32768?-1:1)*(e?Math.pow(2,e-15)*(1+m/1024):m*5.960464477539063e-8);}g.texImage2D(g.TEXTURE_2D,0,g.RGBA32F,rw,rh,0,g.RGBA,g.FLOAT,pdata);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.NEAREST);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.NEAREST);
let Nres=Math.min(2048,g.getParameter(g.MAX_TEXTURE_SIZE)),sh=g.createTexture(),sf=g.createFramebuffer();g.bindTexture(g.TEXTURE_2D,sh);g.texStorage2D(g.TEXTURE_2D,1,g.DEPTH_COMPONENT24,Nres,Nres);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_COMPARE_MODE,g.COMPARE_REF_TO_TEXTURE);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_COMPARE_FUNC,g.LEQUAL);for(let [p,v]of [[g.TEXTURE_MIN_FILTER,g.LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D,p,v);g.bindFramebuffer(g.FRAMEBUFFER,sf);g.framebufferTexture2D(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.TEXTURE_2D,sh,0);g.drawBuffers([g.NONE]);g.readBuffer(g.NONE);if(g.checkFramebufferStatus(g.FRAMEBUFFER)!=g.FRAMEBUFFER_COMPLETE)throw Error('Shadow framebuffer incomplete');
const U=(p,n)=>g.getUniformLocation(p,n);let mirrors=makePlanars(g,geo,mul,U);let mid=[0,3,-11],lpos=mid.map((x,i)=>x+SUN[i]*85),lm=mul(ortho(54,49,10,160),look(lpos,SUN.map(x=>-x)));let sfDirty=true;let target=g.createFramebuffer(),ct=g.createTexture(),dr=g.createRenderbuffer(),ww=0,hh=0,frames=0,ex=1.;
function bindTex(i,target,t){g.activeTexture(g.TEXTURE0+i);g.bindTexture(target,t)}
function resize(w,h){if(w==ww&&h==hh)return;ww=w;hh=h;canvas.width=w;canvas.height=h;g.bindTexture(g.TEXTURE_2D,ct);g.texImage2D(g.TEXTURE_2D,0,hdr?g.RGBA16F:g.RGBA8,w,h,0,g.RGBA,hdr?g.HALF_FLOAT:g.UNSIGNED_BYTE,null);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.NEAREST);g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MAG_FILTER,g.NEAREST);g.bindRenderbuffer(g.RENDERBUFFER,dr);g.renderbufferStorage(g.RENDERBUFFER,g.DEPTH_COMPONENT24,w,h);g.bindFramebuffer(g.FRAMEBUFFER,target);g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,ct,0);g.framebufferRenderbuffer(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.RENDERBUFFER,dr);if(g.checkFramebufferStatus(g.FRAMEBUFFER)!=g.FRAMEBUFFER_COMPLETE)throw Error('Display framebuffer incomplete');}
let am=W.averages.flat();while(am.length<72)am.push(1);
function draw(c,time,dt=1/60){let cap=Math.min(devicePixelRatio||1,1.35),w=Math.max(2,Math.round(canvas.clientWidth*cap*(c.scale||1)*(c.pixelScale||1))),h=Math.max(2,Math.round(canvas.clientHeight*cap*(c.scale||1)*(c.pixelScale||1)));resize(w,h);let P=[c.x,c.y,c.z],cp=Math.cos(c.pitch),f=normalize([Math.sin(c.yaw)*cp,Math.sin(c.pitch),-Math.cos(c.yaw)*cp]),rt=normalize(cross(f,[0,1,0])),up=cross(rt,f);let mvp=mul(persp(c.fov*Math.PI/180,w/h),look(P,f));g.disable(g.BLEND);bindTex(0,g.TEXTURE_2D_ARRAY,arrays[0]);bindTex(1,g.TEXTURE_2D_ARRAY,arrays[1]);bindTex(3,g.TEXTURE_2D,rad);
if(sfDirty){g.bindFramebuffer(g.FRAMEBUFFER,sf);g.viewport(0,0,Nres,Nres);g.enable(g.DEPTH_TEST);g.depthMask(true);g.clear(g.DEPTH_BUFFER_BIT);g.useProgram(depth);g.uniform1i(U(depth,'colorTex'),0);g.uniformMatrix4fv(U(depth,'mvp'),false,lm);g.uniform1f(U(depth,'time'),0);g.bindVertexArray(va);groups.draw(0,lm);sfDirty=false;}
function drawView(vM,vP,vf,vrt,vup,clip,Wv,Hv,passMirror){
g.viewport(0,0,Wv,Hv);g.clear(g.DEPTH_BUFFER_BIT);g.disable(g.DEPTH_TEST);g.useProgram(sSky);optics.bindSky(sSky);g.bindVertexArray(null);for(let [k,x]of [['fw',vf],['rt',vrt],['up',vup],['sunDir',SUN]])g.uniform3fv(U(sSky,k),x);g.uniform1f(U(sSky,'aspect'),Wv/Hv);g.uniform1f(U(sSky,'tanF'),Math.tan(c.fov*Math.PI/360));g.drawArrays(g.TRIANGLES,0,3);
g.enable(g.DEPTH_TEST);g.bindVertexArray(va);g.useProgram(main);optics.bind(main);dielectric.bind(main);bindTex(10,g.TEXTURE_2D_ARRAY,gsTex);g.uniform2f(U(main,"yGroundZ"),glayers>=2?-52:-26,glayers>=2?34:42);g.uniform1i(U(main,"yGroundSun"),10);if(passMirror)mirrors.disable(main);else mirrors.bind(main);g.uniform4fv(U(main,'yClip'),clip);bindTex(2,g.TEXTURE_2D,sh);for(let[k,i]of[['colorTex',0],['surfaceTex',1],['sm',2],['irradiance',3]])g.uniform1i(U(main,k),i);g.uniform3fv(U(main,'mean[0]'),am);g.uniform3fv(U(main,'eye'),vP);g.uniform3fv(U(main,'sunDir'),SUN);g.uniform3fv(U(main,'sunRGB'),WHITE);g.uniformMatrix4fv(U(main,'mvp'),false,vM);g.uniformMatrix4fv(U(main,'lm'),false,lm);g.uniform1f(U(main,'sRes'),Nres);g.uniform1i(U(main,'triCount'),W.tris);g.uniform1f(U(main,'time'),time);g.uniform1f(U(main,'atmWet'),0);g.uniform1i(U(main,'transparentOnly'),0);const ct=groups.draw(0,vM,vP);if(!passMirror)drawn=ct;
}
mirrors.render(P,f,rt,up,mvp,w,h,hdr,v=>drawView(v.mvp,v.P,v.f,v.rt,v.up,v.clip,v.w,v.h,true));
g.bindFramebuffer(g.FRAMEBUFFER,target);drawView(mvp,P,f,rt,up,[0,0,0,0],w,h,false);
if(W.glassCount){g.uniform1i(U(main,'transparentOnly'),1);g.enable(g.BLEND);g.blendFunc(g.SRC_ALPHA,g.ONE_MINUS_SRC_ALPHA);g.depthMask(false);drawn+=groups.draw(1,mvp,P);g.depthMask(true);g.disable(g.BLEND);}
optics.meter(ct,dt);g.viewport(0,0,w,h);g.bindFramebuffer(g.FRAMEBUFFER,null);g.disable(g.DEPTH_TEST);g.bindVertexArray(null);g.useProgram(ton);optics.bindMeter(ton);bindTex(4,g.TEXTURE_2D,ct);g.uniform1i(U(ton,'scene'),4);g.uniform1f(U(ton,'exposure'),c.lockExposure??-1);g.drawArrays(g.TRIANGLES,0,3);frames++;}
return {world:W,draw,diagnostics:()=>({frames,hdr,tris:W.tris,bytes:W.vertexBytes,visibleTris:drawn,spatialCells:groups.count,fb:[ww,hh],contextLost:g.isContextLost(),glError:g.getError()})};}
