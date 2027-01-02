// Clean-room reference for the replacement material/lighting ABI.
// All RGB values scene-linear. Irradiance is integrated over solid angle (not
// irradiance/pi); BRDF is sr^-1. Direct sunlight never appears in indirect maps.
export const PI=Math.PI;
// Original C++ bake and solar profiles store E/pi. Convert once at an explicit ABI boundary.
export function legacyEOverPiToIrradiance(rgb){
  if(!Array.isArray(rgb)||rgb.length!==3||!rgb.every(x=>Number.isFinite(x)&&x>=0))throw Error('Invalid legacy irradiance');
  return rgb.map(x=>x*PI);
}
const clamp=(x,lo=0,hi=1)=>Math.min(hi,Math.max(lo,x));
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
const norm=a=>{const l=Math.hypot(...a);if(l<1e-12)return null;return a.map(x=>x/l)};
const mix=(a,b,t)=>a+(b-a)*t;
export const fresnelSchlick=(f0,vh)=>f0.map(x=>x+(1-x)*(1-clamp(vh))**5);
export function brdf(baseColor,metallic,roughness,normal,view,light,dielectricF0=.04){
  const N=norm(normal),V=norm(view),L=norm(light);if(!N||!V||!L)throw Error('Zero-length lighting direction');
  const nv=dot(N,V),nl=dot(N,L);if(nv<=0||nl<=0)return [0,0,0];
  const H=norm(V.map((x,i)=>x+L[i]));if(!H)return [0,0,0];
  const nh=clamp(dot(N,H)),vh=clamp(dot(V,H)),m=clamp(metallic),r=clamp(roughness,.045,1),a=r*r,a2=a*a;
  const D=a2/(PI*(1+(a2-1)*nh*nh)**2);
  const visibility=.5/Math.max(1e-10,nl*Math.sqrt(nv*nv*(1-a2)+a2)+nv*Math.sqrt(nl*nl*(1-a2)+a2));
  const F=fresnelSchlick(baseColor.map(x=>mix(clamp(dielectricF0),clamp(x),m)),vh);
  return F.map((f,i)=>(1-f)*(1-m)*clamp(baseColor[i])/PI+D*visibility*f);
}
export function directRadiance(material,N,V,L,irradiance,visibility){
  const cosine=Math.max(0,dot(norm(N),norm(L))), f=brdf(material.baseColor,material.metallic,material.roughness,N,V,L,material.f0);
  return f.map((x,i)=>x*irradiance[i]*cosine*clamp(visibility));
}
export function indirectRadiance({baseColor,metallic=0,f0=.04,diffuseProbe,diffuseMeasured,measuredCoverage,materialAO,specularRadiance,specularVisibility=1}){
  const c=clamp(measuredCoverage),ao=clamp(materialAO),metal=clamp(metallic);
  // Measured irradiance already includes contact occlusion; probe AO must not
  // attenuate it a second time. Specular input must be BRDF-integrated radiance.
  return baseColor.map((albedo,i)=>{
    const diffuse=mix(diffuseProbe[i]*ao,diffuseMeasured[i],c);
    const fd=(1-mix(clamp(f0),clamp(albedo),metal))*(1-metal)*clamp(albedo)/PI;
    return fd*diffuse+specularRadiance[i]*clamp(specularVisibility);
  });
}
export function dielectricSlab(cosTheta,ior=1.5,opticalDepth=0){
  // Air -> dielectric -> air, incoherent internal bounces, Beer-Lambert
  // optical depth perpendicular to the slab. Not for closed solid geometry.
  const ci=clamp(Math.abs(cosTheta)),eta=Math.max(1.00001,ior);
  const ct=Math.sqrt(Math.max(0,1-(1-ci*ci)/(eta*eta)));
  const rs=(ci-eta*ct)/(ci+eta*ct),rp=(eta*ci-ct)/(eta*ci+ct),f=.5*(rs*rs+rp*rp);
  if(f>=1-1e-12)return {reflection:1,transmission:0,absorption:0};
  const t=Math.exp(-Math.max(0,opticalDepth)/Math.max(ct,1e-10));
  const den=1-f*f*t*t;
  const reflection=f+(1-f)*(1-f)*f*t*t/den;
  const transmission=(1-f)*(1-f)*t/den;
  return {reflection,transmission,absorption:Math.max(0,1-reflection-transmission)};
}
