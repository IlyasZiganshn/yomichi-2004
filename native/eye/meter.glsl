// Equal scene radiance, not an artistic time-of-day filter. 15x11 positions, weighted around the eye, a robust distribution rather than one texel.
in vec2 uv;out vec4 outEV;uniform sampler2D scene;uniform sampler2D lastEV;uniform float dt;uniform int firstReading;
const float baseEV=-2.01775643; // log2(1/4.049535482169402)
const float lo=-12.,hi=5.;const int NB=68;
void main(){
 float hist[NB],mom[NB];for(int i=0;i<NB;i++){hist[i]=0.;mom[i]=0.;}float total=0.;
 for(int y=0;y<11;y++)for(int x=0;x<15;x++){vec2 q=(vec2(float(x),float(y))+.5)/vec2(15.,11.);vec2 d=(q-.5)*2.;float w=.14+.86*exp(-1.9*dot(d,d));
  float l=log2(clamp(dot(max(vec3(0.),texture(scene,q).rgb),vec3(.2126,.7152,.0722)),exp2(lo),exp2(hi)));int b=int(clamp(floor((l-lo)*4.),0.,67.));hist[b]+=w;mom[b]+=l*w;total+=w;}
 // 15..82% trimmed log-luminance: a single lamp, sun disk, crevice, or black window frame is not an exposure meter.
 float cum=0.,rw=0.,sum=0.,q92=hi,q99=hi;bool first92=true,first99=true;
 for(int b=0;b<NB;b++){float a=cum;cum+=hist[b];float v=hist[b]>0.?mom[b]/hist[b]:lo+(float(b)+.5)*.25;float w=max(0.,min(cum,total*.82)-max(a,total*.15));rw+=w;sum+=v*w;
  if(cum>=total*.92&&first92){q92=v;first92=false;}if(cum>=total*.99&&first99){q99=v;first99=false;}}
 float meanLog=sum/max(.0001,rw),ideal=log2(.18)-meanLog;
 // With adaptation the same dark room stays darker than an outdoor street, by ~1 EV for a 5 EV change.
 float wanted=baseEV+.82*(ideal-baseEV);
 // Protect bright areas (shoulder already active) and reserve space for small normal daylight window highlights. Do not balance to one sun pixel.
 wanted=min(wanted,min(log2(2.45)-q92,log2(9.)-q99));float target=clamp(wanted,baseEV-1.25,baseEV+4.5);
 vec2 b=texture(lastEV,vec2(.5)).rg;float prev=(b.x+b.y/255.)*11.-5.;float delta=target-prev;
 // Fast re-entry to daylight, slower pupil expansion in shade. Seconds are wall time spent playing, NOT physics time or frame count.
 float tau=delta<0.?.32:1.12;float speed=1.-exp(-clamp(dt,0.,4.)/tau);float current=firstReading!=0?target:abs(delta)<.026?prev:prev+delta*speed;
 float t=clamp((current+5.)/11.,0.,1.);float top=floor(t*255.)/255.;outEV=vec4(top,(t-top)*255.,clamp((target+5.)/11.,0.,1.),clamp((meanLog-lo)/(hi-lo),0.,1.));
}
