// Measured static solar-disk integral on two fine physical receiver grids.
// Uses the SAME legacy ground texture array, with two append-only layers.
// The range check prevents using a sample through a curb, deck, or solid floor.
export function mixedSunGLSL(atlas,declare=false){return `
${declare?'uniform highp sampler2DArray '+atlas+';':''}
vec2 yMixedSun(vec3 P,vec3 geom){
 vec2 gx=dFdx(P.xz),gy=dFdy(P.xz);
 if(textureSize(${atlas},0).z<6||P.y<-.30||geom.y<.79)return vec2(1.,0.);
 vec2 u=vec2((P.z-4.)/32.,(P.x-8.)/60.);vec2 dx=vec2(gx.y/32.,gx.x/60.),dy=vec2(gy.y/32.,gy.x/60.);int layer=4;
 if(min(u.x,u.y)<=0.||max(u.x,u.y)>=1.){u=(P.xz+vec2(23.,74.))/vec2(38.,39.);dx=gx/vec2(38.,39.);dy=gy/vec2(38.,39.);layer=5;}
 if(layer==5&&(min(u.x,u.y)<=0.||max(u.x,u.y)>=1.)&&textureSize(${atlas},0).z>=7){u=vec2((P.z-14.)/46.5,(P.x+46.)/61.5);dx=vec2(gx.y/46.5,gx.x/61.5);dy=vec2(gy.y/46.5,gy.x/61.5);layer=6;}
 if(textureSize(${atlas},0).z>=8&&(P.y>.80||min(u.x,u.y)<=0.||max(u.x,u.y)>=1.)){vec2 north=(P.xz+vec2(58.,147.))/vec2(116.,90.);if(min(north.x,north.y)>0.&&max(north.x,north.y)<1.){u=north;dx=gx/vec2(116.,90.);dy=gy/vec2(116.,90.);layer=7;}}
 if((layer!=7&&P.y>.80)||(layer==7&&P.y>9.70))return vec2(1.,0.);
 float heightScale=layer==7?10.:1.10;vec2 validHeight=layer==7?vec2(.026,.075):vec2(.013,.040);vec2 stableHeight=layer==7?vec2(.020,.052):vec2(.008,.024);
 vec2 wh=vec2(textureSize(${atlas},0).xy);
 vec2 e=min(u,1.-u)*wh;float edge=smoothstep(1.25,4.,min(e.x,e.y));if(edge<=0.)return vec2(1.,0.);
 vec2 p=u*wh-.5,F=fract(p);ivec2 at=ivec2(floor(p));float sum=0.,value=0.;
 // Four taps, each height-validated before contributing. A missing neighbor
 // attenuates confidence; it never fabricates a sun receiver at a wrong height.
 for(int k=0;k<4;k++){ivec2 ij=ivec2(k%2,k/2);vec2 tap=texelFetch(${atlas},ivec3(at+ij,layer),0).rg;
  float h=-.30+heightScale*(tap.g*255.-1.)/254.;
  vec2 B=mix(1.-F,F,vec2(ij));float weight=B.x*B.y*step(.002,tap.g)*(1.-smoothstep(validHeight.x,validHeight.y,abs(h-P.y)));
  sum+=weight;value+=tap.r*weight;}
 if(sum<.001)return vec2(1.,0.);
 float solar=value/sum,confidence=edge*smoothstep(.40,.96,sum);
 // Distant subpixel shadows use the preintegrated mips only when the entire
 // filtered footprint is consistent with the same physical receiver height.
 vec2 low=textureGrad(${atlas},vec3(u,float(layer)),dx,dy).rg;
 float h=-.30+heightScale*(low.g*255.-1.)/254.;
 float stable=step(.002,low.g)*smoothstep(.90,.999,sum)*(1.-smoothstep(stableHeight.x,stableHeight.y,abs(h-P.y)));
 solar=mix(solar,low.r,stable);
 return vec2(clamp(solar,0.,1.),confidence);
}
`;}
