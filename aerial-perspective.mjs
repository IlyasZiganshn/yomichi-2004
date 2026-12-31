// Local air transport for the same clear single-scattering atmosphere as
// sky_profiles.py. Coefficients are its actual km^-1 values converted to m^-1.
// Do not mix the already-integrated infinite-distance sky into finite segments.
export const aerialPerspectiveGLSL=`
float yAirStaticSun(vec3 P,highp sampler2DShadow legacy,mat4 legacyLM){
 vec3 q=(legacyLM*vec4(P,1.)).xyz*.5+.5;
 float a=iClipValid(q)>.5?texture(legacy,vec3(q.xy,q.z-.000015)):1.;
 vec3 p=(iLM*vec4(P,1.)).xyz*.5+.5,f=(iFarLM*vec4(P,1.)).xyz*.5+.5;
 float edge=min(min(p.x,p.y),min(1.-p.x,1.-p.y));
 float useNear=iClipValid(p)*smoothstep(.012,.050,edge),nearSun=1.,farSun=1.;
 // Use actual unchanged solar depth maps; volume points have no surface
 // normal offset or slope correction. Texture compare's small support
 // reconstructs the local solar visibility, including existing thin bands.
 if(useNear>.001){
  nearSun=iTileDepth(iNearRect,p.xy,p.z-.000015);
  if(iHasThin!=0&&nearSun>.001){
   float t=0.;for(int j=0;j<4;j++)t+=iTileDepth(iThinRects[j],p.xy,p.z-.000015);
   nearSun*=t*.25;
  }
 }
 if(useNear<.999&&iClipValid(f)>.5)farSun=iTileDepth(iFarRect,f.xy,f.z-.000015);
 return a*mix(farSun,nearSun,useNear);
}
vec3 yLocalAir(vec3 surface,vec3 P,vec3 camera,vec3 sunDirection,vec3 sunEoverPi,highp sampler2DShadow legacy,mat4 legacyLM){
 vec3 v=P-camera;float d=length(v);
 if(d<.01)return surface;
 vec3 ray=v/d;
 // Ground-relative scene height; the source sky uses its sea-level +2m
 // observer and the same 8km molecular and 1.2km aerosol scale heights.
 float altitude=max(0.,.0005*(camera.y+P.y));
 float rhoR=exp(-altitude/8.),rhoM=exp(-altitude/1.2);
 vec3 betaR=vec3(.005802,.013558,.0331)*(.001*rhoR);
 vec3 betaMSca=vec3(.003996)*(.001*rhoM);
 vec3 beta=betaR+vec3(.00444)*(.001*rhoM);
 // Cosine convention matches the source atmospheric integration: ray
 // points toward the seen surface; forward solar scattering at mu=+1.
 float mu=clamp(dot(ray,sunDirection),-1.,1.);
 float phaseR=3./(16.*3.14159265359)*(1.+mu*mu);
 const float g=.8;
 float phaseM=(1.-g*g)/(4.*3.14159265359*pow(max(1e-6,1.+g*g-2.*g*mu),1.5));
 vec3 T=exp(-beta*d);
 vec3 source=3.14159265359*sunEoverPi*(betaR*phaseR+betaMSca*phaseM);
 // Three finite segment midpoint strata: integrate Beer attenuation
 // exactly over each third, with the actual static solar visibility
 // sampled on that subsegment. Unoccluded constant medium telescopes
 // exactly; no light is injected into a fully solar-occluded path.
 // No second-order diffuse volume scatter: source sky is single scatter.
 float h=d/3.;vec3 t=exp(-beta*h),weight=vec3(1.)-t;
 vec3 S=vec3(0.);
 for(int k=0;k<3;k++){
  float x=(float(k)+.5)/3.;
  float visible=yAirStaticSun(camera+v*x,legacy,legacyLM);
  S+=weight*visible;weight*=t;
 }
 return max(vec3(0.),surface*T+(source/beta)*S);
}
`;
