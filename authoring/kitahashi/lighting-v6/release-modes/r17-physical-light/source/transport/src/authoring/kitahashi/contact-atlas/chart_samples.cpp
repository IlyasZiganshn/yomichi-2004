// Actual world chart texel receivers, independent off-grid holdouts, and
// physical observer visibility. One authoritative mixed BVH and material table.
#define main yomichi_transport_cli
#include "../../../native/transport.cpp"
#undef main
#include "../native/mixed_bsdf.inc"
struct Job{V p,ng,ns;uint32_t face;};struct VisJob{V eye,p;uint32_t face;};
static_assert(sizeof(Job)==40&&sizeof(VisJob)==28);
template<class T>vector<T> readJobs(const string&p,size_t max){
 std::ifstream f(p,std::ios::binary|std::ios::ate);if(!f||f.tellg()<=0||size_t(f.tellg())%sizeof(T)||size_t(f.tellg())/sizeof(T)>max)throw std::runtime_error("invalid chart job wire/budget");
 vector<T> a(size_t(f.tellg())/sizeof(T));f.seekg(0);if(!f.read((char*)a.data(),a.size()*sizeof(T)))throw std::runtime_error("truncated chart jobs");return a;
}
bool finiteV(V p){return std::isfinite(p.x)&&std::isfinite(p.y)&&std::isfinite(p.z);}
void verifyPosition(const Scene&w,uint32_t id,V p){
 if(id>=w.tri.size()||!finiteV(p))throw std::runtime_error("chart face address/position invalid");
 const auto&t=w.tri[id];const auto&m=w.mats[w.faces[id].mi];
 if(!t.valid||m.alpha!=0||m.unlit)throw std::runtime_error("chart receiver not actual opaque lit source triangle");
 V q=p-t.a;
 if(std::abs(dot(q,t.n))>.0007f)throw std::runtime_error("chart receiver not on authoritative metric plane");
 // Use robust double cross-product form near long/thin but valid triangles.
 V g=cross(t.e,t.f);double dd=dot(g,g);if(dd<=1e-20)throw std::runtime_error("degenerate chart source triangle");double u=dot(cross(q,t.f),g)/dd,v=dot(cross(t.e,q),g)/dd;
 if(u<-.008||v<-.008||u+v>1.008)throw std::runtime_error("chart receiver outside authoritative triangle");
}
int main(int argc,char**argv){try{
 if(argc!=8&&argc!=9)throw std::runtime_error("chart_samples <ray|visibility> BAKE JOBS OUTPUT SPP THREADS SALT");
 const string mode=argv[1],dir=argv[2];int spp=number(argv[5],64,1024),threads=number(argv[6],1,16);uint32_t salt=uint32_t(std::stoul(argv[7]));
 Scene w;w.setup(dir+"/mixed.f32",dir,dir+"/capture-sky.bin");
 if(argc==9){std::ifstream f(argv[8]);if(!f)throw std::runtime_error("missing exact moving face IDs");int i;while(f>>i){if(i<0||i>=int(w.tri.size()))throw std::runtime_error("invalid moving face");if(lum(from(w.mats[w.faces[i].mi].em))>0)throw std::runtime_error("moving exclusion unexpectedly emitter");w.tri[i].valid=false;auto it=std::find(w.ord.begin(),w.ord.end(),i);if(it!=w.ord.end())*it=-1;}w.ord.erase(std::remove(w.ord.begin(),w.ord.end(),-1),w.ord.end());w.nodes.clear();w.build(0,w.ord.size());}
 std::ofstream out(argv[4],std::ios::binary);if(!out)throw std::runtime_error("chart output unavailable");
 if(mode=="visibility"){
  auto jobs=readJobs<VisJob>(argv[3],200000);for(auto&j:jobs){verifyPosition(w,j.face,j.p);if(!finiteV(j.eye))throw std::runtime_error("invalid observer");}
  vector<uint8_t> a(jobs.size(),0);parallel(jobs.size(),threads,[&](size_t i){
   const auto&j=jobs[i];V p=j.eye,d=j.p-p;float total=std::sqrt(dot(d,d));if(total<.05f)return;d=d*(1.f/total);
   float traveled=0,tr=1;int skip=-1;
   for(int k=0;k<32;k++){
    auto h=w.visible(p,d,skip);if(h.id<0||tr<.10f)return;
    float at=traveled+h.t;const auto&t=w.tri[h.id];const auto&m=w.mats[w.faces[h.id].mi];
    if(h.id==int(j.face)&&std::abs(at-total)<.008f){a[i]=1;return;}
    if(at>=total-.002f)return;
    if(m.alpha==3)tr*=sheetT(1,dot(t.n,d));else if(m.alpha==4)tr*=thinRT(dot(t.n,d),m.ior,m.reserved).T;else if(m.alpha==5||m.alpha==6)tr*=sourceClearRT(m.alpha,dot(t.n,d),m.ior,m.reserved).T;else if(m.alpha==2)tr*=1-w.alpha(h);else return;
    p=p+d*(h.t+bias);traveled=at+bias;skip=h.id;
   }
  });if(!out.write((char*)a.data(),a.size()))throw std::runtime_error("visibility write failed");
  std::cout<<"Actual chart visibility "<<std::count(a.begin(),a.end(),uint8_t(1))<<"/"<<a.size()<<" sightlines\n";return 0;
 }
 if(mode!="ray")throw std::runtime_error("unknown chart mode");
 auto jobs=readJobs<Job>(argv[3],500000);
 for(const auto&j:jobs){verifyPosition(w,j.face,j.p);const auto&t=w.tri[j.face];const auto&m=w.mats[w.faces[j.face].mi];
  float side=dot(j.ng,t.n);if(!finiteV(j.ng)||!finiteV(j.ns)||std::abs(dot(j.ng,j.ng)-1)>.001f||std::abs(dot(j.ns,j.ns)-1)>.001f||std::abs(side)<.999f||(!m.ds&&side<0)||dot(j.ng,j.ns)<.995f)throw std::runtime_error("chart hemisphere differs from real source geometry");}
 vector<Rgba> a(jobs.size());float rotationA=rnd(salt+0x1725u),rotationB=rnd(salt+0xeab9u);
 parallel(jobs.size(),threads,[&](size_t i){
  const auto&j=jobs[i];V result{},origin=j.p+j.ng*.0015f;Basis basis(j.ns);
  for(int k=0;k<spp;k++){
   Sampler rng{hash32(salt^hash32(uint32_t(k)+0x9e3779b9u))};V d=basis.dir(fract((k+.5f)/spp+rotationA),fract(ri(k)+rotationB));
   Sampler lightRng{hash32(salt^hash32(uint32_t(k)+0x6d2b79f5u))};result=result+w.incidentSample(j.p,j.ng,j.ns,d,rng,lightRng,int(j.face),.0015f);
  }
  a[i]={result*(1.f/spp),1.f};
 });
 for(auto r:a)if(!finiteV(r.rgb)||std::min({r.rgb.x,r.rgb.y,r.rgb.z})<0||std::max({r.rgb.x,r.rgb.y,r.rgb.z})>=65504)throw std::runtime_error("nonrepresentable physical chart irradiance");
 if(!out.write((char*)a.data(),a.size()*sizeof(Rgba)))throw std::runtime_error("chart ray output failed");
 std::cout<<"Actual chart hemisphere E/pi "<<jobs.size()<<" × "<<spp<<" paths, 4 surface bounces, independent salt="<<salt<<"\n";return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
