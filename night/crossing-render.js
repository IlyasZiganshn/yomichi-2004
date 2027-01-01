import {shadowCompareGLSL} from './shadow-compare.mjs?v=r12';
import {cascadeShadowGLSL} from './cascade-shadow.mjs?v=r12';
import {railLightGLSL,loadRailLighting} from './rail-light.mjs?v=r12';
// Dynamic rolling stock and four physical gate arms. Same world/view clip,
// sun spectrum and local probe environment as the main Aki HDR renderer.
import {mul,look,ortho} from './math.js';
const HEAD='#version 300 es\nprecision highp float;precision highp int;\n';
const VS=HEAD+`
layout(location=0) in vec3 xyz;layout(location=1) in vec4 normalJoint;layout(location=2) in vec4 colorAlpha;layout(location=3) in vec4 physical;
uniform vec3 origin;uniform float heading,hinge,roll,carS,pathHeading;uniform vec2 axis;uniform vec3 jointPos[6];uniform vec2 jointAxis[6];uniform mat4 mvp;uniform int mode;
out vec3 wP,wN;out vec4 col;out vec2 mr;out float railS;flat out int onRail;flat out int lightType;flat out float transparency;
void main(){
 vec3 q=xyz,N=normalJoint.xyz;int joint=int(round(normalJoint.w*127.));onRail=mode==1?1:0;railS=carS+pathHeading*xyz.x;
 if(mode==1&&joint>0&&joint<=6){
  float jointX=joint==1?-6.12:joint==2?-4.22:joint==3?4.22:joint==4?6.12:joint==5?-5.17:5.17;
  q.x-=jointX;
  if(joint<=4){q.y-=.43;float c=cos(roll),s=sin(roll);mat2 r=mat2(c,s,-s,c);q.xy=r*q.xy;N.xy=r*N.xy;}
  vec2 a=jointAxis[joint-1];mat2 r=mat2(a.x,a.y,-a.y,a.x);q.xz=r*q.xz;N.xz=r*N.xz;wP=jointPos[joint-1]+q;
 }else{
  if(mode==2){float c=cos(hinge),s=sin(hinge);mat2 b=mat2(c,s,-s,c);q.xy=b*q.xy;N.xy=b*N.xy;}
  mat2 r=mat2(axis.x,axis.y,-axis.y,axis.x);q.xz=r*q.xz;N.xz=r*N.xz;wP=origin+q;
 }
 wN=normalize(N);col=colorAlpha;mr=physical.xy;lightType=int(round(physical.z*255.));transparency=colorAlpha.a;
 gl_Position=mvp*vec4(wP,1.);
}`;
export const dynamicShadowGLSL=`
${shadowCompareGLSL}
uniform highp sampler2D crossingSM;
uniform mat4 crossingLM;
uniform float crossingSRes;
uniform int crossingShadowOn;uniform mat4 residentSunMatrix;uniform int residentShadowOn;
// Rolling stock and animated pedestrian occupy disjoint depth-atlas tiles.
// Existing train precision/resolution is unchanged; pedestrian covers only 2.9 m.
float residentVisibility(vec3 P,vec3 N){
 if(residentShadowOn==0)return 1.;vec3 p=(residentSunMatrix*vec4(P+N*.002,1.)).xyz*.5+.5;
 if(min(min(p.x,p.y),p.z)<.006||max(max(p.x,p.y),p.z)>.994)return 1.;
 vec2 uv=vec2(.8+.2*p.x,.25*p.y),e=1./vec2(crossingSRes*1.25,crossingSRes);float z=p.z-.00038;
 return .25*(yDepthCompare(crossingSM,vec3(uv+e*vec2(-.75,-.35),z))+yDepthCompare(crossingSM,vec3(uv+e*vec2(.35,-.75),z))+yDepthCompare(crossingSM,vec3(uv+e*vec2(.75,.35),z))+yDepthCompare(crossingSM,vec3(uv+e*vec2(-.35,.75),z)));}
uniform mat4 photographerLM;uniform int photographerShadowOn;
float photographerVisibility(vec3 P,vec3 N){
 if(photographerShadowOn==0||max(abs(P.x-6.17),abs(P.z-4.96))>3.40)return 1.;
 vec3 p=(photographerLM*vec4(P+N*.003,1.)).xyz*.5+.5;if(min(min(p.x,p.y),p.z)<.006||max(max(p.x,p.y),p.z)>.994)return 1.;
 vec2 uv=vec2(.8+.2*p.x,.25+.25*p.y),e=1./vec2(crossingSRes*1.25,crossingSRes);float z=p.z-.00048;
 return .25*(yDepthCompare(crossingSM,vec3(uv+e*vec2(-.67,-.32),z))+yDepthCompare(crossingSM,vec3(uv+e*vec2(.32,-.67),z))+yDepthCompare(crossingSM,vec3(uv+e*vec2(.67,.32),z))+yDepthCompare(crossingSM,vec3(uv+e*vec2(-.32,.67),z)));}
float crossingVisibility(vec3 P,vec3 N){
 float person=residentVisibility(P,N)*photographerVisibility(P,N);if(crossingShadowOn==0)return person;
 vec4 d=crossingLM*vec4(P+N*.017,1.);vec3 p=d.xyz*.5+.5;
 if(p.x<=.002||p.y<=.002||p.x>=.998||p.y>=.998||p.z<=0.||p.z>=1.)return person;
 float s=0.;for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)s+=yDepthCompare(crossingSM,vec3((p.xy+vec2(x,y)/crossingSRes)*vec2(.8,1.),p.z-.0005));return person*s/9.;
}
`;
function fragment(probe,sky,rough){return HEAD+probe+sky+rough+railLightGLSL+dynamicShadowGLSL+cascadeShadowGLSL+`
in vec3 wP,wN;in vec4 col;in vec2 mr;in float railS;flat in int onRail;flat in int lightType;flat in float transparency;
uniform vec3 sunDir,sunRGB,eye;uniform mat4 lm;uniform highp sampler2D sm;uniform float sRes;uniform vec4 yClip;
uniform int transparentOnly,headOn,tailOn,signalOn;uniform ivec2 dynamicProbes;out vec4 o;
vec3 movingReflection(vec3 P,vec3 R,float rough){
 int a=dynamicProbes.x,b=dynamicProbes.y;vec3 A=P-yPrPos[a],B=P-yPrPos[b];
 float wa=dot(A,A),wb=dot(B,B);vec3 r0=yTraceLocal(P,R,rough,a);if(a==b)return r0;
 float weight=clamp(exp(-max(wb-wa,0.)*.12),.04,1.);
 if(wb<wa){float k=clamp(exp(-max(wa-wb,0.)*.12),.04,1.);return (k*r0+yTraceLocal(P,R,rough,b))/(1.+k);}
 return (r0+weight*yTraceLocal(P,R,rough,b))/(1.+weight);
}
const float PI=3.14159265;
vec3 toLin(vec3 c){return mix(c/12.92,pow((c+.055)/1.055,vec3(2.4)),step(vec3(.04045),c));}
float directVisibility(vec3 p,vec3 n){vec4 v=lm*vec4(p+n*.016,1.);vec3 c=v.xyz*.5+.5;
 float vol=onRail==1?railSunVisibility(railS,p):importedVisibility(p,n);
 if(c.x<.002||c.y<.002||c.x>.998||c.y>.998||c.z<0.||c.z>1.)return vol*crossingVisibility(p,n);
 float sum=0.;float bias=.00016+.00032*(1.-clamp(dot(n,sunDir),0.,1.));for(int x=-1;x<=1;x++)for(int y=-1;y<=1;y++)sum+=yDepthCompare(sm,vec3(c.xy+vec2(x,y)/sRes,c.z-bias));return (onRail==1?min(sum/9.,vol):(sum/9.)*vol)*crossingVisibility(p,n);}
void main(){if(dot(yClip,vec4(wP,1.))<0.)discard;bool glass=transparency<.5;if((glass&&transparentOnly==0)||(!glass&&transparentOnly==1))discard;
 vec3 N=normalize(wN),V=normalize(eye-wP);if(dot(N,V)<0.)N=-N;float nv=max(dot(N,V),.001),nl=max(dot(N,sunDir),0.);vec3 C=toLin(col.rgb),F0=mix(vec3(.038),C,mr.y);
 if(glass){float f=.04258+.95742*pow(1.-nv,5.),R=2.*f/(1.+f);vec3 reflectL=onRail==1?railRadiance(railS,reflect(-V,N),.10):movingReflection(wP,reflect(-V,N),.10);float T=(1.-R)*.986;vec3 tint=mix(vec3(1.),C,.06);o=vec4(reflectL*R/max(1.-T,.001)*tint,1.-T);return;}
 vec3 H=normalize(sunDir+V);float r=clamp(mr.x,.08,.98),a=r*r,a2=a*a,nh=max(dot(N,H),0.),vh=max(dot(V,H),0.),d=nh*nh*(a2-1.)+1.;
 float D=a2/max(PI*d*d,.0000001),G=2.*nl/max(.001,nl+sqrt(a2+(1.-a2)*nl*nl))*2.*nv/max(.001,nv+sqrt(a2+(1.-a2)*nv*nv));
 vec3 F=F0+(1.-F0)*pow(1.-vh,5.),direct=sunRGB*nl*directVisibility(wP,N);
 // Local BVH radiance probe, broad hemisphere directions for irradiance on the
 // moving unbaked subject. Area of each representative hemisphere cell.
 // Use the coarsest measured local capture for a broad hemispherical
 // irradiance approximation, rather than evaluating five redundant ray
 // proxies for every pixel of a moving vehicle (mobile/SwiftShader bound).
 vec3 incoming=onRail==1?railDiffuse(railS,N):movingReflection(wP,N,1.);
 vec3 indirectSpec;
 if(onRail==1){vec2 ab=textureLod(yDFG,vec2(nv,r),0.).rg;indirectSpec=railRadiance(railS,reflect(-V,N),r)*(F0*ab.x+ab.y);}
 else{indirectSpec=yRoughLight(wP,N,V,nv,max(r,.32),F0);if(r<.32)indirectSpec+=movingReflection(wP,reflect(-V,N),r)*F0*(1.-r/.32);}
 vec3 L=C*(incoming+direct)*(1.-F0)*(1.-mr.y)+direct*PI*D*G*F/max(.002,4.*nl*nv)+indirectSpec;
 if(lightType==1&&headOn==1)L+=256.000000000000*vec3(2.1,1.76,1.16);if(lightType==2&&tailOn==1)L+=256.000000000000*vec3(1.8,.045,.018);
 if(lightType==3&&signalOn==1)L+=256.000000000000*vec3(4.4,.09,.028);if(lightType==4&&signalOn==1)L+=256.000000000000*vec3(3.2,.81,.10);
 L=mix(L,ySky(normalize(wP-eye)),1.-exp(-length(wP-eye)*.00085));o=vec4(max(vec3(0.),L),1.);
}`}
const DEPTH=HEAD+`flat in float transparency;void main(){if(transparency<.5)discard;}`;
function meshBuilder(){const a=[];const material=(r,g,b,rough,metal,flag=0)=>[r,g,b,255,Math.round(rough*255),Math.round(metal*255),flag,0];
 function tri(A,B,C,mat){let u=B.map((x,i)=>x-A[i]),v=C.map((x,i)=>x-A[i]),n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]],m=Math.hypot(...n)||1;n=n.map(x=>Math.round(127*x/m));for(let p of [A,B,C])a.push([p,n,mat]);}
 function quad(a,b,c,d,m){tri(a,b,c,m);tri(a,c,d,m)}
 function box(x,y,z,w,h,d,m){const P=[[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]].map(([a,b,c])=>[x+a*w/2,y+b*h/2,z+c*d/2]);
 for(let v of [[3,2,1,0],[4,5,6,7],[0,1,5,4],[7,6,2,3],[0,4,7,3],[1,2,6,5]])quad(...v.map(i=>P[i]),m)}
 function disc(z,r0,r1,h,m,seg=24){let P=(i,r,z)=>[r*Math.cos(i*Math.PI*2/seg),r*Math.sin(i*Math.PI*2/seg),z];for(let i=0;i<seg;i++){let j=i+1;tri([0,0,z],P(i,r0,z),P(j,r0,z),m);quad(P(i,r0,z),P(i,r1,z-h),P(j,r1,z-h),P(j,r0,z),m)}}
 function buffer(){let b=new ArrayBuffer(a.length*24),d=new DataView(b);a.forEach(([p,n,mat],i)=>{let k=i*24;p.forEach((v,j)=>d.setFloat32(k+j*4,v,true));n.forEach((v,j)=>d.setInt8(k+12+j,v));mat.forEach((v,j)=>d.setUint8(k+16+j,v))});return b}
 return {box,disc,material,buffer}}
