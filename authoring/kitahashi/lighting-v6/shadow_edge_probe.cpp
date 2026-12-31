// Read-only actual native finite solar-disk samples on the exact same mixed scene.
// Deploy next to pack_mixed.cpp/native source (authoring/kitahashi/native).
#define main yomichi_transport_cli
#include "../../../native/transport.cpp"
#undef main
#include "mixed_bsdf.inc"
#include <map>
struct Point {float x,z;};struct EdgeResult {float x,y,z,visibility,minBlocker,meanBlocker,maxBlocker;int receiver,modeBlocker,blockerRays;};static_assert(sizeof(Point)==8&&sizeof(EdgeResult)==40);
std::pair<int,float> firstBlocker(const Scene&w,V p,V d,int skip){float tr=1,dist=0;for(int j=0;j<36;j++){auto h=w.visible(p,d,skip);if(h.id<0)return {-1,0};auto&m=w.mats[w.faces[h.id].mi];dist+=h.t;float a=1;
 if(m.alpha==3)a=sheetT(1,dot(w.tri[h.id].n,d));else if(m.alpha==4)a=thinRT(dot(w.tri[h.id].n,d),m.ior,m.reserved).T;else if(m.alpha==2)a=1-w.alpha(h);else return {h.id,dist};
 tr*=a;if(tr<.0001f)return {h.id,dist};p=p+d*(h.t+bias);dist+=bias;skip=h.id;}return {-1,0};}
int main(int argc,char**argv){try{if(argc!=7)throw std::runtime_error("shadow_edge_probe CAP POINTS RAW_OUT SPP THREADS MOVING_IDS/-");string cap=argv[1];int K=number(argv[4],64,1024),threads=number(argv[5],1,16);Scene w;w.setup(cap+"/mixed.f32",cap,cap+"/capture-sky.bin");
 if(string(argv[6])!="-"){std::ifstream f(argv[6]);int i;while(f>>i){if(i<0||i>=int(w.tri.size()))throw std::runtime_error("invalid moving face id");w.tri[i].valid=false;auto it=std::find(w.ord.begin(),w.ord.end(),i);if(it!=w.ord.end())*it=-1;}w.ord.erase(std::remove(w.ord.begin(),w.ord.end(),-1),w.ord.end());w.nodes.clear();w.build(0,w.ord.size());}
 std::ifstream in(argv[2],std::ios::binary|std::ios::ate);if(!in||in.tellg()<=0||size_t(in.tellg())%8||size_t(in.tellg())>8*20000)throw std::runtime_error("bad penumbra sample jobs");vector<Point> jobs(size_t(in.tellg())/8);in.seekg(0);in.read((char*)jobs.data(),jobs.size()*8);vector<EdgeResult> out(jobs.size());vector<V> rays(K);for(int i=0;i<K;i++)rays[i]=w.sb.dir((i+.5f)/K,fract(ri(i)+.71343f),std::tan(discRadius));
 parallel(jobs.size(),threads,[&](size_t i){const auto&j=jobs[i];auto&r=out[i];r={j.x,0,j.z,0,0,0,0,-1,-1,0};V p{j.x,.82f,j.z},down{0,-1,0};int skip=-1;for(int b=0;b<24;b++){auto h=w.visible(p,down,skip);if(h.id<0)return;auto&m=w.mats[w.faces[h.id].mi];V q=p+down*h.t;if(q.y<-.30f||q.y>.8005f)return;if(m.alpha==2||m.alpha==3||m.alpha==4){p=q+down*bias;skip=h.id;continue;}V n=w.tri[h.id].n;if(n.y<0&&m.ds)n=n*(-1.f);if(n.y<=.79)return;r.y=q.y;r.receiver=h.id;V origin=q+n*.005f;
  float sum=0,minimum=1e20f,maximum=0,total=0;std::map<int,int> ids;for(auto d:rays){sum+=w.direct(origin,d,h.id);auto b=firstBlocker(w,origin,d,h.id);if(b.first>=0){minimum=std::min(minimum,b.second);maximum=std::max(maximum,b.second);total+=b.second;r.blockerRays++;ids[b.first]++;}}
  r.visibility=sum/K;int most=0;for(auto t:ids)if(t.second>most){most=t.second;r.modeBlocker=t.first;}if(r.blockerRays){r.minBlocker=minimum;r.meanBlocker=total/r.blockerRays;r.maxBlocker=maximum;}return;}
 });std::ofstream f(argv[3],std::ios::binary);if(!f.write((char*)out.data(),out.size()*sizeof(EdgeResult)))throw std::runtime_error("penumbra measurement write failed");std::cout<<"Actual physical finite disk receiver rays "<<jobs.size()<<" x "<<K<<"; exact blocker source IDs and range.\n";return 0;
}catch(std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
