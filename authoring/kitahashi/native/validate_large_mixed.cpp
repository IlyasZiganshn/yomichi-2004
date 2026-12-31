// Deterministic capacity proof; synthetic oracle tests BVH mechanics only,
// never evidence of final scene visual quality. Run exclusively after GO.
#define main yomichi_transport_cli
#include "../../../native/transport.cpp"
#undef main
#include "mixed_bsdf.inc"
int main(int argc,char**argv){try{
 if(argc!=3)throw std::runtime_error("usage: N EMPTY_EXISTING_DIRECTORY");
 const size_t n=std::stoull(argv[1]);if(n!=3000000&&n!=3500000)throw std::runtime_error("test count");
 const string p=argv[2],s=p+"/mixed.f32",sky=p+"/capture-sky.bin";
 {std::ofstream f(s,std::ios::binary),h(p+"/face-info.bin",std::ios::binary);if(!f||!h)throw std::runtime_error("output not writable");
 for(size_t i=0;i<n;i++){const float x=i%2048,z=i/2048;V v[4]={{x+.125f,0,z+.125f},{x+.125f,0,z+.875f},{x+.875f,0,z+.125f},{.5f,.5f,.5f}};f.write((char*)v,sizeof v);}
 vector<MRFace> b(4096);for(size_t i=0;i<n;i+=b.size())h.write((char*)b.data(),std::min(b.size(),n-i)*sizeof(MRFace));if(!f||!h)throw std::runtime_error("short source write");}
 {std::ofstream f(p+"/optical-materials.bin",std::ios::binary);uint32_t hdr[4]={0x324d484b,1,0,uint32_t(n)};MRMat m{};m.ds=1;m.old=-1;m.ior=1.5;m.rough=.7;for(float& c:m.base)c=1;for(auto&r:m.maps){r.ix=-1;r.uv=0;}f.write((char*)hdr,16);f.write((char*)&m,sizeof m);}
 {std::ofstream f(sky,std::ios::binary);uint32_t hdr[3]={0x31594b53,96,48};vector<V> v(96*48,V{.1f,.1f,.1f});f.write((char*)hdr,12);f.write((char*)v.data(),v.size()*sizeof(V));}
 auto t=std::chrono::steady_clock::now();Scene w;w.setup(s,p,sky);
 if(w.tri.size()!=n||w.ord.size()!=n||w.faces.size()!=n)throw std::runtime_error("dropped geometry");
 const size_t nodes=n==3000000?1048575:1757119;if(w.nodes.size()!=nodes)throw std::runtime_error("wrong balanced BVH shape");
 vector<uint8_t> seen(n);for(int id:w.ord){if(id<0||size_t(id)>=n||seen[id]++)throw std::runtime_error("ordinal not permutation");}
 for(uint32_t k=0;k<32768;k++){size_t id=uint64_t(hash32(k+1234))%n;float x=id%2048,z=id/2048;auto hit=w.intersect({x+.25f,2,z+.25f},{0,-1,0});if(hit.id!=int(id)||std::abs(hit.t-2)>1e-5f)throw std::runtime_error("incorrect closest hit");if(w.intersect({x+.94f,2,z+.94f},{0,-1,0}).id>=0)throw std::runtime_error("incorrect gap miss");}
 bool limited=false;try{World old;old.load(s,"-",sky);}catch(const std::runtime_error& e){limited=string(e.what()).find("triangle allocation limit")!=string::npos;}
 if(!limited)throw std::runtime_error("historical guard bypassed");
 std::cout<<"PASS n="<<n<<" Tri="<<sizeof(Tri)<<" Node="<<sizeof(Node)<<" nodes="<<nodes<<" hits=32768 misses=32768 build+test_s="<<std::chrono::duration<double>(std::chrono::steady_clock::now()-t).count()<<'\n';return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}}
