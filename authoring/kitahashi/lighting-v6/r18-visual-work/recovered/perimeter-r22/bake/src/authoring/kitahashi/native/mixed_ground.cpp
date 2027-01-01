// Metric extended district solar receiver map. Scene geometry, materials, actual
// cutouts and transmission all use the same four-bounce bake input BVH. Only
// direct solar disk expanded to 2 additional receiver regions. No imported or
// old shadow is applied a second time on these measured receiver samples.
#define main yomichi_transport_cli
#include "../../../native/transport.cpp"
#undef main
#include "mixed_bsdf.inc"
struct SolPixel{uint8_t visibility=0,encodedY=0;};
int main(int argc,char**argv){try{if(argc!=8)throw std::runtime_error("mixed_ground bake-dir output W H solarSamples threads excludeMovingLegacyIds/-");string base=argv[1];Scene w;w.setup(base+"/mixed.f32",base,base+"/capture-sky.bin");int W=number(argv[3],8,2048),H=number(argv[4],8,4096),K=number(argv[5],4,128),threads=number(argv[6],1,24);constexpr int L=3;vector<SolPixel> out(size_t(W)*H*L);
 // Source preserves original native triangle ID even when a face is masked. A
 // known moving mechanic is removed only if its exact former IDs still exist;
 // it can continue receiving light at run time without a phantom old shadow.
 if(string(argv[7])!="-"){std::ifstream f(argv[7]);int i;while(f>>i){if(i<0||i>=int(w.tri.size()))throw std::runtime_error("invalid moving face");w.tri[i].valid=false;auto it=std::find(w.ord.begin(),w.ord.end(),i);if(it!=w.ord.end())*it=-1;}w.ord.erase(std::remove(w.ord.begin(),w.ord.end(),-1),w.ord.end());w.nodes.clear();w.build(0,w.ord.size());}
 vector<V> dir(K);for(int j=0;j<K;j++)dir[j]=w.sb.dir((j+.5f)/K,fract(ri(j)+.38467f),std::tan(discRadius));std::atomic<size_t> count{0},transmitted{0},earlyOccluder{0},outOfRange{0};
 parallel(size_t(H*L),threads,[&](size_t row){int layer=row/H,y=row%H;for(int x=0;x<W;x++){float u=(x+.5f)/W,v=(y+.5f)/H;float X=layer==2?-46+v*61.5f:(layer==1?-23+u*38:8+v*60),Z=layer==2?14+u*46.5f:(layer==1?-74+v*39:4+u*32);V p{X,.82f,Z},down{0,-1,0};int skip=-1;
  for(int hop=0;hop<24;hop++){auto h=w.visible(p,down,skip);if(h.id<0)break;const auto& t=w.tri[h.id];const auto&m=w.mats[w.faces[h.id].mi];V q=p+down*h.t;
   if(q.y<-.30f||q.y>.8005f){outOfRange.fetch_add(1,std::memory_order_relaxed);break;}
   if(m.alpha==3||m.alpha==4||m.alpha==2){p=q+down*bias;skip=h.id;continue;}
   V n=t.n; // upward-facing renderer surface or explicitly double-sided sheet
   if(n.y<0&&m.ds)n=n*(-1);
   if(n.y<=.79){earlyOccluder.fetch_add(1,std::memory_order_relaxed);break;}
   float v=0;for(const auto&d:dir)v+=w.direct(q+n*.005f,d,h.id);float a=sat(v/K),code=sat((q.y+.30f)/1.10f);
   out[row*W+x]={uint8_t(std::round(a*255)),uint8_t(1+std::clamp(int(std::round(code*254)),0,254))};count.fetch_add(1,std::memory_order_relaxed);if(out[row*W+x].visibility>0&&out[row*W+x].visibility<255)transmitted.fetch_add(1,std::memory_order_relaxed);break;
  }
 }});uint32_t hdr[]={0x314d5359,uint32_t(W),uint32_t(H),L};std::ofstream o(argv[2],std::ios::binary);if(!o.write((char*)hdr,sizeof(hdr))||!o.write((char*)out.data(),out.size()*sizeof(SolPixel)))throw std::runtime_error("write failed");std::cout<<"{\"validReceivers\":"<<count<<",\"partialTransmission\":"<<transmitted<<",\"nonHorizontalRejected\":"<<earlyOccluder<<",\"outsideYRejected\":"<<outOfRange<<",\"solarRays\":"<<count*K<<"}\n";return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
