import {constEdgeSky} from '../edge-light-coeff.mjs';
import {createFacadeSurfaces} from './facade-surfaces.mjs?v=r59source';
import {graphicsBudget,assertGraphics,drainGpu} from './gpu-budget.mjs?v=r11';
import {aerialPerspectiveGLSL} from './aerial-perspective.mjs?v=r12';
import {PROFILE} from './lighting-profile.mjs';
import {loadContactAtlas} from './contact-atlas.mjs?v=r59physical';
import {thinRT,dielectricGLSL} from './thin-dielectric.mjs';
import {mixedSunGLSL} from './mixed-sun.mjs?v=r59physical';
// Integrated licensed-model forward pass. One WebGL2 context, camera and linear
// HDR target. A sun-depth receiver in the native stage preserves already baked
// soft penumbrae and permits the *new* geometry to shadow the *old* road.
import {prepareGpuSurfaces} from './gpu-surfaces.mjs?v=r14';
import {townGLSL,createTownField} from './town-field.mjs?v=r59physical';
import {worldPolygons,preparedBounds,createVisibility,spans} from './visibility.mjs';
import {loadGLTF,trs,nmatrix,corners,transform,I} from './imports-gltf.mjs?v=r59physical';
import {mul,look,ortho,normalize} from './math.js';
const head='#version 300 es\nprecision highp float;precision highp int;\n';
import {cascadeShadowGLSL,shadowAtlasLayout,PLAYABLE_SHADOW_RECEIVERS} from './cascade-shadow.mjs?v=r22south';
export const importedShadowGLSL=cascadeShadowGLSL;
const depthVertex=head+`
layout(location=0)in vec3 pos;layout(location=1)in vec3 nrm;
layout(location=2)in vec2 uvA;layout(location=3)in vec2 uvB;
layout(location=4)in vec4 colour;layout(location=5)in vec4 tan4;
layout(location=6)in mat4 worldM;layout(location=10)in mat3 normM;
layout(location=13)in vec4 pr;
uniform float kitahashiCrankAngle;uniform mat4 vM;
out vec3 wp,wn;out vec4 wt,col;out vec2 uv0,uv1;flat out vec4 field;
void main(){
 vec3 jP=pos,jN=nrm,jT=tan4.xyz;if(abs(kitahashiCrankAngle)>.00001){float c=cos(kitahashiCrankAngle),s=sin(kitahashiCrankAngle);mat2 r=mat2(c,s,-s,c);const vec2 pivot=vec2(-.0015,.3425)*8192.;jP.xy=pivot+r*(pos.xy-pivot);jN.xy=r*nrm.xy;jT.xy=r*tan4.xy;}vec4 p=worldM*vec4(jP,1.);wp=p.xyz;wn=normalize(normM*jN);
 wt=vec4(mat3(worldM)*jT,tan4.w*pr.w);uv0=uvA;uv1=uvB;col=colour;field=pr;
 gl_Position=vM*p;
}`;
const vertex=depthVertex.replace('layout(location=13)in vec4 pr;','layout(location=13)in vec4 pr;layout(location=14)in vec2 chartUV;layout(location=15)in float chartEnabled;')
 .replace('out vec3 wp,wn;out vec4 wt,col;out vec2 uv0,uv1;flat out vec4 field;',`out vec3 wp,wn;out vec4 wt,col;out vec2 uv0,uv1;flat out vec4 field;out vec2 iChartUV;flat out float iChartEnabled;`)
 .replace('gl_Position=vM*p;',`iChartUV=chartUV;iChartEnabled=chartEnabled;gl_Position=vM*p;`);
