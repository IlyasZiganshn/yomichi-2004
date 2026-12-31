// Geometry-resolved incident light on the retained original neighbourhood.
// Read indexed receiver jobs from the exact same mixed native/glTF BVH as probes.
#define main yomichi_transport_cli
#include "../../../native/transport.cpp"
#undef main
#include "mixed_bsdf.inc"
struct Job{int id,side;float u,v;};
int main(int argc,char**argv){try{if(argc!=7)throw std::runtime_error("legacy_receiver mixed-dir receiver-jobs output spp workers phase");string dir=argv[1];Scene w;w.setup(dir+"/mixed.f32",dir,dir+"/capture-sky.bin");std::ifstream f(argv[2],std::ios::binary|std::ios::ate);if(!f||int64_t(f.tellg())%16)throw std::runtime_error("malformed receivers");vector<Job> jobs(size_t(f.tellg())/16);f.seekg(0);f.read((char*)jobs.data(),jobs.size()*sizeof(Job));int spp=number(argv[4],4,1024),threads=number(argv[5],1,32);uint32_t phase=uint32_t(std::stoul(argv[6]));vector<Rgba> output(jobs.size());
 parallel(jobs.size(),threads,[&](size_t i){auto&j=jobs[i];auto& t=w.tri[j.id];if(!t.valid){output[i]={{},0};return;}bool sampleArea=j.u<0;V N=t.n*float(j.side);Basis b(N);V L{};float vis=0;V P=t.a+t.e*j.u+t.f*j.v;for(int k=0;k<spp;k++){
 // Common random numbers, so identical normals and touching boundaries cannot
 // acquire artificial triangular jumps by using a new seed per triangle.
 uint32_t seed=hash32(uint32_t(k)+phase);Sampler r{hash32(seed+913)};float A=(k+.5f)/spp,Vv=fract(ri(k)+.38467f);V d=b.dir(A,Vv);V surf=sampleArea?t.pos(fract(ri(k*3+1)+.29f),fract((k+.5f)*.61803398875f+.37f)):P;V p=surf+N*.00055f;Sampler lig{hash32(seed+17713u)};L=L+w.incidentSample(surf,N,N,d,r,lig,j.id,.00055f);
 if(k<16){V sd=w.sb.dir(fract((k+.5f)/16+.127f),fract(ri(k)+.31f),std::tan(discRadius));if(dot(sd,N)>0)vis+=w.direct(p,sd,j.id);}}
 output[i]={L*(1.f/spp),vis/std::min(16,spp)};});std::ofstream o(argv[3],std::ios::binary);o.write((char*)output.data(),output.size()*sizeof(Rgba));std::cout<<"Integrated "<<jobs.size()<<" native positions × "<<spp<<" mixed-scene paths; four-bounce BSDF, no direct solar double counting.\n";return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
