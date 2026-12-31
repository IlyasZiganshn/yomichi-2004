// Tiny analytic unit proof for the real native emitter estimator. Not a scene
// render or visual acceptance. Known triangle irradiance and actual sheet T.
#define main yomichi_transport_cli
#include "../../../native/transport.cpp"
#undef main
#include "mixed_bsdf.inc"
static MRMat material(int code,V em={},float tau=0){
 MRMat m{};m.alpha=code;m.ds=code==4;m.old=-1;m.ior=1.5f;m.rough=.1f;m.reserved=tau;m.base[3]=1;m.em[0]=em.x;m.em[1]=em.y;m.em[2]=em.z;
 for(auto&r:m.maps){r.ix=-1;r.uv=0;}return m;
}
static void triAdd(Scene&w,V a,V b,V c,int mi){
 Tri t;t.a=a;t.e=b-a;t.f=c-a;t.n=norm(cross(t.e,t.f));t.c=(a+b+c)*(1.f/3);t.box.add(a);t.box.add(b);t.box.add(c);t.valid=true;
 MRFace f{};f.mi=mi;for(auto&v:f.normal){v[0]=int8_t(std::round(t.n.x*127));v[1]=int8_t(std::round(t.n.y*127));v[2]=int8_t(std::round(t.n.z*127));}
 w.ord.push_back(int(w.tri.size()));w.tri.push_back(t);w.faces.push_back(f);
}
static void scene(Scene&w,bool glass){
 w.sky.w=96;w.sky.h=48;w.sky.lut.assign(96*48,V{});for(int i=0;i<256;i++)w.lut[i]=linear(i/255.f);
 w.mats.push_back(material(0,{2,3,4}));triAdd(w,{-.5f,2,-.5f},{.5f,2,-.5f},{-.5f,2,.5f},0);
 if(glass){w.mats.push_back(material(4,{},.207096041246154f));triAdd(w,{-3,1,-3},{3,1,-3},{-3,1,3},1);triAdd(w,{3,1,-3},{3,1,3},{-3,1,3},1);}
 w.build(0,int(w.tri.size()));w.buildEmitters();if(w.emitters.size()!=1)throw std::runtime_error("wrong actual emitter count");
}
int main(){
 try{
  sunOverPi={};radianceScale=1;constexpr int N=65536,Q=262144;V P{},up{0,1,0};Basis B(up);
  for(bool glass:{false,true}){
   Scene w;scene(w,glass);double expected=0;
   for(int k=0;k<Q;k++){float s=std::sqrt((k+.5f)/Q),v=ri(k),x=-.5f+s*(1-v),z=-.5f+s*v;double r2=4+x*x+z*z,c=2/std::sqrt(r2),T=glass?thinRT(float(c),1.5f,.207096041246154f).T:1;expected+=.5*4/(PI*r2*r2)*T/Q;}
   V sum{};
   for(uint32_t k=0;k<N;k++){
    Sampler a{hash32(k+7127)},b{hash32(k+17173)},d{hash32(k+7933)};
    V ray=B.dir(d.next(),d.next());sum=sum+w.incidentSample(P,up,up,ray,a,b,-1);
   }
   V measured=sum*(1.f/N);V target{float(2*expected),float(3*expected),float(4*expected)};
   double err=std::max({std::abs(measured.x/target.x-1),std::abs(measured.y/target.y-1),std::abs(measured.z/target.z-1)});
   if(err>.025)throw std::runtime_error("emitter MIS unit integral mismatch");
   std::cout<<(glass?"actual clear sheet":"unoccluded real triangle")<<" numerical E/pi "<<target.x<<' '<<target.y<<' '<<target.z<<" measured "<<measured.x<<' '<<measured.y<<' '<<measured.z<<" maxRelativeError "<<err<<" samples "<<N<<'\n';
  }return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}
}
