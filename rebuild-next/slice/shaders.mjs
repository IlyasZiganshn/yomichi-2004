import {roadGLSL} from '../../day-road.mjs';
import {dielectricGLSL} from '../../thin-dielectric.mjs';
const H='#version 300 es\nprecision highp float;precision highp int;\n';
export const meshVertex=H+`layout(location=0)in vec3 pos;layout(location=1)in vec3 norm;layout(location=2)in vec2 u0;layout(location=3)in vec2 u1;layout(location=4)in vec4 color;uniform mat4 model,vp;uniform mat3 normalM;out vec3 P,N;out vec2 U0,U1;out vec4 C;void main(){vec4 p=model*vec4(pos,1.);P=p.xyz;N=normalize(normalM*norm);U0=u0;U1=u1;C=color;gl_Position=vp*p;}`;
export const terrainVertex=H+`layout(location=0)in vec3 pos;layout(location=1)in vec3 norm;layout(location=2)in vec2 u0;uniform mat4 vp;out vec3 P,N;out vec2 U0,U1;out vec4 C;void main(){P=pos;N=norm;U0=u0;U1=u0;C=vec4(1.);gl_Position=vp*vec4(pos,1.);}`;
const pbr=dielectricGLSL+`
uniform mat4 lightVP;uniform vec3 eye,sunDir,sunE,skySH[9];uniform sampler2D shadowMap;uniform float shadowRes,exposure;uniform int depthPass,shadowMode,pilotEnabled,leafOptics,coverageAA;uniform highp sampler3D pilotVolume;uniform vec3 pilotOrigin,pilotDim;uniform float pilotStep;
#ifdef CANDIDATE_LIGHT
uniform int candidateMode,hdrMode;
#ifdef NEIGHBORHOOD_LIGHT
uniform int indoorRangeDiagnostic;
#endif
uniform vec2 measuredThin;uniform vec3 exactGlass;
uniform highp sampler3D roomVolume;
uniform highp usampler3D outerSelection,roomSelection;
uniform highp sampler2DArray candidateSpec;
uniform highp sampler2D probePositions,brdfLUT;
#endif
const float PI=3.141592653589793;
vec3 lin(vec3 c){return mix(c/12.92,pow(max((c+.055)/1.055,vec3(0.)),vec3(2.4)),step(vec3(.04045),c));}
vec3 display(vec3 c){c=max(c*exposure,vec3(0.));c=c/(1.+c);return mix(12.92*c,1.055*pow(c,vec3(1./2.4))-.055,step(vec3(.0031308),c));}
vec3 irradianceSky(vec3 n){float x=n.x,y=n.y,z=n.z;return max(vec3(0.),.2820947918*skySH[0]+.4886025119*(y*skySH[1]+z*skySH[2]+x*skySH[3])+1.0925484306*(x*y*skySH[4]+y*z*skySH[5]+x*z*skySH[7])+.3153915653*(3.*z*z-1.)*skySH[6]+.5462742153*(x*x-y*y)*skySH[8]);}
vec4 pilotBand(vec3 local,float band){return texture(pilotVolume,vec3((local.xy+.5)/pilotDim.xy,(local.z+.5+band*pilotDim.z)/(pilotDim.z*7.)));}
#ifdef CANDIDATE_LIGHT
bool insideBox(vec3 p,vec3 lo,vec3 hi){return all(greaterThanEqual(p,lo))&&all(lessThanEqual(p,hi));}
int roomIndex(vec3 p){
 if(insideBox(p,vec3(3.58,.145,-9.935),vec3(7.87,2.84,-4.175)))return 1;
#ifdef NEIGHBORHOOD_LIGHT
 if(insideBox(p,vec3(-10.88,.253,-17.78),vec3(-4.77,2.573,-13.16)))return 2;
 if(insideBox(p,vec3(5.8975,.27,-23.389),vec3(11.77,2.57,-18.521)))return 3;
#endif
 return 0;
}
vec3 fieldCoord(vec3 p,int rid){
 if(rid==1)return clamp((p-vec3(3.605,.17,-9.91))/.25,vec3(0.),vec3(17.,11.,23.));
#ifdef NEIGHBORHOOD_LIGHT
 if(rid==2)return clamp((p-vec3(-10.855,.278,-17.755))/.25,vec3(0.),vec3(25.,10.,19.));
 if(rid==3)return clamp((p-vec3(5.9225,.295,-23.364))/.25,vec3(0.),vec3(24.,10.,20.));
#endif
 return p-vec3(-18.,.1,-46.);
}
vec4 candidateBand(vec3 q,int rid,float band){
#ifdef NEIGHBORHOOD_LIGHT
 if(rid>0){float count=rid==1?24.:rid==2?20.:21.,off=rid==1?0.:rid==2?168.:308.;return texture(roomVolume,vec3((q.xy+.5)/vec2(26.,12.),(q.z+.5+off+band*count)/455.));}
#else
 if(rid==1)return texture(roomVolume,vec3((q.xy+.5)/vec2(18.,12.),(q.z+.5+band*24.)/168.));
#endif
 return texture(pilotVolume,vec3((q.xy+.5)/vec2(37.,9.),(q.z+.5+band*73.)/511.));
}
uvec4 selectedProbeIDs(vec3 q,int rid){
 ivec3 c=ivec3(floor(q+.5));
#ifdef NEIGHBORHOOD_LIGHT
 if(rid>0){c.z+=rid==1?0:rid==2?24:44;return texelFetch(roomSelection,c,0);}
#else
 if(rid==1)return texelFetch(roomSelection,c,0);
#endif
 return texelFetch(outerSelection,c,0);
}
vec2 probeUV(vec3 d){return vec2(atan(d.z,d.x)/(2.*PI)+.5,asin(clamp(d.y,-1.,1.))/PI+.5);}
float probeRange(vec3 dir,int id){
 vec2 c=probeUV(dir)*vec2(64.,32.)-.5;c.y=clamp(c.y,0.,31.);
 ivec2 ij=ivec2(floor(c));int x=(ij.x+64)%64,y=ij.y,x1=(x+1)%64,y1=min(y+1,31);
 float a=texelFetch(candidateSpec,ivec3(x,y,id),0).a,b=texelFetch(candidateSpec,ivec3(x1,y,id),0).a;
 float c0=texelFetch(candidateSpec,ivec3(x,y1,id),0).a,d=texelFetch(candidateSpec,ivec3(x1,y1,id),0).a;
 return min(min(a,b),min(c0,d));
}
vec3 candidateReflection(vec3 p,vec3 gn,vec3 R,float rough){
 if(candidateMode<2)return vec3(0.);
 vec3 pos=p+gn*.04;int rid=roomIndex(pos);bool inside=rid>0;vec3 q=fieldCoord(pos,rid);
 if(!inside&&(any(lessThan(q,vec3(0.)))||any(greaterThan(q,vec3(36.,8.,72.)))))return vec3(0.);
 uvec4 ids=selectedProbeIDs(q,rid);
 vec3 rad=vec3(0.);float sumW=0.,nearest=100.;float nearDist=inside?2.5:7.,farDist=inside?5.:14.;
 for(int k=0;k<4;k++){
  int id=int(ids[k])-1;if(id<0)continue;
  vec3 probe=texelFetch(probePositions,ivec2(id,0),0).xyz,delta=pos-probe;float dist=length(delta);
  if(dist>farDist)continue;
  if(dist>1e-5&&dist>probeRange(delta/dist,id)+.12)continue;
  float w=1./pow(max(dist,.15),2.);nearest=min(nearest,dist);
  rad+=textureLod(candidateSpec,vec3(probeUV(R),float(id)),rough*5.).rgb*w;sumW+=w;
 }
 if(sumW<=0.)return vec3(0.);
 return max(rad/sumW,vec3(0.))*clamp((farDist-nearest)/(farDist-nearDist),0.,1.);
}
vec3 envSpecular(vec3 p,vec3 gn,vec3 n,vec3 v,float rough,vec3 F0,float nv){
 vec2 lut=texture(brdfLUT,vec2(clamp(nv,0.,1.),rough)).rg;
 return candidateReflection(p,gn,reflect(-v,n),rough)*(F0*lut.x+lut.y);
}
#ifdef NEIGHBORHOOD_LIGHT
vec3 exactProbeIrradiance(int id,vec3 n){
 vec4 a=texelFetch(probePositions,ivec2(id,1),0),b=texelFetch(probePositions,ivec2(id,2),0),c=texelFetch(probePositions,ivec2(id,3),0),d=texelFetch(probePositions,ivec2(id,4),0),e=texelFetch(probePositions,ivec2(id,5),0),f=texelFetch(probePositions,ivec2(id,6),0),g=texelFetch(probePositions,ivec2(id,7),0);
 float x=n.x,y=n.y,z=n.z;
 return .2820947918*a.xyz+.4886025119*(y*vec3(a.w,b.xy)+z*vec3(b.zw,c.x)+x*c.yzw)+1.0925484306*(x*y*d.xyz+y*z*vec3(d.w,e.xy)+x*z*f.yzw)+.3153915653*(3.*z*z-1.)*vec3(e.zw,f.x)+.5462742153*(x*x-y*y)*g.xyz;
}
vec3 rangeCheckedIndoor(vec3 pos,vec3 n,vec3 q,int rid){
 uvec4 ids=selectedProbeIDs(q,rid);vec3 E=vec3(0.);float sumW=0.,nearest=100.;
 for(int k=0;k<4;k++){
  int id=int(ids[k])-1;if(id<0)continue;
  vec3 probe=texelFetch(probePositions,ivec2(id,0),0).xyz,delta=pos-probe;float dist=length(delta);
  if(dist>5.|| (dist>1e-5&&dist>probeRange(delta/dist,id)+.12))continue;
  float w=1./pow(max(dist,.15),2.);nearest=min(nearest,dist);E+=exactProbeIrradiance(id,n)*w;sumW+=w;
 }
 if(sumW<=0.)return vec3(0.);
 return max(E/sumW,vec3(0.))*clamp((5.-nearest)/2.5,0.,1.);
}
#endif
vec3 measuredDiffuse(vec3 p,vec3 n,vec3 geometricN,vec3 sky){
 vec3 pos=p+geometricN*.04;int rid=roomIndex(pos);bool inside=rid>0;vec3 q=fieldCoord(pos,rid);
 if(!inside&&(any(lessThan(q,vec3(0.)))||any(greaterThan(q,vec3(36.,8.,72.)))))return sky;
#ifdef NEIGHBORHOOD_LIGHT
 if(inside&&indoorRangeDiagnostic==1)return rangeCheckedIndoor(pos,n,q,rid);
#endif
 vec4 a=candidateBand(q,rid,0.),b=candidateBand(q,rid,1.),c=candidateBand(q,rid,2.),d=candidateBand(q,rid,3.),e=candidateBand(q,rid,4.),f=candidateBand(q,rid,5.),g=candidateBand(q,rid,6.);
 float x=n.x,y=n.y,z=n.z,weight=clamp(g.w,0.,1.);
 vec3 m=.2820947918*a.xyz+.4886025119*(y*vec3(a.w,b.xy)+z*vec3(b.zw,c.x)+x*c.yzw)+1.0925484306*(x*y*d.xyz+y*z*vec3(d.w,e.xy)+x*z*f.yzw)+.3153915653*(3.*z*z-1.)*vec3(e.zw,f.x)+.5462742153*(x*x-y*y)*g.xyz;
 return max(vec3(0.),m)+(inside?vec3(0.):(1.-weight)*sky);
}
#endif
vec3 surfaceIrradiance(vec3 p,vec3 n,vec3 geometricN,float ao){
 vec3 sky=irradianceSky(n)*ao;
#ifdef CANDIDATE_LIGHT
 if(candidateMode>0)return measuredDiffuse(p,n,geometricN,sky);
#endif
 if(pilotEnabled==0)return sky;
 vec3 q=(p+geometricN*.04-pilotOrigin)/pilotStep;
 if(any(lessThan(q,vec3(0.)))||any(greaterThan(q,pilotDim-1.)))return sky;
 vec4 a=pilotBand(q,0.),b=pilotBand(q,1.),c=pilotBand(q,2.),d=pilotBand(q,3.),e=pilotBand(q,4.),f=pilotBand(q,5.),g=pilotBand(q,6.);
 float x=n.x,y=n.y,z=n.z,weight=clamp(g.w,0.,1.);
 vec3 m=.2820947918*a.xyz+.4886025119*(y*vec3(a.w,b.xy)+z*vec3(b.zw,c.x)+x*c.yzw)+1.0925484306*(x*y*d.xyz+y*z*vec3(d.w,e.xy)+x*z*f.yzw)+.3153915653*(3.*z*z-1.)*vec3(e.zw,f.x)+.5462742153*(x*x-y*y)*g.xyz;
 // The volume stores E*cosine coefficients premultiplied by visibility confidence.
 // Replaces matching sky fraction; no duplicated sky or AO on measured transport.
 return max(vec3(0.),m)+(1.-weight)*sky;
}
float solarVisibility(vec3 p,vec3 shadingN,vec3 geometricN){
 if(shadowMode==2)return 1.;
 vec3 n=shadowMode==0?shadingN:geometricN;
 vec4 l=lightVP*vec4(p+n*(shadowMode==0?.012:.028),1.);vec3 q=l.xyz/l.w*.5+.5;
 vec3 dx=dFdx(q),dy=dFdy(q);float det=dx.x*dy.y-dx.y*dy.x;
 vec2 grad=abs(det)>1e-10?vec2(dx.z*dy.y-dy.z*dx.y,dx.x*dy.z-dy.x*dx.z)/det:vec2(0.);
 if(any(lessThan(q,vec3(0.)))||any(greaterThan(q,vec3(1.))))return 1.;
 float b=shadowMode==0?.00013+.0004*(1.-max(dot(n,sunDir),0.)):.00008+.00016*(1.-max(dot(n,sunDir),0.)),s=0.;
 for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){
  vec2 o=vec2(x,y)/shadowRes;float d=texture(shadowMap,q.xy+o).r;
  float rz=shadowMode==0?q.z:q.z+clamp(dot(grad,o),-.003,.003);
  s+=float(rz-b<=d);
 }
 return s/9.;
}
vec3 materialLight(vec3 c,float rough,float metal,float f0,float specWeight,vec3 n,vec3 geometricN,vec3 p,float ao){
 vec3 v=normalize(eye-p),l=sunDir;if(dot(n,v)<0.)n=-n;float nv=max(dot(n,v),.0001),nl=max(dot(n,l),0.);vec3 hh=v+l;vec3 h=length(hh)>.0001?normalize(hh):n;
 float nh=clamp(dot(n,h),0.,1.),vh=clamp(dot(v,h),0.,1.);float r=clamp(rough,.045,1.),a=r*r,a2=a*a,d=(1.-nh*nh)+a2*nh*nh;
 float D=a2/(PI*d*d),vis=.5/max(1e-10,nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2));
 vec3 F0=mix(vec3(f0),c,metal)*specWeight,F=F0+(vec3(1.)-F0)*pow(1.-vh,5.);
 vec3 direct=((1.-F)*(1.-metal)*c/PI+D*vis*F)*sunE*nl*solarVisibility(p,n,geometricN);
 // Unoccluded directional sky convolution only; AO is source material, not fabricated GI.
 vec3 result=direct+surfaceIrradiance(p,n,geometricN,ao)*(1.-F0)*(1.-metal)*c/PI;
#ifdef CANDIDATE_LIGHT
 result+=envSpecular(p,geometricN,n,v,r,F0,nv);
#endif
 return result;
}
#ifdef CANDIDATE_LIGHT
vec2 sourceGlassRT(float nv,vec3 optics){
 if(optics.x==5.){
  float slab=iThinRT(nv,optics.y,0.).x;
  float r=slab/max(.0001,2.-slab),op=clamp(r+optics.z*(1.-r),.001,1.);
  return vec2(min(r,op),1.-op);
 }
 return iThinRT(nv,optics.y,optics.z);
}
vec4 sourceGlassRadiance(vec3 p,vec3 gn,vec3 n,float rough,vec3 optics){
 vec3 v=normalize(eye-p),l=sunDir;float nv=clamp(dot(n,v),.0001,1.),nl=max(dot(n,l),0.);
 vec2 rt=sourceGlassRT(nv,optics);
 vec3 h=length(v+l)>1e-5?normalize(v+l):n;
 float nh=clamp(dot(n,h),0.,1.),a=rough*rough,a2=a*a,d=(1.-nh*nh)+a2*nh*nh;
 float D=a2/(PI*d*d),vis=.5/max(1e-10,nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2));
 // Same macro reflectance as source transport; do not reapply Fresnel at the half vector.
 vec2 lut=texture(brdfLUT,vec2(nv,rough)).rg;
 vec3 reflected=candidateReflection(p,gn,reflect(-v,n),rough)*rt.x*(lut.x+lut.y);
 vec3 solar=D*vis*rt.x*sunE*nl*solarVisibility(p,n,gn);
 return vec4(max(reflected+solar,vec3(0.)),1.-rt.y);
}
vec4 thinRadiance(vec3 p,vec3 gn,vec3 n,float rough,float ior,float tau){
 vec3 v=normalize(eye-p),l=sunDir;float nv=clamp(dot(n,v),.0001,1.),nl=max(dot(n,l),0.);
 vec2 rt=iThinRT(nv,ior,tau);
 vec3 h=length(v+l)>1e-5?normalize(v+l):n;
 float nh=clamp(dot(n,h),0.,1.),vh=clamp(dot(v,h),0.,1.),a=rough*rough,a2=a*a,d=(1.-nh*nh)+a2*nh*nh;
 float D=a2/(PI*d*d),vis=.5/max(1e-10,nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2));
 vec3 solar=D*vis*iThinRT(vh,ior,tau).x*sunE*nl*solarVisibility(p,n,gn);
 vec3 reflected=candidateReflection(p,gn,reflect(-v,n),rough)*rt.x+solar;
 // Premultiplied neutral transmission. Alpha is 1-T, not R: absorption
 // is retained, and no diffuse glass tint or background double counting.
 return vec4(max(reflected,vec3(0.)),1.-rt.y);
}
#endif
// Source-matched thin leaf transport: back hemisphere irradiance plus
// direct sun on the opposite physical side; no extra ambient/tint.
vec3 leafTransmission(vec3 tr,vec3 n,vec3 gn,vec3 p,float ao){
 if(leafOptics==0)return vec3(0.);
 return tr*(surfaceIrradiance(p,-n,-gn,ao)+sunE*max(0.,-dot(n,sunDir))*solarVisibility(p,-n,-gn))/PI;
}
float leafCoverage(float alpha,float cut){
 float width=max(.012,fwidth(alpha)*.65);
 return smoothstep(cut-width,cut+width,alpha);
}
vec3 bump(vec3 n,vec3 p,vec2 uv,vec3 nm){vec3 dx=dFdx(p),dy=dFdy(p);vec2 du=dFdx(uv),dv=dFdy(uv);float det=du.x*dv.y-du.y*dv.x;vec3 T=dx*dv.y-dy*du.y;T-=n*dot(n,T);if(abs(det)<1e-8||dot(T,T)<1e-10)return n;T=normalize(T)*sign(det);vec3 B=normalize(cross(n,T))*sign(det);return normalize(T*nm.x+B*nm.y+n*nm.z);}
`;
export const meshFragment=H+`in vec3 P,N;in vec2 U0,U1;in vec4 C;out vec4 outColor;
uniform sampler2D baseTex,mrTex,normalTex,aoTex,emTex;uniform vec4 baseFactor;uniform vec4 material;uniform vec3 emission;uniform float f0,specWeight,alphaCut;uniform int alphaMode,hasNormal,unlit,sourceLeaf;uniform mat3 uvTx[5];uniform int uvSet[5];
`+pbr+`
vec2 uvAt(int i){return (uvTx[i]*vec3(uvSet[i]==0?U0:U1,1.)).xy;}
void main(){vec4 bc=texture(baseTex,uvAt(0))*baseFactor*C;float coverage=1.;
 if(alphaMode==1){if(sourceLeaf==1&&coverageAA==1&&depthPass==0){coverage=leafCoverage(bc.a,alphaCut);if(coverage<=0.)discard;}else if(bc.a<alphaCut)discard;}
 if(depthPass==1){if(alphaMode==2)discard;outColor=vec4(1.);return;}
 vec4 mr=texture(mrTex,uvAt(1));vec3 n=normalize(N);if(dot(n,eye-P)<0.)n=-n;vec3 gn=n;
 if(hasNormal==1){vec2 tc=uvAt(2);vec3 q=texture(normalTex,tc).rgb*2.-1.;q.xy*=material.z;n=bump(n,P,tc,normalize(q));}
 float rough=clamp(material.x*mr.g,.045,1.),metal=clamp(material.y*mr.b,0.,1.),ao=mix(1.,texture(aoTex,uvAt(3)).r,material.w),sw=specWeight<0.?mr.a:specWeight;
#ifdef CANDIDATE_LIGHT
  if(hdrMode==3&&alphaMode==2&&exactGlass.x>0.){outColor=sourceGlassRadiance(P,gn,n,rough,exactGlass);return;}
  if(hdrMode==2&&candidateMode==2&&alphaMode==2&&measuredThin.x>1.){outColor=thinRadiance(P,gn,n,rough,measuredThin.x,measuredThin.y);return;}
#endif
 vec3 E=emission*texture(emTex,uvAt(4)).rgb;vec3 L=unlit==1?bc.rgb+E:materialLight(bc.rgb,rough,metal,f0,sw,n,gn,P,ao)+E;
 if(sourceLeaf==1&&unlit==0)L+=leafTransmission(bc.rgb*.08,n,gn,P,ao);
#ifdef CANDIDATE_LIGHT
 if(hdrMode>0){
  outColor=vec4(max(L,vec3(0.))*(alphaMode==2?bc.a:1.),alphaMode==2?bc.a:coverage);return;
 }
#endif
 outColor=vec4(display(L),alphaMode==2?bc.a:coverage);
}`;
export const nativeVertex=H+`layout(location=0)in vec3 pos;layout(location=1)in vec4 normFlag;layout(location=2)in vec2 u0;layout(location=3)in vec4 rgbTile;uniform mat4 vp;out vec3 P,N,C;out vec2 U;flat out int kind,tile;void main(){P=pos;N=normalize(normFlag.xyz);C=rgbTile.rgb;U=u0;kind=int(round(normFlag.w*127.));tile=int(round(rgbTile.a*255.));gl_Position=vp*vec4(pos,1.);}`;
export const nativeFragment=H+`in vec3 P,N,C;in vec2 U;flat in int kind,tile;out vec4 outColor;uniform highp sampler2DArray colorTex,surfaceTex;uniform vec3 averageColor[24];uniform int transparentPass;`+pbr+roadGLSL+`void main(){vec4 tx=texture(colorTex,vec3(U,float(tile)));float coverage=1.;if(kind==2&&tile>=8){if(coverageAA==1&&depthPass==0){coverage=leafCoverage(tx.a,.5);if(coverage<=0.)discard;}else if(tx.a<.5)discard;}if((transparentPass==0&&kind==1)||(transparentPass==1&&kind!=1))discard;if(depthPass==1){if(kind==1)discard;outColor=vec4(1.);return;}
vec3 q=texture(surfaceTex,vec3(U,float(tile))).rgb;vec3 c=lin(clamp(tile>=14&&tile<=19?tx.rgb:C*(tile==0?vec3(1.):tx.rgb/max(averageColor[tile],vec3(.1))),.008,1.));vec3 n=normalize(N);if(dot(n,eye-P)<0.)n=-n;vec3 gn=n;
if(tile!=0){vec2 xy=(q.rg*2.-1.)*.64;n=bump(n,P,U,vec3(xy,sqrt(max(.02,1.-dot(xy,xy)))));}
// Physical source asphalt and metric source sign atlas (no old irradiance).
if(tile>=14&&tile<=19)c=ySignPaint(U,tile,dFdx(U),dFdy(U));
if(tile==1&&gn.y>.78&&P.y<.6){vec3 oldC=c,oldN=n;measurePavement(P,gn,C,oldC,oldN,c,n,q);}

vec3 L=materialLight(c,kind==1?.10:(kind==4?.37:clamp(q.b,.32,.98)),kind==4?.8:0.,.038,1.,n,gn,P,1.);
if(kind==2)L+=leafTransmission(min(vec3(.024,.084,.010),max(vec3(0.),1.-c)),n,gn,P,1.);
#ifdef CANDIDATE_LIGHT
if(hdrMode>0){outColor=vec4(max(L,vec3(0.))*(kind==1?.15:1.),kind==1?.15:coverage);return;}
#endif
outColor=vec4(display(L),kind==1?.15:coverage);}`;
export const skyVertex=H+`out vec2 uv;void main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));uv=p;gl_Position=vec4(p*2.-1.,0.,1.);}`;
export const skyFragment=H+`in vec2 uv;uniform sampler2D skyTex;uniform vec3 fw,rightDir,upDir;uniform float tanHalf,aspect,exposure;uniform int hdrMode;out vec4 c;void main(){vec2 k=uv*2.-1.;vec3 d=normalize(fw+rightDir*k.x*tanHalf*aspect+upDir*k.y*tanHalf);vec2 t=vec2(fract(atan(d.z,d.x)*.1591549431+1.),clamp(d.y,0.,1.));vec3 a=max(textureLod(skyTex,t,0.).rgb,vec3(0.));if(hdrMode>0){c=vec4(a,1.);return;}a*=exposure;a=a/(1.+a);c=vec4(mix(12.92*a,1.055*pow(a,vec3(1./2.4))-.055,step(vec3(.0031308),a)),1.);}`;

export const toneFragment=H+`in vec2 uv;uniform sampler2D hdrTex;uniform float exposure;out vec4 c;void main(){vec3 a=max(texture(hdrTex,uv).rgb*exposure,vec3(0.));a=a/(1.+a);c=vec4(mix(12.92*a,1.055*pow(a,vec3(1./2.4))-.055,step(vec3(.0031308),a)),1.);}`;
