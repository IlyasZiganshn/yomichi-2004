import {shadowCompareGLSL} from './shadow-compare.mjs?v=r12';
// Two static solar receiver cascades in *one* raw depth atlas with explicit comparisons.
// Near map fits the entire walkable district + old Aki/court, not horizon bounds.
// Four alpha-transmission depth bands share the near projection. Far silhouettes
// retain their own independent whole-world map. No map recapture while walking.
export const cascadeShadowGLSL=`
${shadowCompareGLSL}
uniform highp sampler2D iShadow;
uniform mat4 iLM,iFarLM;
uniform vec4 iNearRect,iFarRect,iThinRects[4];
uniform vec2 iTexel;
uniform int iHasThin,iSoftDisk;
YDepthQuad iTileQuad(vec4 rect,vec2 u){
 vec2 size=vec2(textureSize(iShadow,0)),inset=.53/(rect.zw*size);
 return yDepthQuad(iShadow,rect.xy+clamp(u,inset,1.-inset)*rect.zw);
}
float iTileDepth(vec4 rect,vec2 u,float z){return yCompareQuad(iTileQuad(rect,u),z);}
float iClipValid(vec3 p){return step(0.,min(min(p.x,p.y),p.z))*step(max(max(p.x,p.y),p.z),1.);}
float iPCF(vec3 p,vec3 gx,vec3 gy,vec4 rect,float tx){
 float det=gx.x*gy.y-gy.x*gx.y;
 vec2 dz=abs(det)>1e-12?vec2(gx.z*gy.y-gy.z*gx.y,gx.x*gy.z-gy.x*gx.z)/det:vec2(0.);
 dz=clamp(dz,vec2(-5.),vec2(5.));vec2 dx=vec2(tx,0.),dy=dx.yx;
 vec2 o0=-.8*dx-.32*dy,o1=.32*dx-.8*dy,o2=.8*dx+.32*dy,o3=-.32*dx+.8*dy;
 float z=p.z-.000025;
 return .25*(iTileDepth(rect,p.xy+o0,z+dot(dz,o0))+iTileDepth(rect,p.xy+o1,z+dot(dz,o1))+iTileDepth(rect,p.xy+o2,z+dot(dz,o2))+iTileDepth(rect,p.xy+o3,z+dot(dz,o3)));
}
// One compare-depth sampler; estimate blocker depth in actual light-space metres.
// Sun angular radius 0.266 degrees. Search/filter ellipse uses orthographic
// projection row lengths, not ad-hoc screen pixels or a global shadow blur.
float iSearchDepth(vec4 rect,vec2 u,float receiver){
 float lo=0.,hi=clamp(receiver,0.,1.);YDepthQuad q=iTileQuad(rect,u);
 // At a physical blocker, binary comparisons recover approximate first depth.
 for(int j=0;j<7;j++){float m=.5*(lo+hi);if(yCompareQuad(q,m)>.5)lo=m;else hi=m;}
 return .5*(lo+hi);
}
vec2 iUVScale(mat4 lm){return .5*vec2(length(vec3(lm[0].x,lm[1].x,lm[2].x)),length(vec3(lm[0].y,lm[1].y,lm[2].y)));}
float iZScale(mat4 lm){return .5*length(vec3(lm[0].z,lm[1].z,lm[2].z));}
const vec2 iDisk[8]=vec2[8](vec2(.353553,.0),vec2(-.451545,.413652),vec2(.069116,-.787541),vec2(.568899,.742031),vec2(-.93784,-.16589),vec2(.84479,-.53531),vec2(-.2592,.96582),vec2(.26367,-.96464));
float iSoftPCF(vec3 p,vec3 gx,vec3 gy,vec4 rect,float tx,mat4 lm){
 float det=gx.x*gy.y-gy.x*gx.y;
 vec2 dz=abs(det)>1e-12?vec2(gx.z*gy.y-gy.z*gx.y,gx.x*gy.z-gy.x*gx.z)/det:vec2(0.);
 dz=clamp(dz,vec2(-5.),vec2(5.));float z=p.z-.000025;
 float aa=iPCF(p,gx,gy,rect,tx);if(iSoftDisk==0)return aa;
 // Largest conceivable disk footprint: blocker at the light frustum's near plane.
 const float sunR=.00464260916;float zScale=max(iZScale(lm),1e-6);vec2 unit=iUVScale(lm),search=max(vec2(tx),p.z/zScale*sunR*unit);
 float sum=0.;int count=0;float blocker=0.;
 // Query four distinct sectors of potential penumbra; deterministic across frames.
 for(int k=0;k<4;k++){vec2 o=iDisk[2*k+1]*search;float d=iTileDepth(rect,p.xy+o,z+dot(dz,o));sum+=d;if(d<.5){count++;}}
 // Early out on unambiguous large uniform areas. The old small PCF is exact for
 // contacts narrower than one atlas pixel and guards the binary search itself.
 if((aa>.9999&&sum>3.9996)||(aa<.0001&&sum<.0004))return aa;
 if(count==0&&aa>.9999)return aa;
 // Average blocker distance from up to two occluded positions + center when blocked.
 if(iTileDepth(rect,p.xy,z)<.5){blocker+=iSearchDepth(rect,p.xy,z);count=1;}else count=0;
 for(int k=0;k<4;k++){vec2 o=iDisk[2*k+1]*search;float zz=z+dot(dz,o);if(count<3&&iTileDepth(rect,p.xy+o,zz)<.5){blocker+=iSearchDepth(rect,p.xy+o,zz)-dot(dz,o);count++;}}
 if(count==0)return aa;
 float separation=max(0.,(z-blocker/float(count))/zScale);vec2 radius=max(vec2(tx),separation*sunR*unit);
 // Subpixel contact: preserve original slope-compensated PCF rather than fake gap.
 if(max(radius.x,radius.y)<=tx*1.02)return aa;
 float vis=0.;for(int k=0;k<8;k++){vec2 o=iDisk[k]*radius;vis+=iTileDepth(rect,p.xy+o,z+dot(dz,o));}
 return vis*.125;
}

float importedVisibility(vec3 wp,vec3 n){
 vec4 q=vec4(wp+n*.006,1.);
 vec3 p=(iLM*q).xyz*.5+.5,f=(iFarLM*q).xyz*.5+.5;
 vec3 px=dFdx(p),py=dFdy(p),fx=dFdx(f),fy=dFdy(f);
 float nearVal=iClipValid(p),farVal=iClipValid(f);
 float edge=min(min(p.x,p.y),min(1.-p.x,1.-p.y));
 float choose=nearVal*smoothstep(.012,.050,edge),nearSun=1.,farSun=1.;
 if(choose>.001){
  nearSun=iSoftPCF(p,px,py,iNearRect,iTexel.x,iLM);
  if(iHasThin!=0&&nearSun>.001){float pass=0.;for(int j=0;j<4;j++)pass+=iTileDepth(iThinRects[j],p.xy,p.z-.00032);nearSun*=pass*.25;}
 }
 if(choose<.999&&farVal>.5)farSun=iSoftPCF(f,fx,fy,iFarRect,iTexel.y,iFarLM);
 return mix(farSun,nearSun,choose);
}`;
export function shadowAtlasLayout(max){
 if(max>=3072)return {width:2048,height:3072,near:[0,0,2048,2048],far:[0,2048,1024,1024],thin:[[1024,2048,512,512],[1536,2048,512,512],[1024,2560,512,512],[1536,2560,512,512]]};
 if(max>=2048)return {width:2048,height:2048,near:[0,0,1536,1536],far:[1536,0,512,512],thin:[[1536,512,512,512],[1536,1024,512,512],[0,1536,512,512],[512,1536,512,512]]};
 throw Error('Unexpected WebGL2 maximum shadow texture size');
}
export const PLAYABLE_SHADOW_RECEIVERS=[[-31,-1,-84],[78,14,46]];