const sampling=`
in vec3 wp,wn;in vec4 wt,col;in vec2 uv0,uv1;flat in vec4 field;
uniform ivec4 uvSet;uniform int uvEm;
uniform mat3 uvX[5];uniform sampler2D baseTex,ormTex,normTex,aoTex,emTex;
uniform vec4 baseFactor;
uniform float alphaThreshold;
vec2 tx(int i,int u){return (uvX[i]*vec3(u==0?uv0:uv1,1.)).xy;}
vec4 baseColour(){return texture(baseTex,tx(0,uvSet.x))*baseFactor*col;}
`;
const shadow=head+sampling+dielectricGLSL+`uniform float thinLevel,iThinIOR,iThinTau;uniform vec3 sunDir;void main(){float a=baseColour().a;if(iThinIOR>1.)a=1.-iThinRT(dot(normalize(wn),sunDir),iThinIOR,iThinTau).y;if((alphaThreshold>=0.||thinLevel>0.)&&a<max(alphaThreshold,thinLevel))discard;}`;
function makeFS(probeGLSL,skyGLSL,roughGLSL,dyn){return head+sampling+probeGLSL+skyGLSL+roughGLSL+dyn+importedShadowGLSL+aerialPerspectiveGLSL+townGLSL+mixedSunGLSL('mixedSunAtlas',true)+dielectricGLSL+`
in vec2 iChartUV;flat in float iChartEnabled;uniform highp sampler2DArray iContactAtlas;uniform vec2 iChartLegacyScale,iChartLegacyClamp;uniform float iThinIOR,iThinTau;uniform int iThinPass,iContactOn,iClosedClear;uniform mat4 oldLM;uniform highp sampler2D oldShadow;uniform highp sampler2DArray diffuseSH;
uniform vec4 clip;uniform vec3 eye,sunDir,sunRGB,emFactor;
uniform vec4 material; // roughness factor, metalness factor, normal scale, occlusion strength
uniform vec3 outerSky[9];uniform bool outerGround;
vec3 outerDiffuse(vec3 N){return max(vec3(0.),outerSky[0]+outerSky[1]*N.x+outerSky[2]*N.y+outerSky[3]*N.z+outerSky[4]*N.x*N.y+outerSky[5]*N.y*N.z+outerSky[6]*(3.*N.y*N.y-1.)+outerSky[7]*N.x*N.z+outerSky[8]*(N.x*N.x-N.z*N.z));}
uniform bool iNormalRG,iMetalRG;uniform float specF0,specWeight;uniform int hasNormal,hasTangent,unlit,alphaBlend,isFoliage;out vec4 outColour;
float oldVisible(vec3 P,vec3 N){vec3 q=(oldLM*vec4(P+N*.016,1.)).xyz*.5+.5;if(min(min(q.x,q.y),q.z)<0.||max(max(q.x,q.y),q.z)>1.)return 1.;
 float z=q.z-.00022-.00029*(1.-max(dot(N,sunDir),0.));return yDepthCompare(oldShadow,vec3(q.xy,z));}
vec3 normalAt(vec3 ng){if(hasNormal==0)return ng;
 vec2 u=tx(2,uvSet.z);vec3 tn=texture(normTex,u).rgb*2.-1.;if(iNormalRG)tn.z=sqrt(max(.000001,1.-dot(tn.xy,tn.xy)));tn.xy*=material.z;tn=normalize(tn);
 vec3 T,B;if(hasTangent!=0){T=wt.xyz-ng*dot(ng,wt.xyz);if(dot(T,T)<.00001)return ng;T=normalize(T);B=normalize(cross(ng,T))*sign(wt.w);}
 else{vec3 dx=dFdx(wp),dy=dFdy(wp);vec2 du=dFdx(u),dv=dFdy(u);float det=du.x*dv.y-du.y*dv.x;if(abs(det)<1e-12)return ng;
 T=(dx*dv.y-dy*du.y)/det;B=(dy*du.x-dx*dv.x)/det;T-=ng*dot(ng,T);if(dot(T,T)<1e-12||dot(B,B)<1e-12)return ng;T=normalize(T);
 B=normalize(cross(ng,T))*sign(dot(cross(ng,T),B));}
 return normalize(mat3(T,B,ng)*tn);}
void main(){if(dot(clip,vec4(wp,1.))<0.)discard;
 vec4 C=baseColour();if(alphaThreshold>=0.&&C.a<alphaThreshold)discard;
 if(unlit!=0){outColour=vec4(C.rgb*1.000000000000,alphaBlend==0?1.:C.a);return;}
 vec3 V=normalize(eye-wp),Ng=normalize(wn);if(!gl_FrontFacing)Ng=-Ng;vec3 N=normalAt(Ng);
 float nv=max(.0005,dot(N,V)),nl=max(dot(N,sunDir),0.);vec4 mr=texture(ormTex,tx(1,uvSet.y));
 float metal=clamp(material.y*(iMetalRG?mr.g:mr.b),0.,1.),r=clamp(material.x*(iMetalRG?mr.r:mr.g),.045,1.);
 // Variance of the final pixel footprint widens narrow specular lobes (shimmer).
 float sigma=min(.16,.18*(dot(dFdx(N),dFdx(N))+dot(dFdy(N),dFdy(N))));r=clamp(sqrt(r*r+sigma),.045,1.);
 vec3 f0=mix(vec3(specF0),C.rgb,metal),h=normalize(sunDir+V);float nh=max(dot(N,h),0.),vh=max(dot(V,h),0.);
 float a=r*r,a2=a*a,d=nh*nh*(a2-1.)+1.,D=a2/max(3.141593*d*d,.0000001);
 float Vis=.5/max(.00001,nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2));
 vec3 F=(f0+(1.-f0)*pow(1.-vh,5.))*specWeight;
 vec2 disk=(alphaBlend!=0||isFoliage!=0)?vec2(1.,0.):yMixedSun(wp,Ng);
 float sunFraction=disk.y>.999?disk.x:mix(oldVisible(wp,Ng)*importedVisibility(wp,Ng),disk.x,disk.y);
 float sh=sunFraction*crossingVisibility(wp,Ng);
 vec3 direct=sunRGB*nl*sh*((1.-F)*(1.-metal)*C.rgb+3.141593*D*Vis*F);
 // Outside the entire measured candidate grid by >14 m, the
 // existing outer-sky blend is mathematically 1. Skip expensive local
 // radiance convolution only for non-chart terrain/foliage at that distance.
 if((outerGround||isFoliage!=0)&&iTownActive&&iChartEnabled<.5){
  ivec3 z=textureSize(iCandidates,0);
  vec3 hi=iGridLo+vec3(ivec3(z.x,z.y/iGridBlocks,z.z))/iGridScale;
  if(length(wp-clamp(wp,iGridLo,hi))>14.25){
   vec3 ambient=C.rgb*(1.-f0*specWeight)*(1.-metal)*outerDiffuse(N);
   if(isFoliage!=0)ambient+=.08*C.rgb*(outerDiffuse(-N)+sunRGB*max(dot(-N,sunDir),0.)*sh);
   vec3 rd=reflect(-V,N);vec3 env=rd.y>=0.?ySky(rd):outerDiffuse(rd)*.24;
   float ao=mix(1.,texture(aoTex,tx(3,uvSet.w)).r,material.w);
   vec3 L=direct+(ambient+env*f0*.65*specWeight)*ao+emFactor*texture(emTex,tx(4,uvEm)).rgb;
   outColour=vec4(yLocalAir(max(vec3(0.),L),wp,eye,sunDir,sunRGB,oldShadow,oldLM),alphaBlend==0?1.:C.a);
   return;
  }
 }
 TownBlend townField;if(iTownActive)townField=iWeights(wp+Ng*.08,Ng);
 if(iThinPass!=0){vec2 rt=iThinRT(dot(Ng,V),iThinIOR,iThinTau);if(iThinPass==1){outColour=vec4(vec3(rt.y),0.);return;}
  vec2 ab=textureLod(yDFG,vec2(nv,r),0.).rg;vec3 reflected=iSpec(townField,wp,reflect(-V,N),r)*(rt.x*clamp(ab.x+ab.y,0.,1.));
  float rr=iThinRT(vh,iThinIOR,iThinTau).x;vec3 directR=sunRGB*nl*sh*(3.141593*D*Vis*rr);
  outColour=vec4(max(vec3(0.),reflected+directR),iThinPass==3?1.-rt.y:0.);return;}
 vec2 nUV=yLatlong(N);vec3 E=iTownActive?iDiffuse(diffuseSH,townField,N):mix(textureLod(diffuseSH,vec3(nUV,field.x),0.).rgb,textureLod(diffuseSH,vec3(nUV,field.y),0.).rgb,field.z);
 float outerMix=0.;
 if(outerGround||isFoliage!=0){outerMix=smoothstep(4.5,14.,townField.nearest);E=mix(E,outerDiffuse(N),outerMix);}
 // Perspective-correct irradiance evaluated at the authored smooth normal.
 // Exact two-sided surface selection. Only actual indirect diffuse changes.
 vec4 baked=vec4(0.);if(iContactOn!=0&&iChartEnabled>.5&&all(greaterThanEqual(iChartUV,vec2(0.)))){vec2 chartCoord=iChartEnabled>1.5?iChartUV:clamp(iChartUV,iChartLegacyClamp,vec2(1.)-iChartLegacyClamp)*iChartLegacyScale;baked=textureLod(iContactAtlas,vec3(chartCoord,gl_FrontFacing?0.:1.),0.);}
 // The measured field uses the actual authored smooth normal; reject extreme mapped normal deviation.
 baked*=smoothstep(.5,.8660254,dot(N,Ng));float measured=clamp(baked.a,0.,1.);E=E*(1.-measured)+baked.rgb;
 float ao=mix(1.,texture(aoTex,tx(3,uvSet.w)).r,material.w);vec3 ambient=C.rgb*(1.-f0*specWeight)*(1.-metal)*E;
 if(isFoliage!=0){vec2 bUV=yLatlong(-N);vec3 back=iTownActive?iDiffuse(diffuseSH,townField,-N):mix(textureLod(diffuseSH,vec3(bUV,field.x),0.).rgb,textureLod(diffuseSH,vec3(bUV,field.y),0.).rgb,field.z);
  // Modest thin-leaf transmission; pigment determines absorption, no emission.
  back=mix(back,outerDiffuse(-N),outerMix);ambient+=.08*C.rgb*(back+sunRGB*max(dot(-N,sunDir),0.)*sh);}
 vec3 sp;
 if(iTownActive){vec2 ab=textureLod(yDFG,vec2(nv,r),0.).rg;sp=iSpec(townField,wp,reflect(-V,N),r)*(f0*ab.x+ab.y);}
 else{sp=yRoughLight(wp,N,V,nv,max(.32,r),f0);
  if(r<.32){vec2 ab=textureLod(yDFG,vec2(nv,r),0.).rg;vec3 sharp=yReflection(wp,reflect(-V,N),r)*(f0*ab.x+ab.y);sp=mix(sharp,sp,smoothstep(.1,.32,r));}}
 if(outerMix>.001){vec3 rd=reflect(-V,N);vec3 env=rd.y>=0.?ySky(rd):outerDiffuse(rd)*.24;sp=mix(sp,env*f0*.65,outerMix);}
 // Measured diffuse already contains actual modeled contact occlusion.
 // Do not multiply it by the same authored macro-AO a second time.
 // Keep authored AO on probe-based specular and entirely unmeasured rows.
 // Closed clear glass draws one Fresnel interface per actual face.
 // The prior diffuse-alpha path gave glass a cloudy opaque surface and stamped the solar shadow on it.
 // Thin dielectric sheets keep their separate already measured two-pass path.
 if(iClosedClear==1){
  float slab=iThinRT(dot(Ng,V),1.5,0.).x;
  float fresnel=slab/max(.0001,2.-slab),opacity=clamp(fresnel+.002*(1.-fresnel),.001,1.);
  vec3 specDirect=sunRGB*nl*sh*(3.141593*D*Vis*F);
  outColour=vec4(max(vec3(0.),(sp+specDirect)/opacity),opacity);return;
 }
 vec3 measuredDiffuse=C.rgb*(1.-f0*specWeight)*(1.-metal)*baked.rgb;vec3 indirect=(ambient-measuredDiffuse+sp*specWeight)*ao+measuredDiffuse;
 vec3 L=direct+indirect+emFactor*texture(emTex,tx(4,uvEm)).rgb;
 outColour=vec4(yLocalAir(max(vec3(0.),L),wp,eye,sunDir,sunRGB,oldShadow,oldLM),alphaBlend==0?1.:C.a);
}`;}
const slots=[0,1,4,8,9],mat3Identity=[1,0,0,0,1,0,0,0,1];
function shadowProjection(bounds,sun,fit=bounds){
 const [lo,hi]=bounds,c=lo.map((a,i)=>(a+hi[i])*.5),diam=Math.hypot(...hi.map((a,i)=>a-lo[i])),toSun=sun.map(a=>a*(diam+15));
 const view=look(c.map((x,i)=>x+toSun[i]),sun.map(x=>-x));const [a,b]=corners(fit,view),[da,db]=corners(bounds,view);
 // Use actual bounds of the imported cast volume. Add margins to cover
 // receiving pavement below tree canopies; fixed transform = no shimmering.
 const sx=b[0]-a[0]+3,sy=b[1]-a[1]+3,near=Math.max(.05,-Math.max(b[2],db[2])-12),far=-Math.min(a[2],da[2])+22;
 const o=ortho(sx/2,sy/2,near,far);o[12]=-(a[0]+b[0])/sx;o[13]=-(a[1]+b[1])/sy;return mul(o,view);
}
function planes(m){return [[0,1],[0,-1],[1,1],[1,-1],[2,1],[2,-1]].map(([r,s])=>[0,1,2,3].map(i=>m[i*4+3]+s*m[i*4+r]));}
function visible(b,f,clip){for(let q of f){if(q[3]+q[0]*b[q[0]>=0?1:0][0]+q[1]*b[q[1]>=0?1:0][1]+q[2]*b[q[2]>=0?1:0][2]<0.)return false;}
 if(clip&&clip[3]+clip[0]*b[clip[0]>=0?1:0][0]+clip[1]*b[clip[1]>=0?1:0][1]+clip[2]*b[clip[2]>=0?1:0][2]<0.)return false;return true;}
