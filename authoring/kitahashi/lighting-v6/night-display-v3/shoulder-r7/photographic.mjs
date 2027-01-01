// Scene-linear normalized radiance to photographic display. No white-balance LUT, bloom or tint.
// The cosine integral of the measured angular sky and the sun are evaluated by calibration.py.
export const daylightGain=1/4.049535482169402;
export const transferGLSL=`vec3 yPhotographic(vec3 c){
 c=max(c,vec3(0.));float y=dot(c,vec3(.2126,.7152,.0722));float k=.48;
 float s=max(y-k,0.);float Y=y<=k?y:k+(1.-k)*(1.-pow(1.+s/(0.25000000*(1.-k)),-0.25000000));vec3 rgb=c*(Y/max(y,1e-8));
 // Compress only out-of-gamut chroma toward equal-luminance white; don't color-channel clip the highlights.
 float mx=max(rgb.r,max(rgb.g,rgb.b));if(mx>1.)rgb=mix(vec3(Y),rgb,clamp((1.-Y)/max(.00001,mx-Y),0.,1.));
 return mix(12.92*rgb,1.055*pow(max(rgb,vec3(0.)),vec3(1./2.4))-.055,step(vec3(.0031308),rgb));
}`;
