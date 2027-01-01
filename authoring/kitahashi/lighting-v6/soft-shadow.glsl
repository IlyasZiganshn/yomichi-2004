// One compare-depth sampler; estimate blocker depth in actual light-space metres.
// Sun angular radius 0.266 degrees. Search/filter ellipse uses orthographic
// projection row lengths, not ad-hoc screen pixels or a global shadow blur.
float iSearchDepth(vec4 rect,vec2 u,float receiver){
 float lo=0.,hi=clamp(receiver,0.,1.);
 // At a physical blocker, binary comparisons recover approximate first depth.
 for(int j=0;j<7;j++){float m=.5*(lo+hi);if(iTileDepth(rect,u,m)>.5)lo=m;else hi=m;}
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