export async function createCrossingRenderer(g,{bytes,program,U,probeGLSL,skyGLSL,roughGLSL,optics,dielectric,SUN,WHITE,lm,sm,sRes}){
 const raw=await bytes('rolling/yomichi-local-car.bin.gz'),meta=await fetch('rolling/yomichi-local-car.json').then(r=>r.json()),probes=(await fetch('probe.json').then(r=>r.json())).positions.slice(0,32);if(raw.byteLength!==meta.vertexCount*24)throw Error('Rolling stock mesh size mismatch');
 const rail=await loadRailLighting(g,bytes,program,U);
 let mesh=(buffer)=>{let v=g.createVertexArray(),b=g.createBuffer();g.bindVertexArray(v);g.bindBuffer(g.ARRAY_BUFFER,b);g.bufferData(g.ARRAY_BUFFER,buffer,g.STATIC_DRAW);for(const [i,n,t,s,o]of [[0,3,g.FLOAT,false,0],[1,4,g.BYTE,true,12],[2,4,g.UNSIGNED_BYTE,true,16],[3,4,g.UNSIGNED_BYTE,true,20]]){g.enableVertexAttribArray(i);g.vertexAttribPointer(i,n,t,s,24,o)}g.bindVertexArray(null);let d=new DataView(buffer),min=[1e9,1e9,1e9],max=[-1e9,-1e9,-1e9];for(let k=0;k<buffer.byteLength;k+=24)for(let j=0;j<3;j++){let x=d.getFloat32(k+4*j,true);min[j]=Math.min(min[j],x);max[j]=Math.max(max[j],x);}return{v,n:buffer.byteLength/24,min,max}};
 // Split the 366 truly transmissive triangles from the 14,722 opaque
 // faces. Do not rerasterize an entire 17m coach just to discard its body
 // in the glass pass. The original vertex bytes are preserved exactly.
 let src=new Uint8Array(raw),opaque=[],trans=[];for(let k=0;k<src.length;k+=72){(src[k+19]<128?trans:opaque).push(src.subarray(k,k+72))}
 function join(rows){let b=new Uint8Array(rows.length*72);rows.forEach((v,i)=>b.set(v,i*72));return b.buffer}
 let car=mesh(join(opaque)),carGlass=mesh(join(trans)),objects=Object.fromEntries(await Promise.all(Object.entries({arm:'moving-arm',lensLeft:'lens-left',lensRight:'lens-right',arrowLeft:'arrow-left',arrowRight:'arrow-right'}).map(async([k,v])=>[k,mesh(await bytes('rolling/rail-source-'+v+'.bin.gz'))]))) /* source-equipment-v1 */;const pr=program(g,VS,fragment(probeGLSL,skyGLSL,roughGLSL)),dp=program(g,VS,DEPTH);
 const N=Math.min(g.getParameter(g.MAX_TEXTURE_SIZE),1024),shadow=g.createTexture(),sf=g.createFramebuffer();g.bindTexture(g.TEXTURE_2D,shadow);g.texStorage2D(g.TEXTURE_2D,1,g.DEPTH_COMPONENT24,N+N/4,N);for(let [k,v]of [[g.TEXTURE_MIN_FILTER,g.NEAREST],[g.TEXTURE_MAG_FILTER,g.NEAREST],[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE],[g.TEXTURE_COMPARE_MODE,g.NONE],[g.TEXTURE_COMPARE_FUNC,g.LEQUAL]])g.texParameteri(g.TEXTURE_2D,k,v);g.bindFramebuffer(g.FRAMEBUFFER,sf);g.framebufferTexture2D(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.TEXTURE_2D,shadow,0);g.drawBuffers([g.NONE]);g.readBuffer(g.NONE);if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)throw Error('Crossing moving shadow framebuffer incomplete');g.bindFramebuffer(g.FRAMEBUFFER,null);
 const target=[0,2.4,-29.95],sunCamera=target.map((v,i)=>v+85*SUN[i]),dynLM=mul(ortho(27,18,10,140),look(sunCamera,SUN.map(v=>-v)));let fences=new Map();
 function fenceMesh(length){let id=length.toFixed(3);if(fences.has(id))return fences.get(id);let b=meshBuilder(),f=b.material(103,113,103,.70,.45);
  let posts=Math.max(2,Math.ceil(length/1.30));for(let i=0;i<=posts;i++){let x=-length/2+length*i/posts;b.box(x,.60,0,.058,1.10,.058,f);b.box(x,.105,0,.11,.05,.095,f);}
  for(let h of [.26,.80,1.08])b.box(0,h,0,length,.038,.045,f);
  let picks=Math.ceil(length/.185);for(let i=1;i<picks;i++)b.box(-length/2+length*i/picks,.67,0,.014,.80,.014,f);
  let v=mesh(b.buffer());fences.set(id,v);return v
 }
 let lastShadow='',st={opaque:0,glass:0,shadow:0,last:[],frames:0};
 const uniforms=new WeakMap();function loc(p,k){if(!uniforms.has(p))uniforms.set(p,new Map());let m=uniforms.get(p);if(!m.has(k))m.set(k,U(p,k));return m.get(k)}
 function set(p,k,v){let u=loc(p,k);if(u!==null)g.uniform1f(u,v)}
 function flag(p,k,v){let u=loc(p,k);if(u!==null)g.uniform1i(u,v)}
 function mat(p,k,m){let u=loc(p,k);if(u!==null)g.uniformMatrix4fv(u,false,m)}
 function vec(p,k,v){let u=loc(p,k);if(u!==null)g.uniform3fv(u,v)}
 const sourceOptics=Object.freeze({"lens-left":[-0.36,2.48,0.133],"lens-right":[0.36,2.48,0.133],"arrow-left":[0.115,1.855,0.243],"arrow-right":[-0.115,2.025,0.243]});function createInstances(s){
  const instances=[];if(!s)return instances;
  const ratio=s.barriers||[0,0];let p=s.pivot||[[-3.5,1.15,-27.82],[3.6,1.15,-32]];
  for(let i=0;i<2;i++)for(let j=0;j<2;j++){let O=[...p[i]];if(j)O[0]*=-1;let heading=O[0]<0?1:-1;instances.push({obj:objects.arm,O,heading,hinge:(1-ratio[i])*Math.PI*.5,mode:2,kind:'arm'});/* Source motor and its footing are static GI/shadow casters; only real cranks rotate. */}
  for(let [z,x0,x1]of (s.fences||[])){if(x1>x0)instances.push({obj:fenceMesh(x1-x0),O:[(x0+x1)/2,0,z],heading:1,mode:0,kind:'fence'})}
  // Red lenses are real discs in the legacy pole fixture. Far mast has a
  // housing facing the opposite viewing direction (correct for northbound).

  for(let i=0;i<2;i++){const h=i===0?1:-1,c=.9286646356,t=.3709204694,base=i===0?[-4.06,0,-27.31]:[4.16,0,-32.50];
   for(let j=0;j<2;j++){const k=j===0?'left':'right',sk=j===0?'Left':'Right';
    for(let sig of ['lens','arrow']){const p=sourceOptics[sig+'-'+k],obj=objects[sig+sk],z=p[2]+(sig==='arrow'?.003:0),O=[base[0]+h*(p[0]*c+z*t),p[1],base[2]+h*(-p[0]*t+z*c)];
     const sign=sig==='lens'?s.lights[j]:(s.pulse>=0&&((s.train.heading*h>0)===(j===1)));
     instances.push({obj,O,axis:[h*c,-h*t],heading:h,mode:0,kind:sig==='lens'?'lens':'direction-indicator',signalOn:sign?1:0});}}
  }
  let T=s.train;if(T?.visible){for(let k=0;k<2;k++){let c=T.cars[k],O=c.O;
    instances.push({obj:car,O,heading:c.heading,axis:c.axis,hinge:0,mode:1,roll:c.roll,carS:c.s,pathHeading:c.heading,joints:c.joints,
       headOn:k===0?1:0,tailOn:k===1?1:0,kind:'train'});
  }}return instances;
 }
 function intersectsClip(I,m){
  let visible=[false,false,false,false,false,false],lo=I.obj.min,hi=I.obj.max,ax=I.axis||[I.heading,0],angle=I.hinge||0,co=Math.cos(angle),si=Math.sin(angle);
  // Axle pose can differ from the body chord by centimetres. Keep a
  // conservative margin rather than dropping a wheel at the frustum edge.
  const guard=I.kind==='train'?.18:.01;
  for(let x of [lo[0]-guard,hi[0]+guard])for(let y of [lo[1]-guard,hi[1]+guard])for(let z of [lo[2]-guard,hi[2]+guard]){
   let xx=x,yy=y;if(I.mode===2){xx=x*co-y*si;yy=x*si+y*co;}
   let a=I.O[0]+xx*ax[0]-z*ax[1],b=I.O[1]+yy,c=I.O[2]+xx*ax[1]+z*ax[0],p=[m[0]*a+m[4]*b+m[8]*c+m[12],m[1]*a+m[5]*b+m[9]*c+m[13],m[2]*a+m[6]*b+m[10]*c+m[14],m[3]*a+m[7]*b+m[11]*c+m[15]];
   for(let i=0;i<3;i++){visible[i*2]||=p[i]>=-p[3];visible[i*2+1]||=p[i]<=p[3];}
  }return visible.every(Boolean)
 }
 function pair(O){
  let a=0,b=0,best=1e20,second=best;for(let i=0;i<probes.length;i++){
    const q=probes[i],ds=(q[0]-O[0])**2+(q[1]-O[1]-1.35)**2+(q[2]-O[2])**2;
    if(ds<best){second=best;b=a;best=ds;a=i;}else if(ds<second){second=ds;b=i;}
  }return [a,b]
 }
 function submit(p,instances,vM,pass){g.useProgram(p);mat(p,'mvp',vM);let number=0;for(let i of instances){if(pass==='glass'&&i.kind!=='train')continue;if(pass==='shadow'&&(i.kind==='lens'||i.kind==='direction-indicator'))continue;
  // Physical track and train shadow need only visible crossing-area geometry;
  // whole coaches not affecting this shadow map are clipped by the GPU.
  if(!intersectsClip(i,vM))continue;
  vec(p,'origin',i.O);set(p,'heading',i.heading);let axis=i.axis||[i.heading,0],au=loc(p,'axis');if(au!==null)g.uniform2fv(au,axis);
 if(i.mode===1){set(p,'carS',i.carS);set(p,'pathHeading',i.pathHeading);let j=loc(p,'jointPos[0]'),a=loc(p,'jointAxis[0]');if(j!==null)g.uniform3fv(j,i.joints.flatMap(v=>v.pos));if(a!==null)g.uniform2fv(a,i.joints.flatMap(v=>v.axis));}set(p,'hinge',i.hinge||0);set(p,'roll',i.roll||0);flag(p,'mode',i.mode);flag(p,'headOn',i.headOn||0);flag(p,'tailOn',i.tailOn||0);flag(p,'signalOn',i.signalOn||0);let u=loc(p,'dynamicProbes');if(u!==null)g.uniform2iv(u,pair(i.O));let obj=pass==='glass'&&i.kind==='train'?carGlass:i.obj;g.bindVertexArray(obj.v);g.drawArrays(g.TRIANGLES,0,obj.n);number+=obj.n/3
 }return number}
 let residentLM=null,photoLM=null;function bindShadow(p){flag(p,'photographerShadowOn',photoLM?1:0);if(photoLM)mat(p,'photographerLM',photoLM);flag(p,'residentShadowOn',residentLM?1:0);if(residentLM)mat(p,'residentSunMatrix',residentLM);g.activeTexture(g.TEXTURE13);g.bindTexture(g.TEXTURE_2D,shadow);flag(p,'crossingSM',13);mat(p,'crossingLM',dynLM);set(p,'crossingSRes',N);flag(p,'crossingShadowOn',1)}
 return{photographerShadow(matrix,submitPose){photoLM=matrix;g.bindFramebuffer(g.FRAMEBUFFER,sf);g.viewport(N,N/4,N/4,N/4);g.enable(g.SCISSOR_TEST);g.scissor(N,N/4,N/4,N/4);g.depthMask(true);g.clear(g.DEPTH_BUFFER_BIT);submitPose();g.disable(g.SCISSOR_TEST);},residentShadow(matrix,submitPose){residentLM=matrix;g.bindFramebuffer(g.FRAMEBUFFER,sf);g.viewport(N,0,N/4,N/4);g.enable(g.SCISSOR_TEST);g.scissor(N,0,N/4,N/4);g.depthMask(true);g.clear(g.DEPTH_BUFFER_BIT);submitPose();g.disable(g.SCISSOR_TEST);},renderShadow(s){
   if(!s)return;const I=createInstances(s);const path=JSON.stringify([s.barriers,I.filter(i=>i.kind==='train'&&intersectsClip(i,dynLM)).map(i=>[i.O,i.axis,i.roll])]);
   if(lastShadow===path)return;lastShadow=path;
   g.bindFramebuffer(g.FRAMEBUFFER,sf);g.viewport(0,0,N,N);g.disable(g.BLEND);g.enable(g.DEPTH_TEST);g.depthMask(true);g.enable(g.SCISSOR_TEST);g.scissor(0,0,N,N);g.clear(g.DEPTH_BUFFER_BIT);g.disable(g.SCISSOR_TEST);st.shadow=submit(dp,I,dynLM,'shadow');st.frames++;
  },bindShadow,draw(s,vM,P,clip,bindImported){
   if(!s)return;
   let I=createInstances(s);g.useProgram(pr);optics.bind(pr);dielectric.bind(pr);rail.bind(pr);bindShadow(pr);bindImported(pr);g.activeTexture(g.TEXTURE2);g.bindTexture(g.TEXTURE_2D,sm);flag(pr,'sm',2);mat(pr,'lm',lm);set(pr,'sRes',sRes);vec(pr,'sunDir',SUN);vec(pr,'sunRGB',WHITE);vec(pr,'eye',P);g.uniform4fv(U(pr,'yClip'),clip);
   g.enable(g.DEPTH_TEST);g.disable(g.BLEND);g.depthMask(true);flag(pr,'transparentOnly',0);st.opaque=submit(pr,I,vM,'opaque');
   if(s.train.visible){flag(pr,'transparentOnly',1);g.enable(g.BLEND);g.blendFunc(g.SRC_ALPHA,g.ONE_MINUS_SRC_ALPHA);g.depthMask(false);st.glass=submit(pr,I.filter(x=>x.kind==='train').reverse(),vM,'glass');g.depthMask(true);g.disable(g.BLEND)}else st.glass=0;
   st.last=I.filter(x=>x.kind==='train').map(x=>x.O);
  },diagnostics:()=>({...st,sourceEquipment:{fixedMasts:2,fixedDriveBoxes:4,workingArms:4,warningLenses:4,directionArrows:4}})};
}
