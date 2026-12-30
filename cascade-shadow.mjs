// Two static solar receiver cascades in *one* compare-depth atlas.
// Near map fits the entire walkable district + old Aki/court, not horizon bounds.
// Four alpha-transmission depth bands share the near projection. Far silhouettes
// retain their own independent whole-world map. No map recapture while walking.
export const cascadeShadowGLSL=`
uniform highp sampler2DShadow iShadow;
uniform mat4 iLM,iFarLM;
uniform vec4 iNearRect,iFarRect,iThinRects[4];
uniform vec2 iTexel;
uniform int iHasThin;
float iTileDepth(vec4 rect,vec2 u,float z){
 vec2 size=vec2(textureSize(iShadow,0)),inset=.53/(rect.zw*size);
 return texture(iShadow,vec3(rect.xy+clamp(u,inset,1.-inset)*rect.zw,z));
}
float iClipValid(vec3 p){return step(0.,min(min(p.x,p.y),p.z))*step(max(max(p.x,p.y),p.z),1.);}
float iPCF(vec3 p,vec3 gx,vec3 gy,vec4 rect,float tx){
 float det=gx.x*gy.y-gy.x*gx.y;
 vec2 dz=abs(det)>1e-12?vec2(gx.z*gy.y-gy.z*gx.y,gx.x*gy.z-gy.x*gx.z)/det:vec2(0.);
 dz=clamp(dz,vec2(-5.),vec2(5.));vec2 dx=vec2(tx,0.),dy=dx.yx;
 vec2 o0=-.8*dx-.32*dy,o1=.32*dx-.8*dy,o2=.8*dx+.32*dy,o3=-.32*dx+.8*dy;
 float z=p.z-.000025;
 return .25*(iTileDepth(rect,p.xy+o0,z+dot(dz,o0))+iTileDepth(rect,p.xy+o1,z+dot(dz,o1))+iTileDepth(rect,p.xy+o2,z+dot(dz,o2))+iTileDepth(rect,p.xy+o3,z+dot(dz,o3)));
}
float importedVisibility(vec3 wp,vec3 n){
 vec4 q=vec4(wp+n*.006,1.);
 vec3 p=(iLM*q).xyz*.5+.5,f=(iFarLM*q).xyz*.5+.5;
 vec3 px=dFdx(p),py=dFdy(p),fx=dFdx(f),fy=dFdy(f);
 float nearVal=iClipValid(p),farVal=iClipValid(f);
 float edge=min(min(p.x,p.y),min(1.-p.x,1.-p.y));
 float choose=nearVal*smoothstep(.012,.050,edge),nearSun=1.,farSun=1.;
 if(choose>.001){
  nearSun=iPCF(p,px,py,iNearRect,iTexel.x);
  if(iHasThin!=0&&nearSun>.001){float pass=0.;for(int j=0;j<4;j++)pass+=iTileDepth(iThinRects[j],p.xy,p.z-.00032);nearSun*=pass*.25;}
 }
 if(choose<.999&&farVal>.5)farSun=iPCF(f,fx,fy,iFarRect,iTexel.y);
 return mix(farSun,nearSun,choose);
}`;
export function shadowAtlasLayout(max){
 if(max>=3072)return {width:2048,height:3072,near:[0,0,2048,2048],far:[0,2048,1024,1024],thin:[[1024,2048,512,512],[1536,2048,512,512],[1024,2560,512,512],[1536,2560,512,512]]};
 if(max>=2048)return {width:2048,height:2048,near:[0,0,1536,1536],far:[1536,0,512,512],thin:[[1536,512,512,512],[1536,1024,512,512],[0,1536,512,512],[512,1536,512,512]]};
 throw Error('Unexpected WebGL2 maximum shadow texture size');
}
export const PLAYABLE_SHADOW_RECEIVERS=[[-31,-1,-84],[78,14,46]];
