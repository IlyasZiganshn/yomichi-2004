// Static imported near-surface incident radiance for the next (v4) branch.
// The authoritative mixed BVH supplies all geometry and actual material maps.
// We integrate a cosine hemisphere around the actual world normal. No direct
// receiver sunlight or baked AO factor is mixed into this indirect quantity.
#define main yomichi_transport_cli
#include "../../../native/transport.cpp"
#undef main
#include "mixed_bsdf.inc"
struct Site {V position,normal;};static_assert(sizeof(Site)==24);
int main(int argc,char**argv){try{if(argc!=6)throw std::runtime_error("surface_receivers mixed-dir jobs.bin field.raw samples workers");string dir=argv[1];Scene w;w.setup(dir+"/mixed.f32",dir,dir+"/capture-sky.bin");std::ifstream f(argv[2],std::ios::binary|std::ios::ate);if(!f||f.tellg()<=0||int64_t(f.tellg())%sizeof(Site))throw std::runtime_error("bad world receiver list");size_t count=size_t(f.tellg())/sizeof(Site);if(count>2000000)throw std::runtime_error("receiver budget exceeded");vector<Site> sites(count);f.seekg(0);f.read((char*)sites.data(),count*sizeof(Site));for(auto&s:sites){for(int i=0;i<3;i++)if(!std::isfinite(s.position[i])||!std::isfinite(s.normal[i]))throw std::runtime_error("nonfinite receiver");if(dot(s.normal,s.normal)<.99||dot(s.normal,s.normal)>1.01)throw std::runtime_error("nonunit world normal");}int K=number(argv[4],8,512),T=number(argv[5],1,24);vector<Rgba> out(count);
 // Common low-discrepancy samples: identical orientation/location cannot acquire
 // an independent random field on either side of a UV or material chart seam.
 parallel(count,T,[&](size_t i){auto&s=sites[i];V n=s.normal,L{};Basis B(n);V origin=s.position+n*.0015f;
  for(int j=0;j<K;j++){Sampler rng{hash32(uint32_t(j)*0x9e3779b9u+7127u)};V d=B.dir((j+.5f)/K,fract(ri(j)+.17163f));L=L+w.trace(origin,d,rng,4);}
  out[i]={L*(1.f/K),1.f};
 });std::ofstream o(argv[3],std::ios::binary);if(!o.write((char*)out.data(),out.size()*sizeof(Rgba)))throw std::runtime_error("surface field write failed");std::cout<<"Integrated "<<count<<" unique world position+normal receiver sides × "<<K<<" paths, four-bounce indirect E/pi.\n";return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
