#version 300 es
precision highp float;precision highp int;
// Night camera-only exposure: actual geometry coverage alpha, not a lighting tint.
// All material, Lambertian/GGX, lamp energy and astronomical sky remain scene-linear.
in vec2 uv;out vec4 outEV;uniform sampler2D scene;uniform sampler2D lastEV;uniform float dt;uniform int firstReading;uniform vec2 viewUV;
const float baseEV=16.980091203725,lo=-28.980091203725,hi=12.000000000000,skyRefEV=11.184231920505;const int NB=128;
void main(){
 float hist[NB],mom[NB];for(int i=0;i<NB;i++){hist[i]=0.;mom[i]=0.;}
 float geomWeight=0.,skyWeight=0.,skyLogSum=0.;
 for(int y=0;y<11;y++)for(int x=0;x<15;x++){
  vec2 q=(vec2(float(x),float(y))+.5)/vec2(15.,11.),d=(q-.5)*2.;float w=.14+.86*exp(-1.9*dot(d,d));
  vec4 c=texture(scene,q*viewUV);float l=log2(clamp(dot(max(vec3(0.),c.rgb),vec3(.2126,.7152,.0722)),exp2(lo),exp2(hi)));
  // MSAA or transparent surfaces contribute actual fractional coverage.
  // The sky itself is alpha=0 only in HDR atmosphere; final display alpha stays 1.
  float g=w*clamp(c.a,0.,1.),s=w-g;int k=int(clamp(floor((l-lo)*3.123467914302),0.,127.000000000000));hist[k]+=g;mom[k]+=l*g;geomWeight+=g;skyWeight+=s;
  // Meter sky background, not the tiny astronomical point sources. Allow natural
  // airglow gradient and true background brightness; stars remain unchanged in output.
  skyLogSum+=s*min(l,-baseEV+1.5);
 }
 float skyLog=skyWeight>.001?skyLogSum/skyWeight:-baseEV;
 float skyEV=clamp(min(log2(0.018000000000)-skyLog,skyRefEV+.5),-7.019908796275,22.980091203725);
 float cum=0.,rw=0.,sum=0.,q90=hi,q98=hi;bool first90=true,first98=true;
 for(int k=0;k<NB;k++){float a=cum;cum+=hist[k];float v=hist[k]>.000001?mom[k]/hist[k]:lo+(float(k)+.5)*0.320156962529;float w=max(0.,min(cum,geomWeight*.85)-max(a,geomWeight*.15));rw+=w;sum+=v*w;
  if(cum>=geomWeight*.90&&first90){q90=v;first90=false;}if(cum>=geomWeight*.98&&first98){q98=v;first98=false;}}
 float meanLog=rw>.001?sum/rw:skyLog;
 // Photographic middle gray is 18%; don't bias toward an enormous fully-dark
 // sky gain when a substantial part of the view is an actually illuminated street.
 // 90th geometry percentile preserves broad material/road highlights, 98th leaves
 // headroom for local luminaires. Tiny bulbs may still legitimately approach white.
 float geomEV=geomWeight>.001?min(min(log2(0.180000000000)-meanLog,log2(0.800000000000)-q90),log2(4.000000000000)-q98):skyEV;
 // No illuminated/exposure-free overlay: one global camera. Closed rooms remain
 // dark if their physical luminance falls below the fully dark-adapted sky reference.
 geomEV=min(geomEV,skyEV);float skyFraction=skyWeight/max(geomWeight+skyWeight,.001);float skyFocus=smoothstep(.55,.90,skyFraction);
 float target=clamp(mix(geomEV,skyEV,skyFocus),-7.019908796275,22.980091203725);
 vec2 b=texture(lastEV,vec2(.5)).rg;float prev=(b.x+b.y/255.)*30.000000000000+(-7.019908796275);float delta=target-prev;
 // Physically inspired rapid light adaptation, slower dark adaptation. Actual
 // foreground exposure crosses gradually to the global sky exposure as the eye looks up.
 float tau=delta<0.?.22:2.0;float speed=1.-exp(-clamp(dt,0.,4.)/tau);float current=firstReading!=0?target:abs(delta)<.018?prev:prev+delta*speed;
 float t=clamp((current-(-7.019908796275))/30.000000000000,0.,1.);float top=floor(t*255.)/255.;outEV=vec4(top,(t-top)*255.,clamp((target-(-7.019908796275))/30.000000000000,0.,1.),clamp((mix(meanLog,skyLog,skyFocus)-lo)/(hi-lo),0.,1.));
}
