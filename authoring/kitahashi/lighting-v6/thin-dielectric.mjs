// Effective incoherent smooth slab R/T (unpolarized Fresnel + Beer).
// Source roughness remains a GGX reflection-kernel width, no claim of exact rough transmission.
export function thinRT(c,ior,tau){c=Math.min(1,Math.max(0,Math.abs(c)));let ct=Math.sqrt(1-(1-c*c)/(ior*ior)),rs=(c-ior*ct)/(c+ior*ct),rp=(ior*c-ct)/(ior*c+ct),F=.5*(rs*rs+rp*rp),A=Math.exp(-tau/ct),den=1-F*F*A*A;return den<1e-12?[1,0]:[F+(1-F)**2*F*A*A/den,(1-F)**2*A/den];}
export const dielectricGLSL=`
vec2 iThinRT(float c,float ior,float tau){
 c=clamp(abs(c),0.,1.);float ct=sqrt(max(0.,1.-(1.-c*c)/(ior*ior)));
 float rs=(c-ior*ct)/(c+ior*ct),rp=(ior*c-ct)/(ior*c+ct),f=.5*(rs*rs+rp*rp),a=exp(-tau/ct),den=1.-f*f*a*a;
 if(den<1e-10)return vec2(1.,0.);
 return vec2(f+(1.-f)*(1.-f)*f*a*a/den,(1.-f)*(1.-f)*a/den);
}
`;
