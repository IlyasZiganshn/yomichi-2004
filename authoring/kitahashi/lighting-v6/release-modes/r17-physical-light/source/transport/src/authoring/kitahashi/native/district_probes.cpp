// Use Yomichi's known BVH, original calibrated sky, optical glass model and
// metric world positions, adding the full glTF2 optical material ABI.
#define main yomichi_transport_cli
#include "../../../native/transport.cpp"
#undef main
#include "mixed_bsdf.inc"
void excludeMoving(Scene&w,const string&file){
 std::ifstream f(file);if(!f)throw std::runtime_error("missing exact moving face IDs");
 int i;while(f>>i){if(i<0||i>=int(w.tri.size()))throw std::runtime_error("invalid moving face");if(lum(from(w.mats[w.faces[i].mi].em))>0)throw std::runtime_error("moving exclusion unexpectedly emitter");w.tri[i].valid=false;auto it=std::find(w.ord.begin(),w.ord.end(),i);if(it!=w.ord.end())*it=-1;}
 w.ord.erase(std::remove(w.ord.begin(),w.ord.end(),-1),w.ord.end());w.nodes.clear();w.build(0,w.ord.size());
}
int main(int argc,char**argv){try{
 if((argc==7||argc==8)&&std::string(argv[1])=="--scout"){Scene w;w.setup(argv[2],argv[3],argv[4]);if(argc==8)excludeMoving(w,argv[7]);std::ifstream f(argv[5]);std::ofstream out(argv[6]);V pos;while(f>>pos.x>>pos.y>>pos.z){std::array<float,96> ranges;float sky=0,near=0;for(int k=0;k<96;k++){float y=1-2.f*(k+.5f)/96,phi=TAU*ri(k);V d{std::cos(phi)*std::sqrt(1-y*y),y,std::sin(phi)*std::sqrt(1-y*y)};float r=w.firstOpaqueRange(pos,d);ranges[k]=r;near+=r<.17f?1:0;if(y>0)sky+=y*w.direct(pos,d,-1);}std::sort(ranges.begin(),ranges.end());out<<ranges[48]<<' '<<near/96.f<<' '<<sky/24.f<<'\n';}return 0;}
 if(argc!=10&&argc!=11)throw std::runtime_error("district_probes mixed-scene sidecar-directory sky site-positions output W H spp workers");Scene w;w.setup(argv[1],argv[2],argv[3]);if(argc==11)excludeMoving(w,argv[10]);std::ifstream f(argv[4]);vector<V> points;V v;while(f>>v.x>>v.y>>v.z)points.push_back(v);if(points.empty()||points.size()>256)throw std::runtime_error("Invalid capture site count");int W=number(argv[6],8,256),H=number(argv[7],4,128),spp=number(argv[8],2,512),threads=number(argv[9],1,32);vector<float> angular(points.size()*W*H*4);
 parallel(size_t(points.size()*H),threads,[&](size_t line){size_t pid=line/H;int iy=line%H;V pos=points[pid];for(int ix=0;ix<W;ix++){
   size_t id=(line*W+ix)*4;V result{};auto dir=[&](float x,float y){float phi=((ix+x)/W-.5f)*TAU,lat=((iy+y)/H-.5f)*PI;return V{std::cos(phi)*std::cos(lat),std::sin(lat),std::sin(phi)*std::cos(lat)};};float dist=w.firstOpaqueRange(pos,dir(.5f,.5f));uint32_t seed=hash32(uint32_t(id/4)+293u);float jitter=rnd(seed),shift=rnd(seed+192);
   // A differently rotated low-discrepancy set inside each solid-angle texel
   // converges for high frequency grilles/leaves without visible scanline bands.
   for(int k=0;k<spp;k++){Sampler rng{hash32(seed+unsigned(k)*0x9e3779b9u)};auto d=dir(fract((k+.5f)/spp+jitter),fract(ri(k)+shift));result=result+w.trace(pos,d,rng,4);}
   angular[id]=result.x/spp;angular[id+1]=result.y/spp;angular[id+2]=result.z/spp;angular[id+3]=dist;
 }});std::ofstream of(argv[5],std::ios::binary);if(!of.write((char*)angular.data(),angular.size()*sizeof(float)))throw std::runtime_error("Could not write mixed HDR capture");std::cout<<"Mixed-scene capture: "<<w.tri.size()<<" triangles, "<<w.mats.size()<<" material records, "<<w.tex.size()<<" image maps; "<<points.size()<<" × "<<W<<" × "<<H<<" × "<<spp<<", 4 surface bounces; actual calibrated sky, no direct solar disk baked into glTF reflections.\n";return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}}
