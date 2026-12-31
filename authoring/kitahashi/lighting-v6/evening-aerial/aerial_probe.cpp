// Independent actual mixed-BVH camera and solar visibility witnesses.
// Uses the existing mode source and exact authored already-baked scene.
#define main yomichi_transport_cli
#include "transport.cpp"
#undef main
#include "mixed_bsdf.inc"
struct J{V eye,ray;};static_assert(sizeof(J)==24);
struct R{int hit,material,first,firstMaterial,skipped;float distance;V sky0;float center3[3],center48[48],disk48[48];};static_assert(sizeof(R)==432);
int main(int argc,char**argv){try{
 if(argc!=4)throw std::runtime_error("usage: aerial_probe CAP JOBS OUTPUT");string cap=argv[1];
 Scene w;w.setup(cap+"/mixed.f32",cap,cap+"/capture-sky.bin");
 std::ifstream f(argv[2],std::ios::binary|std::ios::ate);if(!f||f.tellg()<=0||size_t(f.tellg())%sizeof(J)||size_t(f.tellg())>1000*sizeof(J))throw std::runtime_error("invalid witness jobs");
 vector<J>a(size_t(f.tellg())/sizeof(J));f.seekg(0);f.read((char*)a.data(),a.size()*sizeof(J));vector<R> out(a.size());
 vector<V> dirs(16);for(size_t i=0;i<dirs.size();i++)dirs[i]=w.sb.dir((i+.5f)/dirs.size(),fract(ri(i)+.6927f),std::tan(discRadius));
 for(size_t i=0;i<a.size();i++){
  const auto&j=a[i];auto&r=out[i];r={};r.hit=r.material=r.first=r.firstMaterial=-1;
  V d=norm(j.ray),p=j.eye;int skip=-1;V cl=d;cl.y=std::max(0.f,cl.y);r.sky0=w.sky.at(cl);
  float dist=0;
  for(int k=0;k<36;k++){
   auto h=w.visible(p,d,skip);if(h.id<0)break;auto&m=w.mats[w.faces[h.id].mi];dist+=h.t;
   if(k==0){r.first=h.id;r.firstMaterial=w.faces[h.id].mi;}
   if(m.alpha==2||m.alpha==3||m.alpha==4){p=p+d*(h.t+bias);dist+=bias;skip=h.id;r.skipped++;continue;}
   r.hit=h.id;r.material=w.faces[h.id].mi;r.distance=dist;break;
  }
  if(r.hit<0)continue;
  for(int k=0;k<3;k++)r.center3[k]=w.direct(j.eye+d*(dist*(k+.5f)/3.f),sun,-1);
  for(int k=0;k<48;k++){
   V P=j.eye+d*(dist*(k+.5f)/48.f);r.center48[k]=w.direct(P,sun,-1);float ss=0;
   for(auto sd:dirs)ss+=w.direct(P,sd,-1);r.disk48[k]=ss/dirs.size();
  }
 }
 std::ofstream o(argv[3],std::ios::binary);if(!o.write((char*)out.data(),out.size()*sizeof(R)))throw std::runtime_error("output error");
 std::cout<<"Actual photo camera rays "<<a.size()<<"; opaque hits "<<std::count_if(out.begin(),out.end(),[](auto r){return r.hit>=0;})<<", 48-position center and 16-ray finite solar visibility.\n";return 0;
}catch(std::exception&e){std::cerr<<e.what()<<"\n";return 1;}}
