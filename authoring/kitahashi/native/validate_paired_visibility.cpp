// Exact front-side/alpha acceptance inside the BVH. No ray origin offset
// may reject the valid coincident front-side candidate after a back-face hit.
#define main yomichi_transport_cli
#include "../../../native/transport.cpp"
#undef main
#include "mixed_bsdf.inc"
#include <iostream>
#include <stdexcept>
static void ck(bool v,const char*s){if(!v)throw std::runtime_error(s);}
static void add(Scene&w,float z,bool up,int mi){
 Tri t{};V a{-1,-1,z},b{1,-1,z},c{-1,1,z};if(!up)std::swap(b,c);
 t.a=a;t.e=b-a;t.f=c-a;t.n=norm(cross(t.e,t.f));t.c=(a+b+c)*(1.f/3);t.box.add(a);t.box.add(b);t.box.add(c);t.valid=true;
 w.ord.push_back(int(w.tri.size()));w.tri.push_back(t);MRFace f{};f.mi=mi;
 for(auto&v:f.col)for(auto&x:v)x=255;w.faces.push_back(f);
}
static MRMat material(bool ds,int alpha=0,float opacity=1){
 MRMat m{};m.ds=ds;m.alpha=alpha;m.cut=.5f;m.base[3]=opacity;for(auto&b:m.maps)b.ix=-1;return m;
}
static Hit previous(const Scene&w,V p,V d){
 float distance=0;int skip=-1;for(int i=0;i<48;i++){auto h=w.intersect(p,d,skip);if(h.id<0)return h;auto&m=w.mats[w.faces[h.id].mi];if((m.ds||dot(w.tri[h.id].n,d)<0)&&(m.alpha!=1||w.alpha(h)>=m.cut)){h.t+=distance;return h;}float step=h.t+bias*.45f;p=p+d*step;distance+=step;skip=h.id;}return {};
}
int main(){try{
 int n=0,oldMiss=0;
 for(float separation:{0.f,.00001f,.00003f,.0001f,.00015f})for(bool reverse:{false,true}){
  Scene w;w.mats={material(false),material(false)};if(reverse){add(w,separation,false,1);add(w,0,true,0);}else{add(w,0,true,0);add(w,separation,false,1);}w.build(0,w.ord.size());
  for(int i=0;i<41;i++)for(int j=0;j<41-i;j++){float x=-.97f+.045f*i,y=-.97f+.045f*j;
   for(bool above:{false,true}){V p{x,y,above?1.f:-1.f},d{0,0,above?-1.f:1.f};
    Hit h=w.visible(p,d);ck(h.id>=0,"valid opposing front face missing");int expected=above?0:1;ck(w.faces[h.id].mi==expected,"wrong material side");
    ck(std::abs(h.t-(above?1.f:1.f+separation))<.000002f,"wrong intersection distance");
    ck(w.direct(p,d,-1)==0.f,"opaque paired sheet leaked sunlight");
    auto old=previous(w,p,d);if(old.id<0)oldMiss++;n++;
   }
  }
 }
 Scene m;m.mats={material(true,1,0),material(false)};add(m,0,true,0);add(m,-.00001f,true,1);m.build(0,m.ord.size());
 for(int i=0;i<41;i++)for(int j=0;j<41-i;j++){V p{-.97f+.045f*i,-.97f+.045f*j,1},d{0,0,-1};auto h=m.visible(p,d);ck(h.id==1,"alpha hole skipped valid near backing");ck(m.visible(p,d,1).id<0,"skip/alpha semantics");n++;}
 std::cout<<"{\"status\":\"PASS\",\"acceptedRays\":"<<n<<",\"previousPairedVisibilityMisses\":"<<oldMiss<<",\"nearSeparationMetres\":[0,0.00001,0.00003,0.0001,0.00015],\"coverage\":\"actual Scene BVH, both directions, both source orders, alpha-mask with 10um backing\"}\n";
 return 0;}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
