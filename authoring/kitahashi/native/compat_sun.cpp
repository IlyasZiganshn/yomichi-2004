// Static *mixed-scene* solar visibility along the immutable rail alignment.
// Only geometry which exists in the staged scene contributes; moving train is
// never baked as its own occluder. Direct RGB remains the original measured sun.
#define main yomichi_transport_cli
#include "../../../native/transport.cpp"
#undef main
#include "mixed_bsdf.inc"
int main(int argc,char**argv){try{if(argc!=5)throw std::runtime_error("compat_sun mixed-dir output spp workers");string dir=argv[1];Scene w;w.setup(dir+"/mixed.f32",dir,dir+"/capture-sky.bin");const int S=701,N=11,Y=13,K=number(argv[3],4,128),thread=number(argv[4],1,24);vector<uint8_t> values(S*N*Y);const float radius=150,cap=55*PI/180;
 parallel(values.size(),thread,[&](size_t i){int ix=i%S,in=(i/S)%N,iy=i/(S*N);float s=-175+ix*.5f,n=-1.8f+3.6f*in/(N-1),y=.139f+5.5f*iy/(Y-1),q=std::max(0.f,std::abs(s)-34.f),a=std::min(q/radius,cap),b=std::max(0.f,q-radius*cap),sign=s<0?-1:1;
  float x=q>0?sign*(34+radius*std::sin(a)+b*std::cos(a)):s,z=-29.95f+sign*(radius*(1-std::cos(a))+b*std::sin(a));V p{x-n*std::sin(a),y,z+n*std::cos(a)};float es=0;
  // Same direction set at every metric position; no moving or randomized shadow.
  for(int j=0;j<K;j++)es+=w.direct(p,w.sb.dir((j+.5f)/K,ri(j),std::tan(discRadius)),-1);
  values[i]=uint8_t(std::round(255.f*sat(es/K)));
 });uint32_t h[]={0x31565259,S,N,Y};std::ofstream o(argv[2],std::ios::binary);if(!o.write((char*)h,16)||!o.write((char*)values.data(),values.size()))throw std::runtime_error("rail atlas write failed");std::cout<<values.size()<<" train-space samples, "<<K<<" finite solar rays through retained and imported geometry.\n";return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