function shTexture(g,doc){
 const w=32,h=24,colors=new Float32Array(w*h*doc.sh9.length*4);let k=0;
 for(let c of doc.sh9)for(let y=0;y<h;y++)for(let x=0;x<w;x++){let lat=((y+.5)/h-.5)*Math.PI,phi=((x+.5)/w-.5)*2*Math.PI,X=Math.cos(lat)*Math.cos(phi),Y=Math.sin(lat),Z=Math.cos(lat)*Math.sin(phi);
  let b=[.28209479,.48860251*Y,.48860251*Z,.48860251*X,1.09254843*X*Y,1.09254843*Y*Z,.31539157*(3*Z*Z-1),1.09254843*X*Z,.54627422*(X*X-Y*Y)];for(let j=0;j<3;j++){let t=0;for(let i=0;i<9;i++)t+=b[i]*c[i*3+j];colors[k++]=Math.max(.001,t);}colors[k++]=1;}
 let t=g.createTexture();g.bindTexture(g.TEXTURE_2D_ARRAY,t);g.texImage3D(g.TEXTURE_2D_ARRAY,0,g.RGBA16F,w,h,doc.sh9.length,0,g.RGBA,g.FLOAT,colors);
 for(let [name,v]of [[g.TEXTURE_MIN_FILTER,g.LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,g.REPEAT],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D_ARRAY,name,v);return t;
}
export async function createImportsRenderer(g,{program,measuredSun,blockerField,probeGLSL,skyGLSL,roughGLSL,dynamicShadowGLSL,optics,dielectric,moving,SUN,WHITE,lm,sm,sRes}){
 const base=new URL('./imports/placements.json?v=r59physical',location.href);
 const json=async url=>{let r=await fetch(url);if(!r.ok)throw Error('Missing imported-model metadata '+url);return r.json();};
 const [doc,irr]=await Promise.all([json(base),json(new URL('./irradiance.json?v=r59physical',base))]);
 const glassRef=doc.glassRegistry,glassExpected='75ead80b8a9d3ad25780f4f91f767be2166fedeb438cca4c90fe879f7ad8fce0';
 if(!glassRef||glassRef.sha256!==glassExpected||glassRef.version!==1||irr.glassRegistrySHA256!==glassExpected||!['glass-registry.json','../../imports/glass-registry.json'].includes(glassRef.url))throw Error('Glass registry does not match physical transport');
 const grURL=new URL(glassRef.url,base);grURL.searchParams.set('v','r25services');
 const grRes=await fetch(grURL);if(!grRes.ok)throw Error('Missing glass source registry');const grBytes=await grRes.arrayBuffer(),grHash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',grBytes)),x=>x.toString(16).padStart(2,'0')).join('');
 if(grHash!==glassExpected)throw Error('Glass registry bytes mismatch');const glass=JSON.parse(new TextDecoder().decode(grBytes));if(glass.version!==1||Object.keys(glass.models).length!==23||Object.entries(glass.models).some(([id,q])=>!doc.models.some(m=>m.id===id&&m.sourceSha256===q.sourceSha256)))throw Error('Glass registry model identities');
const emKeys=new Set();for(const e of PROFILE.emissiveOverrides||[]){let k=e.modelId+'|'+e.materialName;if(emKeys.has(k)||!doc.models.some(m=>m.id===e.modelId))throw Error('Invalid optical luminaire registry '+k);emKeys.add(k);}
 let precalc=null;
 if(doc.visibilityIndex&&globalThis.crypto?.subtle){const m=doc.visibilityIndex;if(['visibility-index-r16.json.gz','../../imports/visibility-index-r16.json.gz'].includes(m.url)){
  try{let r=await fetch(new URL(m.url,base));if(r.ok){let a=await r.arrayBuffer(),h=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a))).map(v=>v.toString(16).padStart(2,'0')).join('');
   if(h===m.sha256){if(new Uint8Array(a)[0]===31)a=await new Response(new Blob([a]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();let v=JSON.parse(new TextDecoder().decode(a));if(v.version===1)precalc=v.models;}}
  }catch(e){console.warn('Visibility metadata unavailable; exact runtime preparation used.');}
 }}
 const gpu=await prepareGpuSurfaces(g,doc,base);gpu.facade=await createFacadeSurfaces(g,gpu,doc,base);const table=new Map(),queue=[...doc.models];const started=performance.now();let inFlight=0,peakLoads=0;
 // Avoid decoding fifty GLBs/textures concurrently on a phone. Duplicate
 // placements reuse the single, fully uploaded resource for that model.
 async function worker(){let count=0,loadedBytes=0;while(queue.length&&!g.isContextLost()){const row=queue.shift();let u=new URL(row.url,base);if(u.origin!==location.origin)throw Error('Models must be bundled');
  inFlight++;peakLoads=Math.max(peakLoads,inFlight);try{const model=await loadGLTF(g,u.href,gpu,precalc&&precalc[row.id]?.sha256===row.sourceSha256?precalc[row.id]:null,row.sourceSha256||null,row.id,PROFILE.emissiveOverrides||[],glass.models[row.id]||null);table.set(row.id,model);loadedBytes+=model.rawBytes;count++;if(count>=8||loadedBytes>=12*1024*1024){await drainGpu(g,'пакет моделей');count=loadedBytes=0;}}finally{inFlight--;}}}
 await Promise.all(Array.from({length:Math.min(graphicsBudget(g).decodeWorkers,queue.length)},worker));gpu.facade.assertUsed();assertGraphics(g,'загрузка моделей');const loadMs=performance.now()-started;
 const flags=new URL(location.href).searchParams,thinReference=flags.get('qa')==='1'&&flags.has('thinGlassReference'),thinTwoPass=flags.get('qa')==='1'&&flags.has('thinGlassTwoPass'),contactReference=flags.get('qa')==='1'&&flags.has('noContactAtlas'),exactBaseline=flags.has('exactBaseline'),disableVis=exactBaseline||flags.has('noOcclusion'),active=!!irr.radiance,fullFragment=makeFS(probeGLSL,skyGLSL,roughGLSL,dynamicShadowGLSL);
 // Explicit source specialization, not a driver-dependent promise that dead
 // code frees old sampler uniforms. Reuse identical GGX/lat-long formulas.
 const lat=probeGLSL.match(/vec2 yLatlong\(vec3 d\)\{[^}]+\}/)?.[0];
 let activeFragment=fullFragment;
 if(active){if(!lat)throw Error('Missing angular lookup ABI');
  activeFragment=makeFS(lat+'\n',skyGLSL,'uniform highp sampler2D yDFG;\n',dynamicShadowGLSL).replace('uniform bool iTownActive;','const bool iTownActive=true;');
  const fallback='else{sp=yRoughLight(wp,N,V,nv,max(.32,r),f0);\n  if(r<.32){vec2 ab=textureLod(yDFG,vec2(nv,r),0.).rg;vec3 sharp=yReflection(wp,reflect(-V,N),r)*(f0*ab.x+ab.y);sp=mix(sharp,sp,smoothstep(.1,.32,r));}}';
  if(!activeFragment.includes(fallback))throw Error('Legacy glossy fallback changed');
  activeFragment=activeFragment.replace(fallback,'');
 }
 if(!active)throw Error('Mixed solar map requires matched district radiance');const fragment=activeFragment;
 const meshProgram=program(g,vertex,fragment),depthProgram=program(g,depthVertex,shadow);
 // Opaque primary camera pass has no possible discard. Avoid the deferred
 // depth test caused by uniform branches and alpha testing in the usual program.
 // Keep a universal exact shader for masked foliage, reflection clip + blend.
 const opaqueProgram=exactBaseline||flags.has('noOpaqueFast')?meshProgram:program(g,vertex,fragment.replace('if(dot(clip,vec4(wp,1.))<0.)discard;','').replace('if(alphaThreshold>=0.&&C.a<alphaThreshold)discard;',''));
 const mU=new Map(),oU=new Map(),dU=new Map(),mainU=n=>{if(!mU.has(n))mU.set(n,g.getUniformLocation(meshProgram,n));return mU.get(n);},opaqueU=n=>{if(!oU.has(n))oU.set(n,g.getUniformLocation(opaqueProgram,n));return oU.get(n);},zU=n=>{if(!dU.has(n))dU.set(n,g.getUniformLocation(depthProgram,n));return dU.get(n);};
 const pixel=(rgba)=>{let t=g.createTexture();g.bindTexture(g.TEXTURE_2D,t);g.texImage2D(g.TEXTURE_2D,0,g.RGBA8,1,1,0,g.RGBA,g.UNSIGNED_BYTE,new Uint8Array(rgba));g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.NEAREST);return t;};
 const white=pixel([255,255,255,255]),neutral=pixel([128,128,255,255]),fallback=[white,white,neutral,white,white];
 const env=shTexture(g,irr),pfield=irr.positions,town=await createTownField(g,base,irr),vertexGI=await loadContactAtlas(g,doc,irr,base);
 const batches=[],byMesh=new Map(),polygons=[],bounds=[[Infinity,Infinity,Infinity],[-Infinity,-Infinity,-Infinity]];let triangles=0;
 function batch(geom,sign){if(!byMesh.has(geom))byMesh.set(geom,new Map());const m=byMesh.get(geom);if(m.has(sign))return m.get(sign);
  let v={geom,sign,rows:[],vao:g.createVertexArray(),ib:g.createBuffer()};m.set(sign,v);batches.push(v);return v;}
 for(let instanceIndex=0;instanceIndex<doc.instances.length;instanceIndex++){let ob=doc.instances[instanceIndex],model=table.get(ob.model);if(!model)throw Error('Missing model id: '+ob.model);
  let y=ob.yaw||0,sc=ob.scale??1,world=ob.matrix||trs(ob.position||[0,0,0],ob.quaternion||[0,Math.sin(y/2),0,Math.cos(y/2)],Array.isArray(sc)?sc:[sc,sc,sc]);
  for(let node of model.nodes){let m=mul(world,node.matrix),{n,sign}=nmatrix(m),box=corners(node.geom.box,m),center=box[0].map((a,i)=>(a+box[1][i])/2);
   let near=pfield.map((q,i)=>[i,(q[0]-center[0])**2+(q[2]-center[2])**2+(.7*(q[1]-center[1]))**2]).sort((a,b)=>a[1]-b[1]);let b=near[1]||near[0],k=1/(1+Math.exp(Math.min(32,.16*(b[1]-near[0][1]))));
   let row={matrix:m,data:new Float32Array([...m,...n,near[0][0],b[0],k,sign,vertexGI.offset(instanceIndex,ob.model,node)]),box,center,
   packets:node.geom.prepared.packets.map(q=>({...q,box:preparedBounds(q.box,m)}))};
   row.sheets=node.geom.thinSheets?.map(q=>({...q,worldCenter:transform(m,q.center),worldBox:q.bounds?corners(q.bounds,m):null}))||null;row.dynamic=node.geom.mat.label==='Kitahashi | physical rotary grip';
   if(ob.visualPass==='farTerrain'){if(ob.model!=='r23-dem-transport-near')throw Error('Invalid far pass source');continue;}
   if(!row.dynamic)polygons.push(...worldPolygons(node.geom.prepared.polygons,m,node.geom.mat.double,sign));batch(node.geom,sign).rows.push(row);triangles+=node.geom.tri;
   for(let j=0;j<3;j++){bounds[0][j]=Math.min(bounds[0][j],box[0][j]);bounds[1][j]=Math.max(bounds[1][j],box[1][j]);}
  }}
 vertexGI.assertUsed();
 for(let b of batches){
  let geom=b.geom;g.bindVertexArray(b.vao);for(let i=0;i<6;i++){let a=geom.attrs[i];if(a){g.bindBuffer(g.ARRAY_BUFFER,a.buf);g.enableVertexAttribArray(i);g.vertexAttribPointer(i,a.size,a.type,a.norm,a.stride,a.off);}else g.disableVertexAttribArray(i);}
  if(geom.ind)g.bindBuffer(g.ELEMENT_ARRAY_BUFFER,geom.ind.buf);
  g.bindBuffer(g.ARRAY_BUFFER,b.ib);b.staging=new Float32Array(b.rows.length*30);g.bufferData(g.ARRAY_BUFFER,b.staging.byteLength,g.DYNAMIC_DRAW);
  for(let i=6;i<=13;i++){let size=i<10||i===13?4:3,off=i<10?(i-6)*4:i<13?16+(i-10)*3:25;g.enableVertexAttribArray(i);g.vertexAttribPointer(i,size,g.FLOAT,false,120,off*4);g.vertexAttribDivisor(i,1);}
  g.enableVertexAttribArray(15);g.vertexAttribPointer(15,1,g.FLOAT,false,120,116);g.vertexAttribDivisor(15,1);
  if(geom.contactUV){let a=geom.contactUV;g.bindBuffer(g.ARRAY_BUFFER,a.buf);g.enableVertexAttribArray(14);g.vertexAttribPointer(14,2,a.type,a.norm,a.stride,a.off);}else g.disableVertexAttribArray(14);
  b.last=[];b.restoreDefault=()=>{if(!geom.contactUV)g.vertexAttrib2f(14,-1,-1);if(!geom.attrs[2])g.vertexAttrib2f(2,0,0);if(!geom.attrs[3])g.vertexAttrib2f(3,0,0);if(!geom.attrs[4])g.vertexAttrib4f(4,1,1,1,1);if(!geom.attrs[5])g.vertexAttrib4f(5,0,0,0,1);};
 }g.bindVertexArray(null);
 const visibility=createVisibility(polygons,blockerField?.rectangles??[]);
 const multi=g.getExtension('WEBGL_multi_draw');
 let counts=new Int32Array(32),offsets=new Int32Array(32),instances=new Int32Array(32).fill(1),visStats={};
 const atlas=shadowAtlasLayout(Math.min(graphicsBudget(g).compatible?2048:Infinity,g.getParameter(g.MAX_TEXTURE_SIZE))),shadowSize=atlas.near[2],iLM=shadowProjection(bounds,SUN,PLAYABLE_SHADOW_RECEIVERS),iFarLM=shadowProjection(bounds,SUN),is=g.createTexture(),sf=g.createFramebuffer();
 let nearPlanes=planes(iLM),farPlanes=planes(iFarLM),shadowNearTriangles=0,shadowFarTriangles=0,shadowNearDraws=0,shadowFarDraws=0;
 const uvRect=r=>[r[0]/atlas.width,r[1]/atlas.height,r[2]/atlas.width,r[3]/atlas.height],nearRect=uvRect(atlas.near),farRect=uvRect(atlas.far),thinRects=atlas.thin.flatMap(uvRect);
 g.bindTexture(g.TEXTURE_2D,is);g.texStorage2D(g.TEXTURE_2D,1,g.DEPTH_COMPONENT24,atlas.width,atlas.height);
 for(let [p,v] of [[g.TEXTURE_COMPARE_MODE,g.NONE],[g.TEXTURE_COMPARE_FUNC,g.LEQUAL],[g.TEXTURE_MIN_FILTER,g.NEAREST],[g.TEXTURE_MAG_FILTER,g.NEAREST],[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D,p,v);
 g.bindFramebuffer(g.FRAMEBUFFER,sf);g.framebufferTexture2D(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.TEXTURE_2D,is,0);g.drawBuffers([g.NONE]);g.readBuffer(g.NONE);if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)throw Error('Import shadow framebuffer incomplete');
 function bind(i,type,t){g.activeTexture(g.TEXTURE0+i);g.bindTexture(type,t);}
 let crankAngle=0;function material(m,U,isDepth,hasTan){g.uniform1f(U('kitahashiCrankAngle'),m.label==='Kitahashi | physical rotary grip'?-crankAngle:0);
  g.uniform4fv(U('baseFactor'),m.base);g.uniform1f(U('iThinIOR'),m.thinDielectric?.ior||0);g.uniform1f(U('iThinTau'),m.thinDielectric?.opticalDepth[0]||0);g.uniform3fv(U('sunDir'),SUN);g.uniform1f(U('alphaThreshold'),m.mode==='MASK'?m.cut:-1);let all=[],uv=[];
  for(let i=0;i<(isDepth?1:5);i++){let map=m.maps[i];all.push(...(map?.mat||mat3Identity));uv.push(map?.uv||0);bind(slots[i],g.TEXTURE_2D,(isDepth?map?.tex:gpu.resolve(map?.tex))||fallback[i]);}
  g.uniformMatrix3fv(U('uvX[0]'),false,all);g.uniform4i(U('uvSet'),uv[0],uv[1]||0,uv[2]||0,uv[3]||0);g.uniform1i(U('baseTex'),0);
  if(isDepth)return;g.uniform1i(U('uvEm'),uv[4]);for(let [i,n]of [[1,'ormTex'],[2,'normTex'],[3,'aoTex'],[4,'emTex']])g.uniform1i(U(n),slots[i]);
  g.uniform4f(U('material'),m.rough,m.metal,m.normal,m.ao);g.uniform3fv(U('emFactor'),m.em);g.uniform1f(U('specF0'),((1-m.ior)/(1+m.ior))**2);g.uniform1f(U('specWeight'),m.specWeight??1);
  g.uniform1i(U('iNormalRG'),m.maps[2]?.gpuRole==='n'?1:0);g.uniform1i(U('iMetalRG'),m.maps[1]?.gpuRole==='m'?1:0);g.uniform1i(U('unlit'),m.unlit?1:0);g.uniform1i(U('hasNormal'),m.maps[2]?1:0);
  const tm=m.maps[2];g.uniform1i(U('hasTangent'),hasTan&&(!tm||(tm.uv===0&&tm.mat[1]===0&&tm.mat[3]===0&&tm.mat[0]>0&&tm.mat[4]>0))?1:0);
  g.uniform1i(U('alphaBlend'),m.mode==='BLEND'?1:0);g.uniform1i(U('iClosedClear'),m.closedClear?1:0);g.uniform1i(U('isFoliage'),m.mode==='MASK'&&m.double&&m.metal<.25?1:0);g.uniform1i(U('outerGround'),m.label.startsWith('ambientCG Grass004')||m.label.startsWith('ambientCG Ground003')||m.label.startsWith('Native retained exact source soil')?1:0);
 }
 let lastTris=0,lastDraws=0,shadowDraws=0;
 function issue(b,rows,mirror,sub=null){if(!rows.length)return 0;g.bindVertexArray(b.vao);b.restoreDefault();
  if(rows.length!==b.last.length||rows.some((x,i)=>x!==b.last[i])){for(let j=0;j<rows.length;j++)b.staging.set(rows[j].data,j*30);
   g.bindBuffer(g.ARRAY_BUFFER,b.ib);g.bufferSubData(g.ARRAY_BUFFER,0,b.staging,0,rows.length*30);b.last=rows.slice();}
  g.frontFace((b.sign<0)!==mirror?g.CW:g.CCW);if(b.geom.mat.double)g.disable(g.CULL_FACE);else{g.enable(g.CULL_FACE);g.cullFace(g.BACK);}
  let h=b.geom;
  if(sub&&rows.length===1&&sub.count<h.count){
   let stride=h.ind?(h.ind.type===g.UNSIGNED_BYTE?1:h.ind.type===g.UNSIGNED_SHORT?2:4):1;
   if(multi&&sub.ranges.length>1){
    for(let j=0;j<sub.ranges.length;j++){const p=sub.ranges[j];counts[j]=p.count;offsets[j]=h.ind?h.ind.off+p.first*stride:p.first;}
    if(h.ind)multi.multiDrawElementsInstancedWEBGL(h.mode,counts,0,h.ind.type,offsets,0,instances,0,sub.ranges.length);
    else multi.multiDrawArraysInstancedWEBGL(h.mode,offsets,0,counts,0,instances,0,sub.ranges.length);
   }else{for(const p of sub.ranges){if(h.ind)g.drawElementsInstanced(h.mode,p.count,h.ind.type,h.ind.off+p.first*stride,1);else g.drawArraysInstanced(h.mode,p.first,p.count,1);}}
   return sub.count/3;
  }
  if(h.ind)g.drawElementsInstanced(h.mode,h.count,h.ind.type,h.ind.off,rows.length);else g.drawArraysInstanced(h.mode,0,h.count,rows.length);return rows.length*h.tri;
 }
 g.viewport(0,0,atlas.width,atlas.height);g.disable(g.SCISSOR_TEST);g.depthMask(true);g.clear(g.DEPTH_BUFFER_BIT);g.enable(g.DEPTH_TEST);g.disable(g.BLEND);g.enable(g.POLYGON_OFFSET_FILL);g.polygonOffset(1.4,2.);g.useProgram(depthProgram);g.uniform1f(zU('thinLevel'),-1.);
 // Caster row clipped against the receiver's *sun* volume, not camera distance.
 // Any triangle which could cast onto a near receiver has overlapping projected
 // XY and is retained even when its actual building is far from the route.
 const cast=async(tile,lm,plane,rows,threshold,near)=>{let queued=0,calls=0;
  g.viewport(...tile);g.uniformMatrix4fv(zU('vM'),false,lm);g.uniform1f(zU('thinLevel'),threshold);
  for(const b of rows){let r=b.rows.filter(x=>visible(x.box,plane,null));if(!r.length)continue;material(b.geom.mat,zU,true,false);let n=issue(b,r,false);shadowDraws++;if(near){shadowNearTriangles+=n;shadowNearDraws++;}else{shadowFarTriangles+=n;shadowFarDraws++;}queued+=n;calls++;if(queued>=180000||calls>=48){await drainGpu(g,'порция карты теней');queued=calls=0;}}if(calls)await drainGpu(g,'карта теней');
 };
 const solid=batches.filter(b=>b.geom.mat.mode!=='BLEND'),thin=batches.filter(b=>b.geom.mat.mode==='BLEND'&&b.geom.mat.base[3]>.01);
 await cast(atlas.near,iLM,nearPlanes,solid,-1,true);await cast(atlas.far,iFarLM,farPlanes,solid,-1,false);
 for(let i=0;i<4&&thin.length;i++)await cast(atlas.thin[i],iLM,nearPlanes,thin,(i+.5)*.25,true);
 g.disable(g.POLYGON_OFFSET_FILL);g.frontFace(g.CCW);g.disable(g.CULL_FACE);g.bindVertexArray(null);g.bindFramebuffer(g.FRAMEBUFFER,null);
 const shadowUniform=new Map();
 function bindShadow(p){let l=shadowUniform.get(p);if(!l){l=['iShadow','iLM','iFarLM','iNearRect','iFarRect','iThinRects[0]','iTexel','iHasThin','iSoftDisk'].map(n=>g.getUniformLocation(p,n));shadowUniform.set(p,l);}
  bind(5,g.TEXTURE_2D,is);g.uniform1i(l[0],5);g.uniformMatrix4fv(l[1],false,iLM);g.uniformMatrix4fv(l[2],false,iFarLM);
  g.uniform4fv(l[3],nearRect);g.uniform4fv(l[4],farRect);g.uniform4fv(l[5],thinRects);g.uniform2f(l[6],1/atlas.near[2],1/atlas.far[2]);g.uniform1i(l[7],thin.length>0?1:0);g.uniform1i(l[8],flags.has('hardShadowReference')?0:1);}

 const hasBlend=batches.some(b=>b.geom.mat.mode==='BLEND');let nextDetail=0;
 const distanceToBox=(p,b)=>Math.hypot(...p.map((v,i)=>Math.max(b[0][i]-v,0,v-b[1][i])));
 function requestDetail(eye,ordered){
  if(!graphicsBudget(g).detailBudget||performance.now()<nextDetail)return;nextDetail=performance.now()+260;
  const seen=new Set(ordered.map(x=>x[0]));
  // Preload the full working neighbourhood, including surfaces just around a corner:
  // distant/missed geometry keeps its complete low chain, not a placeholder.
  for(const b of batches){let dist=Infinity,span=0;for(const r of b.rows){const d=distanceToBox(eye,r.box);if(d<dist){dist=d;span=Math.max(...r.box[1].map((v,i)=>v-r.box[0][i]));}}
   if(dist>28)continue;const cap=dist<3?2048:dist<9||span>8&&dist<20?1024:dist<18?640:512,priority=dist+(seen.has(b)?0:5);
   for(const m of b.geom.mat.maps)if(m?.tex)gpu.want(m.tex,cap,priority);
  }
 }
 const isLateGround=b=>b.geom.mat.label.startsWith('ambientCG Grass004')||b.geom.mat.label.startsWith('ambientCG Ground003')||b.geom.mat.label.startsWith('Native retained exact source soil');
 function draw(vM,eye,clip,blend,mirror,cullM=vM,lateGround=false){if(blend&&!hasBlend)return;
  let f=planes(cullM),ordered=[],frustum=0,rejected=0,packetRejected=0;
  if(!disableVis&&!blend&&!lateGround)visibility.prepare(cullM,eye,clip,mirror);
  for(let b of batches){
   if((b.geom.mat.mode==='BLEND')!==blend)continue;if(!blend&&isLateGround(b)!==lateGround)continue;
   let rows=b.rows.filter(r=>visible(r.box,f,clip));if(!rows.length)continue;
   frustum+=rows.length*b.geom.tri;
   if(!disableVis&&!blend){
    const n=rows.length;rows=rows.filter(r=>r.dynamic||!visibility.hidden(r.box));rejected+=(n-rows.length)*b.geom.tri;
   }
   if(!rows.length)continue;
   let sub=null;
   if(!disableVis&&!blend&&b.rows.length===1&&rows[0].packets.length&&!rows[0].dynamic){
    sub=spans(rows[0].packets,f,clip,visibility);
    if(!sub.count){packetRejected+=b.geom.tri;continue;}
    if(!multi&&sub.ranges.length>3&&sub.count>b.geom.count*.55)sub=null;
    if(sub)packetRejected+=b.geom.tri-sub.count/3;
   }
   ordered.push([b,rows,sub]);
  }
  if(!mirror&&!blend){if(!lateGround){requestDetail(eye,ordered);lastTris=0;lastDraws=0;visStats={...visibility.stats(),frustum,rejected,packetRejected,packCalls:0};}else{visStats.frustum=(visStats.frustum||0)+frustum;visStats.rejected=(visStats.rejected||0)+rejected;visStats.packetRejected=(visStats.packetRejected||0)+packetRejected;}}
  if(!ordered.length)return;
  g.enable(g.DEPTH_TEST);g.depthMask(!blend);if(blend){g.enable(g.BLEND);g.blendFunc(g.SRC_ALPHA,g.ONE_MINUS_SRC_ALPHA);}else g.disable(g.BLEND);
  function use(pr,U){
   g.useProgram(pr);optics.bind(pr);dielectric.bind(pr);moving.bindShadow(pr);town.bind(U);vertexGI.bind(U);g.uniform1i(U('iContactOn'),contactReference?0:1);bindShadow(pr);bind(11,g.TEXTURE_2D_ARRAY,measuredSun);g.uniform1i(U('mixedSunAtlas'),11);bind(2,g.TEXTURE_2D,sm);g.uniform1i(U('oldShadow'),2);g.uniformMatrix4fv(U('oldLM'),false,lm);
   bind(15,g.TEXTURE_2D_ARRAY,env);g.uniform1i(U('diffuseSH'),15);g.uniform3fv(U('sunDir'),SUN);g.uniform3fv(U('sunRGB'),WHITE);g.uniform3fv(U('outerSky[0]'),constEdgeSky[PROFILE.kind].flat());g.uniform3fv(U('eye'),eye);g.uniform4fv(U('clip'),clip);g.uniformMatrix4fv(U('vM'),false,vM);
  }
  if(blend){const list=[];let dist=c=>(c[0]-eye[0])**2+(c[1]-eye[1])**2+(c[2]-eye[2])**2;for(let [b,rows]of ordered)for(let r of rows){if(r.sheets&&!thinReference){for(const q of r.sheets){if(q.worldBox&&!visible(q.worldBox,f,clip))continue;list.push([b,[r],{count:q.indexCount,ranges:[{first:q.firstIndex,count:q.indexCount}]},dist(q.worldCenter)]);}}else list.push([b,[r],null,dist(r.center)]);}ordered=list.sort((a,b)=>b[3]-a[3]);}
  let current=null,U=mainU,initialized=new Set(),lastMaterial=null,lastTangent=false;
  // Original primitive and instance order stays precisely as authored.
  for(let [b,rows,sub]of ordered){
   let pr=opaqueProgram!==meshProgram&&!mirror&&!blend&&b.geom.mat.mode==='OPAQUE'?opaqueProgram:meshProgram;
   if(pr!==current){current=pr;U=pr===opaqueProgram?opaqueU:mainU;lastMaterial=null;if(initialized.has(pr))g.useProgram(pr);else{initialized.add(pr);use(pr,U);}}
   let tangent=!!b.geom.attrs[5];if(b.geom.mat!==lastMaterial||tangent!==lastTangent){material(b.geom.mat,U,false,tangent);lastMaterial=b.geom.mat;lastTangent=tangent;}let n;if(blend&&b.geom.mat.thinDielectric&&!thinReference){
    // Far-to-near per sheet, transmission first then reflected radiance. Alpha channel untouched.
    if(thinTwoPass){g.uniform1i(U('iThinPass'),1);g.blendFuncSeparate(g.ZERO,g.SRC_COLOR,g.ZERO,g.ONE);n=issue(b,rows,mirror,sub);g.uniform1i(U('iThinPass'),2);g.blendFuncSeparate(g.ONE,g.ONE,g.ZERO,g.ONE);issue(b,rows,mirror,sub);}else{g.uniform1i(U('iThinPass'),3);g.blendFuncSeparate(g.ONE,g.ONE_MINUS_SRC_ALPHA,g.ZERO,g.ONE);n=issue(b,rows,mirror,sub);}
    g.uniform1i(U('iThinPass'),0);g.blendFunc(g.SRC_ALPHA,g.ONE_MINUS_SRC_ALPHA);
   }else{g.uniform1i(U('iThinPass'),0);n=issue(b,rows,mirror,sub);}
   if(!mirror){lastTris+=n;lastDraws++;if(!blend&&sub)visStats.packCalls+=multi?1:sub.ranges.length;}
  }
 g.frontFace(g.CCW);g.disable(g.CULL_FACE);g.disable(g.BLEND);g.depthMask(true);g.bindVertexArray(null);
 }
 const edgeFieldUniforms=new Map();
 function bindEdgeField(p){let U=edgeFieldUniforms.get(p);if(!U){const m=new Map();U=n=>{if(!m.has(n))m.set(n,g.getUniformLocation(p,n));return m.get(n)};edgeFieldUniforms.set(p,U);}
  town.bind(U);bindShadow(p);bind(15,g.TEXTURE_2D_ARRAY,env);g.uniform1i(U('edgeDiffuseSH'),15);
  bind(11,g.TEXTURE_2D_ARRAY,measuredSun);g.uniform1i(U('edgeMeasuredSun'),11);
  bind(9,g.TEXTURE_2D,sm);g.uniform1i(U('edgeNativeShadow'),9);g.uniformMatrix4fv(U('edgeNativeLM'),false,lm);
 }
 return {crank:a=>{crankAngle=a},draw,bindShadow,bindEdgeField,streamStep:gpu.step,needsDetail:gpu.hasPending,refreshDetails:eye=>{nextDetail=0;requestDetail(eye,[])},occluded:box=>!disableVis&&!flags.has('noNativeOcclusion')&&visibility.hidden(box),stats:()=>({facades:gpu.facade.stats(),models:table.size,instances:doc.instances.length,peakLoads,loadMs:Math.round(loadMs),modelDecodedBytes:[...table.values()].reduce((a,m)=>a+m.rawBytes,0),textureStorage:gpu.stats(),contactAtlas:vertexGI.stats(),diagnosticContactOff:contactReference,diagnosticThinReference:thinReference,primitives:batches.length,totalTriangles:triangles,visibleTriangles:lastTris,drawCalls:lastDraws,visibility:{...visStats,enabled:!disableVis,opaqueFast:opaqueProgram!==meshProgram,shaderSpecialized:fragment===activeFragment&&active},shadowDraws,shadowSize,shadowFarSize:atlas.far[2],shadowAtlas:[atlas.width,atlas.height],shadowNearTriangles,shadowFarTriangles,shadowNearDraws,shadowFarDraws,irradianceProbes:pfield.length,rangeAwareGGX:town.active,transmittingPrimitives:thin.length,reflectionCaptures:town.sites,
  textures:[...table.values()].reduce((a,m)=>a+m.textures,0),bounds})};
}
