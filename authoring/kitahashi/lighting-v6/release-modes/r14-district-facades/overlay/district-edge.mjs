// R14 visual edge infill: separate, immutable mesh, not a sky/fog mask.
// The authored playable district, BVH, original baked irradiance/shadow evidence,
// colliders and NPC-free game logic remain untouched. Same scanned native maps
// and locally measured angular HDR sky. All shader loops bounded/explicit; no
// sampler2DShadow, dynamic index arrays or implicit texture gradient in a loop.
import {shadowCompareGLSL} from './shadow-compare.mjs?v=r12';
import {normalize,look,mul,ortho} from './math.js';
import {constEdgeSky} from './edge-light-coeff.mjs';
const HEAD='#version 300 es\nprecision highp float; precision highp int;\n';
const VS=HEAD+`
layout(location=0)in vec3 aPos;
layout(location=1)in vec3 aNormal;
layout(location=2)in vec2 aUv;
layout(location=3)in vec4 aTintTile;
layout(location=4)in vec4 aData;
uniform mat4 mvp;uniform float edgeTime;
out vec3 p;out vec3 n;out vec3 tint;out vec2 uv;flat out int tile;out vec2 meta;
void main(){
 p=aPos;n=aNormal;uv=aUv;tint=aTintTile.rgb;tile=int(round(aTintTile.w));meta=aData.xy;
 // Tiny measured scale sway: only source-like leaf cards, never houses/roads.
 p.x+=aData.z*(.052*sin(aPos.x*.34+aPos.z*.21+edgeTime*.83)+.024*sin(aPos.y*.7-edgeTime*1.19));
 p.z+=aData.z*.032*sin(aPos.z*.57+aPos.x*.21+edgeTime*.91);
 gl_Position=mvp*vec4(p,1.);
}`;
const FSInputs=`in vec3 p;in vec3 n;in vec3 tint;in vec2 uv;flat in int tile;in vec2 meta;
uniform highp sampler2DArray edgeColor;uniform highp sampler2DArray edgeSurface;`;
const depthFS=HEAD+FSInputs+`void main(){if(tile==1||(tile==7&&n.y>.85))discard;vec4 texel=texture(edgeColor,vec3(uv,float(tile)));if((tile==8||tile==10||tile==23)&&texel.a<.50)discard;}`;
function shader(skyGLSL){return HEAD+FSInputs+skyGLSL+shadowCompareGLSL+`
uniform highp sampler2D edgeShadow;
uniform mat4 edgeLM;uniform vec3 eye,sunDir,sunRGB;
uniform vec3 e0,e1,e2,e3,e4,e5,e6,e7,e8;
uniform vec4 edgeClip;uniform float edgeTexel,edgeLamp;
out vec4 outColor;
vec3 toLinear(vec3 c){return mix(c/12.92,pow((c+.055)/1.055,vec3(2.4)),step(vec3(.04045),c));}
vec3 diffuseField(vec3 N){return max(vec3(0.0),e0+e1*N.x+e2*N.y+e3*N.z+e4*(N.x*N.y)+e5*(N.y*N.z)+e6*(3.*N.y*N.y-1.)+e7*N.x*N.z+e8*(N.x*N.x-N.z*N.z));}
float shadowAt(vec3 P,vec3 N){
 vec4 v=edgeLM*vec4(P+N*.027,1.);
 vec3 q=v.xyz*.5+.5;
 if(q.x<=0.||q.x>=1.||q.y<=0.||q.y>=1.||q.z<=0.||q.z>=1.)return 1.0;
 float z=q.z-.00055-.00032*(1.-max(0.,dot(N,sunDir)));vec2 o=vec2(edgeTexel*.85);
 return .25*(yDepthCompare(edgeShadow,vec3(q.xy+o,z))+yDepthCompare(edgeShadow,vec3(q.xy-o,z))+yDepthCompare(edgeShadow,vec3(q.xy+vec2(-o.x,o.y),z))+yDepthCompare(edgeShadow,vec3(q.xy+vec2(o.x,-o.y),z)));
}
void main(){
 if(dot(edgeClip,vec4(p,1.))<0.)discard;
 vec4 texel=texture(edgeColor,vec3(uv,float(tile)));
 bool foliage=tile==8||tile==10||tile==23;
 if(foliage&&texel.a<.5)discard;
 vec3 C=toLinear(clamp(texel.rgb*tint,vec3(.008),vec3(1.)));
 vec3 N=normalize(n),V=normalize(eye-p);if(dot(N,V)<0.)N=-N;
 vec3 matData=texture(edgeSurface,vec3(uv,float(tile))).rgb;
 vec3 dp1=dFdx(p),dp2=dFdy(p);vec2 du=dFdx(uv),dv=dFdy(uv);float det=du.x*dv.y-du.y*dv.x;vec3 T=dp1*dv.y-dp2*du.y;T-=N*dot(N,T);
 if(abs(det)>1e-7&&dot(T,T)>1e-12&&tile!=0&&!foliage){T=normalize(T)*sign(det);vec3 B=normalize(cross(N,T))*sign(det);vec2 xy=(matData.rg*2.-1.)*.57;N=normalize(T*xy.x+B*xy.y+N*sqrt(max(.03,1.-dot(xy,xy))));}
 float nl=max(dot(N,sunDir),0.),nv=max(dot(N,V),.001),vis=shadowAt(p,N);
 float rough=foliage?.82:clamp(matData.b,.38,.96);vec3 H=normalize(sunDir+V);
 float nh=max(dot(N,H),0.),vh=max(dot(V,H),0.),a=rough*rough,a2=a*a,denom=nh*nh*(a2-1.)+1.;
 float D=a2/max(3.14159265*denom*denom,1e-7);
 float G=2.*nl/max(.001,nl+sqrt(a2+(1.-a2)*nl*nl))*2.*nv/max(.001,nv+sqrt(a2+(1.-a2)*nv*nv));
 vec3 F=vec3(.038)+(1.-.038)*pow(1.-vh,5.);
 vec3 L=(C*diffuseField(N)*meta.x+C*sunRGB*nl*vis)*(1.-.038);
 L+=sunRGB*3.14159265*nl*vis*D*G*F/max(.002,4.*nl*nv);
 if(foliage)L+=.07*C*(diffuseField(-N)+sunRGB*max(dot(-N,sunDir),0.)*vis);
 // Low-level domestic light behind glazed source-like window panels; no NPCs.
 L+=meta.y*edgeLamp*vec3(1.,.67,.34);
 // Existing scene's physical distance coefficient; not a blanket fog hide.
 L=mix(L,ySky(normalize(p-eye)),1.-exp(-length(p-eye)*.00085));
 outColor=vec4(max(L,vec3(0.)),1.);
}`}
export async function createDistrictEdge(g,{program,arrays,profile,optics,skyGLSL,bytes}){
 const path=new URL('./edge-scene.bin.gz',import.meta.url).href;
 const raw=await bytes(path),dv=new DataView(raw);
 if(dv.getUint32(0,true)!==0x31444559||dv.getUint32(8,true)!==16)throw Error('Invalid district infill data');
 const count=dv.getUint32(4,true);
 if(count===0||count%3||raw.byteLength!==12+count*64||count>400000)throw Error('Invalid district infill mesh length');
 const data=new Float32Array(raw,12),vao=g.createVertexArray(),buf=g.createBuffer();
 g.bindVertexArray(vao);g.bindBuffer(g.ARRAY_BUFFER,buf);g.bufferData(g.ARRAY_BUFFER,data,g.STATIC_DRAW);
 [[0,3,0],[1,3,12],[2,2,24],[3,4,32],[4,4,48]].forEach(([i,n,o])=>{g.enableVertexAttribArray(i);g.vertexAttribPointer(i,n,g.FLOAT,false,64,o)});
 const lit=program(g,VS,shader(skyGLSL)),depth=program(g,VS,depthFS),sun=normalize(profile.solarDirection);
 // Standalone depth atlas – it cannot invalidate or contaminate existing baked
 // optical fields. It is a directional cast shadow within the added geometry.
 const size=Math.min(1024,g.getParameter(g.MAX_TEXTURE_SIZE)),tex=g.createTexture(),fbo=g.createFramebuffer();
 g.bindTexture(g.TEXTURE_2D,tex);g.texStorage2D(g.TEXTURE_2D,1,g.DEPTH_COMPONENT24,size,size);
 for(const[k,v]of [[g.TEXTURE_COMPARE_MODE,g.NONE],[g.TEXTURE_MIN_FILTER,g.NEAREST],[g.TEXTURE_MAG_FILTER,g.NEAREST],[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D,k,v);
 const center=[0,0,1],sunPos=center.map((v,i)=>v+sun[i]*205),lm=mul(ortho(166,166,1,430),look(sunPos,sun.map(v=>-v)));
 const set=(p,n,v)=>g.uniform1i(g.getUniformLocation(p,n),v),vec=(p,n,v)=>g.uniform3fv(g.getUniformLocation(p,n),v);
 const bindArrays=(p)=>{g.activeTexture(g.TEXTURE0);g.bindTexture(g.TEXTURE_2D_ARRAY,arrays[0]);set(p,'edgeColor',0);g.activeTexture(g.TEXTURE1);g.bindTexture(g.TEXTURE_2D_ARRAY,arrays[1]);set(p,'edgeSurface',1);};
 g.bindFramebuffer(g.FRAMEBUFFER,fbo);g.framebufferTexture2D(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.TEXTURE_2D,tex,0);g.drawBuffers([g.NONE]);g.readBuffer(g.NONE);
 if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)throw Error('District infill depth framebuffer incomplete');
 g.viewport(0,0,size,size);g.enable(g.DEPTH_TEST);g.depthMask(true);g.disable(g.CULL_FACE);g.disable(g.BLEND);g.clear(g.DEPTH_BUFFER_BIT);
 if(profile.solarElevationDegrees>0){g.useProgram(depth);g.bindVertexArray(vao);bindArrays(depth);g.uniformMatrix4fv(g.getUniformLocation(depth,'mvp'),false,lm);g.uniform1f(g.getUniformLocation(depth,'edgeTime'),0);g.drawArrays(g.TRIANGLES,0,count)}
 g.bindFramebuffer(g.FRAMEBUFFER,null);g.bindVertexArray(null);g.useProgram(null);
 const cols=constEdgeSky[profile.kind]||constEdgeSky.day,uniforms=new Map();const U=n=>{if(!uniforms.has(n))uniforms.set(n,g.getUniformLocation(lit,n));return uniforms.get(n)};
 return {
   draw(vM,P,clip,time){
    g.enable(g.DEPTH_TEST);g.depthMask(true);g.disable(g.CULL_FACE);g.disable(g.BLEND);g.useProgram(lit);g.bindVertexArray(vao);bindArrays(lit);optics.bindSky(lit);
    g.activeTexture(g.TEXTURE2);g.bindTexture(g.TEXTURE_2D,tex);g.uniform1i(U('edgeShadow'),2);
    g.uniformMatrix4fv(U('mvp'),false,vM);g.uniformMatrix4fv(U('edgeLM'),false,lm);g.uniform3fv(U('eye'),P);g.uniform3fv(U('sunDir'),sun);g.uniform3fv(U('sunRGB'),profile.solarEoverPi);
    g.uniform4fv(U('edgeClip'),clip);g.uniform1f(U('edgeTime'),time);g.uniform1f(U('edgeTexel'),1/size);g.uniform1f(U('edgeLamp'),profile.kind==='day'?0:.008*profile.radianceScale);
    for(let i=0;i<9;i++)g.uniform3fv(U('e'+i),cols[i]);
    g.drawArrays(g.TRIANGLES,0,count);g.bindVertexArray(null);
   },stats:()=>({triangles:count/3,vertices:count,shadow:size,kind:profile.kind})
 };
}
