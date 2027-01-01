// Yomichi Engine. Standalone linear daylight transport for unindexed triangle soups.
// No image-space ambient term or artist-authored shadow color. metres; +Y is up.
#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>
using std::vector; using std::string;
constexpr float PI=3.14159265359f, TAU=2*PI, bias=0.00012f;
struct V { float x=0,y=0,z=0; float operator[](int i) const {return i==0?x:i==1?y:z;} };
V operator+(V a,V b){return {a.x+b.x,a.y+b.y,a.z+b.z};} V operator-(V a,V b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
V operator*(V a,V b){return {a.x*b.x,a.y*b.y,a.z*b.z};} V operator*(V a,float s){return {s*a.x,s*a.y,s*a.z};}
float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
V norm(V a){return a*(1.f/std::sqrt(std::max(1e-30f,dot(a,a))));} float lum(V a){return dot(a,{.2126f,.7152f,.0722f});}
V vmin(V a,V b){return {std::min(a.x,b.x),std::min(a.y,b.y),std::min(a.z,b.z)};} V vmax(V a,V b){return {std::max(a.x,b.x),std::max(a.y,b.y),std::max(a.z,b.z)};}
float linear(float v){return v<=.04045f?v/12.92f:std::pow((v+.055f)/1.055f,2.4f);} 
constexpr V defaultSunDir={-.5919413023f,.7631466065f,.2592542222f};
constexpr V defaultSunEoverPi={3.791770896f,3.498066300f,2.849058445f};
constexpr float defaultDiscRadius=.00464257581f;
V sun=norm(defaultSunDir),sunOverPi=defaultSunEoverPi;float discRadius=defaultDiscRadius,radianceScale=1.f;
void configureLightingProfile(const string&skyPath){
 sun=norm(defaultSunDir);sunOverPi=defaultSunEoverPi;discRadius=defaultDiscRadius;radianceScale=1.f;
 size_t cut=skyPath.find_last_of("/\\");string p=(cut==string::npos?string{}:skyPath.substr(0,cut+1))+"lighting-profile.bin";
 std::ifstream f(p,std::ios::binary);if(!f)return;uint32_t h[2];float x[8];
 if(!f.read((char*)h,8)||h[0]!=0x31504c59u||h[1]!=1||!f.read((char*)x,32)||f.peek()!=EOF)throw std::runtime_error("invalid lighting profile wire");
 for(float y:x)if(!std::isfinite(y))throw std::runtime_error("nonfinite lighting profile");
 V d{x[0],x[1],x[2]},e{x[3],x[4],x[5]};if(std::abs(dot(d,d)-1.f)>2e-4f||std::min({e.x,e.y,e.z})<0||std::max({e.x,e.y,e.z})>1e6f||x[6]<.0001f||x[6]>.05f||x[7]<1.f||x[7]>65536.f)throw std::runtime_error("invalid physical lighting profile");
 sun=norm(d);sunOverPi=e;discRadius=x[6];radianceScale=x[7];
}
uint32_t hash32(uint32_t a){a ^= a>>16;a*=0x7feb352d;a^=a>>15;a*=0x846ca68b;a^=a>>16;return a;}
float rnd(uint32_t a){return float(hash32(a)>>8)*0x1p-24f;} float fract(float a){return a-std::floor(a);}
float ri(uint32_t a){a=(a>>16)|(a<<16);a=((a&0x55555555u)<<1)|((a&0xAAAAAAAAu)>>1);a=((a&0x33333333u)<<2)|((a&0xCCCCCCCCu)>>2);a=((a&0x0F0F0F0Fu)<<4)|((a&0xF0F0F0F0u)>>4);a=((a&0x00FF00FFu)<<8)|((a&0xFF00FF00u)>>8);return float(a>>8)*0x1p-24f;}
struct Basis {V n,x,y;Basis(V N):n(N),x(norm(cross(std::abs(N.y)<.9f?V{0,1,0}:V{1,0,0},N))),y(cross(N,x)){} V dir(float u,float v,float radius=-1)const{float r=std::sqrt(u),a=TAU*v;if(radius>=0)return norm(n+(x*std::cos(a)+y*std::sin(a))*(radius*r));return x*(r*std::cos(a))+y*(r*std::sin(a))+n*std::sqrt(std::max(0.f,1-u));}};
struct Sky{int w=0,h=0;vector<V> lut;void load(const string&p){std::ifstream f(p,std::ios::binary);uint32_t head[3];if(!f.read((char*)head,12)||head[0]!=0x31594b53u||head[1]!=96||head[2]!=48)throw std::runtime_error("Expected 96x48 SKY1 angular radiance");w=head[1];h=head[2];lut.resize(w*h);if(!f.read((char*)lut.data(),lut.size()*sizeof(V))||f.peek()!=EOF)throw std::runtime_error("Incomplete sky");for(auto a:lut)for(int j=0;j<3;j++)if(!(a[j]>=0&&std::isfinite(a[j])))throw std::runtime_error("Invalid sky radiance");}
V at(V d)const{if(d.y<0)return {};float fx=(std::atan2(d.z,d.x)/TAU+1.f)*w-.5f, fy=std::clamp(d.y*h-.5f,0.f,float(h-1));int i=std::floor(fx),j=int(fy),k=(j+1<h)?j+1:j;float a=fx-i,b=fy-j;i=(i%w+w)%w;int n=(i+1)%w;return (lut[j*w+i]*(1-a)+lut[j*w+n]*a)*(1-b)+(lut[k*w+i]*(1-a)+lut[k*w+n]*a)*b;}};
struct Box {V lo{1e30f,1e30f,1e30f},hi{-1e30f,-1e30f,-1e30f};void add(V a){lo=vmin(lo,a);hi=vmax(hi,a);}void add(Box b){add(b.lo);add(b.hi);}
float near(V o,V iv,float far)const{V a=(lo-o)*iv,b=(hi-o)*iv;V l=vmin(a,b),h=vmax(a,b);float n=std::max({0.f,l.x,l.y,l.z});return n<=std::min({far,h.x,h.y,h.z})?n:1e30f;}};
struct Tri {V a,e,f,n,rho,c;Box box;uint8_t kind=0;bool valid=false;V pos(float u,float v)const{float s=std::sqrt(u);return a+e*(s*(1-v))+f*(s*v);} };
struct Node {Box box;int l=-1,r=-1,b=0,e=0;};
struct Hit {int id=-1;float t=1e29f;float u=0,v=0;};struct Event {int id=-1;float through=1;V p;float u=0,v=0;};
float interfaceF(float cosTheta){float c=std::clamp(std::abs(cosTheta),0.f,1.f);float ct=std::sqrt(std::max(0.f,1-(1-c*c)/(1.52f*1.52f)));float s=(c-1.52f*ct)/(c+1.52f*ct),p=(1.52f*c-ct)/(1.52f*c+ct);return .5f*(s*s+p*p);}
float sheetT(uint8_t k,float c){if(k==1){float F=interfaceF(c);return (1-F)/(1+F)*.994f;}return 0;}
struct UVLayer {float uv[6],layer;};
struct Coverage {uint32_t w=0,h=0,n=0;vector<uint8_t> mask;vector<UVLayer> uv;
 void load(const string&s,size_t count){string p=s+".alpha-uv.f32";std::ifstream u(p,std::ios::binary),a(s+".alpha.u8",std::ios::binary);if(!u&&!a)return;if(!u||!a)throw std::runtime_error("incomplete UV/coverage pair");
 uint32_t shape[3];if(!a.read((char*)shape,12))throw std::runtime_error("coverage header missing");w=shape[0];h=shape[1];n=shape[2];if(w<1||w>4096||h<1||h>4096||n<1||n>32||uint64_t(w)*h*n>100000000)throw std::runtime_error("invalid coverage dimensions");
 mask.resize(size_t(w)*h*n);uv.resize(count);if(!a.read((char*)mask.data(),mask.size())||a.peek()!=EOF||!u.read((char*)uv.data(),count*sizeof(UVLayer))||u.peek()!=EOF)throw std::runtime_error("invalid coverage length");
 for(auto&m:uv){if(!std::isfinite(m.layer)||m.layer!=int(m.layer)||m.layer< -1||m.layer>=int(n))throw std::runtime_error("invalid coverage layer");for(float v:m.uv)if(!std::isfinite(v))throw std::runtime_error("invalid UV");}}
 bool covered(int i,float u,float v)const{if(uv.empty()||uv[i].layer<0)return true;auto&m=uv[i];float r=1-u-v;float x=std::clamp((m.uv[0]*r+m.uv[2]*u+m.uv[4]*v)*w-.5f,0.f,float(w-1)),y=std::clamp((m.uv[1]*r+m.uv[3]*u+m.uv[5]*v)*h-.5f,0.f,float(h-1));
 int ix=int(x),iy=int(y);float f=x-ix,g=y-iy;const auto* p=&mask[size_t(m.layer)*w*h];int ix2=std::min(int(w-1),ix+1),iy2=std::min(int(h-1),iy+1);return ((1-g)*((1-f)*p[iy*w+ix]+f*p[iy*w+ix2])+g*((1-f)*p[iy2*w+ix]+f*p[iy2*w+ix2]))>=128.f;}
};

#include "photo.inc"
struct World {Maps maps;Coverage coverage;vector<Tri> tri;vector<int> ord;vector<Node> nodes;Sky sky;Basis sb{sun};
void load(const string&scene,const string&mat,const string&skyPath,size_t maxFaces=2500000){configureLightingProfile(skyPath);sb=Basis(sun);sky.load(skyPath);std::ifstream f(scene,std::ios::binary|std::ios::ate);if(!f||f.tellg()<=0||size_t(f.tellg())%48)throw std::runtime_error("Expected little-endian 12 float32/triangle");size_t n=size_t(f.tellg())/48;if(n>maxFaces)throw std::runtime_error("input exceeds explicit triangle allocation limit");f.seekg(0);vector<uint8_t> optics(n);if(mat!="-"){std::ifstream m(mat,std::ios::binary);if(!m.read((char*)optics.data(),n)||m.peek()!=EOF)throw std::runtime_error("optics length differs from triangle count");}if(const char*textureRoot=std::getenv("YOMI_REFERENCE_MAPS"))maps.read(textureRoot,n);coverage.load(scene,n);tri.reserve(n);ord.reserve(n);for(unsigned i=0;i<n;i++){V p[4];f.read((char*)p,sizeof p);for(auto a:p)for(int j=0;j<3;j++)if(!std::isfinite(a[j]))throw std::runtime_error("non-finite triangle");for(int j=0;j<3;j++)if(!(p[3][j]>=0&&p[3][j]<=1))throw std::runtime_error("invalid basecolor");if(optics[i]>3)throw std::runtime_error("unknown optics ID");Tri t;t.a=p[0];t.e=p[1]-p[0];t.f=p[2]-p[0];V cr=cross(t.e,t.f);t.n=norm(cr);t.rho={linear(p[3].x),linear(p[3].y),linear(p[3].z)};t.c=(p[0]+p[1]+p[2])*(1.f/3);for(int j=0;j<3;j++)t.box.add(p[j]);t.kind=optics[i];t.valid=dot(cr,cr)>1e-17f&&t.kind!=3;tri.push_back(t);if(t.valid)ord.push_back(i);}if(ord.empty())throw std::runtime_error("no finite nondegenerate geometry");nodes.reserve(ord.size());build(0,ord.size());}
int build(int s,int e){int idx=nodes.size();Node n;Box centers;for(int i=s;i<e;i++){auto&t=tri[ord[i]];n.box.add(t.box);centers.add(t.c);}n.b=s;n.e=e;nodes.push_back(n);if(e-s>6){V dim=centers.hi-centers.lo;int ax=dim.y>dim.x?1:0;if(dim.z>dim[ax])ax=2;int mid=(e+s)/2;std::nth_element(ord.begin()+s,ord.begin()+mid,ord.begin()+e,[&](int i,int j){float a=tri[i].c[ax],b=tri[j].c[ax];return a==b?i<j:a<b;});int l=build(s,mid),r=build(mid,e);nodes[idx].l=l;nodes[idx].r=r;}return idx;}
Hit intersect(V o,V d,int ignore=-1)const{V iv;auto inv=[](float a){return 1.f/(std::abs(a)>1e-14f?a:std::copysign(1e-14f,a));};iv={inv(d.x),inv(d.y),inv(d.z)};Hit hit;std::array<int,64> stack;unsigned sp=0;stack[sp++]=0;while(sp){auto&n=nodes[stack[--sp]];if(n.box.near(o,iv,hit.t)>=1e29f)continue;if(n.l>=0){float l=nodes[n.l].box.near(o,iv,hit.t),r=nodes[n.r].box.near(o,iv,hit.t);if(l<r){if(r<1e29f)stack[sp++]=n.r;if(l<1e29f)stack[sp++]=n.l;}else{if(l<1e29f)stack[sp++]=n.l;if(r<1e29f)stack[sp++]=n.r;}continue;}for(int k=n.b;k<n.e;k++){int id=ord[k];if(id==ignore)continue;const auto&t=tri[id];V q=cross(d,t.f);float det=dot(t.e,q);if(std::abs(det)<1e-11f)continue;float invDet=1.f/det;V tv=o-t.a;float u=dot(tv,q)*invDet;if(u<0||u>1)continue;V r=cross(tv,t.e);float v=dot(d,r)*invDet;if(v<0||v+u>1)continue;float z=dot(t.f,r)*invDet;if(z>bias*.2f&&z<hit.t&&coverage.covered(id,u,v))hit={id,z,u,v};}}return hit;}
Event ray(V o,V d,int ignore=-1)const{float w=1;for(int i=0;i<16;i++){auto h=intersect(o,d,ignore);if(h.id<0)return {-1,w,{}};auto&t=tri[h.id];V p=o+d*h.t;if(t.kind!=1)return {h.id,w,p,h.u,h.v};w*=sheetT(t.kind,dot(d,t.n));o=p+d*bias;ignore=h.id;if(w<1e-5f)return {-1,0,{}};}return {-1,0,{}}; }
float sf(V p,V d,int id)const{auto ev=ray(p,d,id);return ev.id<0?ev.through:0;}
}; 
struct Out {V indirect;float visibility,skyFraction,bouncedLuma;};static_assert(sizeof(Out)==24);static_assert(sizeof(V)==12);
template<class F>void parallel(size_t n,int threads,F fn){std::atomic<size_t> next{0};vector<std::thread> v;for(int i=0;i<threads;i++)v.emplace_back([&](){while(1){size_t k=next.fetch_add(32,std::memory_order_relaxed);if(k>=n)return;for(size_t j=k;j<std::min(k+32,n);j++)fn(j);}});for(auto&t:v)t.join();}
struct Link{int hit;float weight;};
// Historical Yomichi thin-leaf hemispherical BTDF, not an estimate of open canopy.
constexpr V leafTau{.024f,.084f,.010f};
V transmit(V rho){return vmin(leafTau,vmax(V{},V{1,1,1}-rho));}
void bake(const World&w,const string&file,int samples,int bounces,int threads){
 size_t n=w.tri.size();vector<int> triId(n),other(n,-1);for(size_t t=0;t<n;t++)triId[t]=t;
 for(size_t t=0;t<n;t++)if(w.tri[t].valid&&w.tri[t].kind==2){other[t]=triId.size();triId.push_back(t);other.push_back(t);}
 size_t m=triId.size();vector<Link> L(m*size_t(samples));vector<V> sky(m),direct(m),prev(m),next(m),incident(m);
 vector<Out> out(m);constexpr int ds=12;
 parallel(m,threads,[&](unsigned i){auto ti=triId[i];auto&t=w.tri[ti];if(!t.valid||t.kind==1)return;V N=i<n?t.n:t.n*(-1);Basis bs(N);auto seed=hash32(i+2);float sr=rnd(seed),sv=rnd(seed+1),sp=rnd(seed+2),sq=rnd(seed+3);float svis=0,skyFrac=0;
 for(int k=0;k<ds;k++){float u=(k+.5f)/ds;V d=w.sb.dir(u,fract(ri(k)+sv),std::tan(discRadius));V p=t.pos(fract(u+sp),fract(ri(k^37)+sq))+N*bias;if(dot(N,d)>0)svis+=w.sf(p,d,ti);}
 svis/=ds;out[i].visibility=svis;direct[i]=sunOverPi*(svis*std::max(0.f,dot(N,sun)));
 for(int k=0;k<samples;k++){float u=(k+.5f)/samples;V d=bs.dir(fract(u+sr),fract(ri(k)+sv));V p=t.pos(fract(ri(k*3+1)+sp),fract((k+.5f)*.61803398875f+sq))+N*bias;auto ev=w.ray(p,d,ti);float W=ev.through/float(samples);int hit=ev.id;
 if(hit<0){sky[i]=sky[i]+w.sky.at(d)*W;skyFrac+=d.y>=0?W:0;}else if(dot(w.tri[hit].n,d)>=0){hit=other[hit];if(hit<0)W=0;}L[size_t(i)*samples+k]={hit,W};}
 out[i].skyFraction=skyFrac;out[i].indirect=sky[i];incident[i]=sky[i]+direct[i];});
 auto emit=[&](const vector<V>&in,vector<V>&values){parallel(m,threads,[&](unsigned i){auto&t=w.tri[triId[i]];if(!t.valid||t.kind==1)return;V e=t.rho*in[i];if(other[i]>=0)e=e+transmit(t.rho)*in[other[i]];values[i]=e;});};
 emit(incident,prev);
 for(int b=0;b<bounces;b++){parallel(m,threads,[&](unsigned i){if(!w.tri[triId[i]].valid||w.tri[triId[i]].kind==1){incident[i]={};return;}V sum;for(int k=0;k<samples;k++){auto link=L[size_t(i)*samples+k];if(link.hit>=0)sum=sum+prev[link.hit]*link.weight;}out[i].indirect=out[i].indirect+sum;incident[i]=sum;});emit(incident,next);prev.swap(next);}
 for(size_t i=0;i<m;i++)out[i].bouncedLuma=lum(out[i].indirect-sky[i]);
 std::ofstream f(file,std::ios::binary);if(!f.write((char*)out.data(),n*sizeof(Out)))throw std::runtime_error("failed to write bake");
 if(m>n){std::ofstream back(file+".leafback.f32",std::ios::binary);if(!back.write((char*)(out.data()+n),(m-n)*sizeof(Out)))throw std::runtime_error("failed to write back-facing leaf field");}
}
struct Sampler{uint32_t key,i=0;float next(){return rnd(key+0x9e3779b9u*i++);}};
V cameraLi(const World&w,V o,V d,Sampler&g,int bounces){
 V L{},weight{1,1,1};int ignore=-1;int reflections=0;
 for(int depth=0;depth<=bounces;){
  auto h=w.intersect(o,d,ignore);if(h.id<0){L=L+weight*w.sky.at(d);if(depth==0&&dot(d,sun)>std::cos(discRadius))L=L+weight*sunOverPi*(1.f/(discRadius*discRadius));break;}
  const auto&t=w.tri[h.id];V p=o+d*h.t;V n=t.n;bool back=dot(n,d)>0;if(back)n=n*(-1.f);
  if(t.kind==1){if(++reflections>12)break;float T=sheetT(1,dot(n,d));float F=interfaceF(dot(n,d));float R=2*F/(1+F);
   if(g.next()<R){d=d-n*(2*dot(d,n));}else weight=weight*(T/std::max(1e-7f,1-R));o=p+d*bias;ignore=h.id;continue;}
  if(back&&t.kind!=2)break;
  const auto surf=w.maps.at(t,h.id,h.u,h.v,n);V N=surf.n,Vw=d*(-1.f);
  if(dot(N,Vw)<.01f)N=n;
  const V rho=surf.rho;const float nv=std::max(.001f,dot(N,Vw)),rough=surf.kind==4?.37f:surf.rough;
  const float aa=rough*rough,aa2=aa*aa;
  const V f0=surf.kind==4?V{.38f,.38f,.38f}*.65f+rho*.35f:V{.038f,.038f,.038f};
  const auto fres=[&](float vh){return f0+(V{1,1,1}-f0)*std::pow(1-std::clamp(vh,0.f,1.f),5.f);};
  const auto smith=[&](float nx){return 2*nx/std::max(.00001f,nx+std::sqrt(aa2+(1-aa2)*nx*nx));};
  const V kd=rho*(V{1,1,1}-f0);
  V sd=w.sb.dir(g.next(),g.next(),std::tan(discRadius));float nl=std::max(0.f,dot(N,sd));
  V origin=p+n*bias;if(nl>0&&dot(n,sd)>0){float vis=w.sf(origin,sd,h.id);V H=norm(Vw+sd);float nh=std::max(0.f,dot(H,N)),den=nh*nh*(aa2-1)+1;
    float D=aa2/(PI*std::max(1e-8f,den*den)),G=smith(nl)*smith(nv);
    V brdfPi=kd+fres(dot(Vw,H))*(PI*D*G/(4*std::max(.0001f,nl*nv)));L=L+weight*brdfPi*sunOverPi*(nl*vis);}
  bool trans=false;float pt=0;V tr;
  if(t.kind==2){tr=transmit(rho);float op=std::max(0.f,-dot(n,sd));if(op>0)L=L+weight*tr*sunOverPi*(op*w.sf(p-n*bias,sd,h.id));pt=std::clamp(lum(tr)/std::max(.00001f,lum(tr+rho+f0)),.01f,.8f);trans=g.next()<pt;}
  if(trans){origin=p-n*bias;d=Basis(n*(-1.f)).dir(g.next(),g.next());weight=weight*tr*(1/pt);}
  else {float ps=std::clamp(lum(fres(nv))/std::max(.00001f,lum(fres(nv)+kd)),.06f,.96f);
   if(g.next()<ps){float u=g.next(),phi=TAU*g.next(),ct=std::sqrt((1-u)/(1+(aa2-1)*u));Basis basis(N);
    V H=norm(N*ct+(basis.x*std::cos(phi)+basis.y*std::sin(phi))*std::sqrt(std::max(0.f,1-ct*ct)));
    float vh=dot(Vw,H);d=H*(2*vh)-Vw;float no=dot(N,d);if(vh<=0||no<=0||dot(n,d)<=0)break;
    weight=weight*fres(vh)*(smith(nv)*smith(no)*vh/std::max(.00001f,nv*ct*ps*(1-pt)));
   }else{d=Basis(N).dir(g.next(),g.next());if(dot(n,d)<=0)break;weight=weight*kd*(1/((1-ps)*(1-pt)));}}
  o=origin;ignore=h.id;
  // After the last diffuse scatter, retain direct hemispherical sky, not an invented constant.
  if(depth==bounces){auto e=w.ray(o,d,ignore);if(e.id<0)L=L+weight*w.sky.at(d)*e.through;break;}++depth;
 }
 return L;
}
void camera(const World&w,const string&out,int W,int H,int spp,int threads,V eye,V target,float vfov,int depth){
 auto front=norm(target-eye);if(dot(front,front)<.9f||std::abs(front.y)>.9999f)throw std::runtime_error("invalid camera");
 V right=norm(cross(front,{0,1,0})),up=cross(right,front);float scale=std::tan(vfov*PI/360.f);vector<V> pix(size_t(W)*H);
 parallel(H,threads,[&](int y){for(int x=0;x<W;x++){V sum;for(int j=0;j<spp;j++){Sampler rng{hash32(hash32(unsigned(y*W+x))+unsigned(j)*0x9e3779b9u)};float u=(2*(x+rng.next())/W-1)*scale*W/H,v=(1-2*(y+rng.next())/H)*scale;V d=norm(front+right*u+up*v);sum=sum+cameraLi(w,eye,d,rng,depth);}pix[size_t(H-1-y)*W+x]=sum*(1.f/spp);}});
 std::ofstream f(out,std::ios::binary);f<<"PF\n"<<W<<" "<<H<<"\n-1.0\n";if(!f.write((char*)pix.data(),pix.size()*sizeof(V)))throw std::runtime_error("could not write PFM");}
struct ProbePixel {V c{};float dist=0.f;};
void probes(const World&w,const string&out,const string&baked,const string&coords,int W,int H,int spp,int threads){
 vector<Out> field(w.tri.size()),backs;std::ifstream ff(baked,std::ios::binary);if(!ff.read((char*)field.data(),field.size()*sizeof(Out))||ff.peek()!=EOF)throw std::runtime_error("probe bake/geometry mismatch");
 vector<int> bi(w.tri.size(),-1);for(unsigned i=0;i<w.tri.size();i++)if(w.tri[i].valid&&w.tri[i].kind==2){bi[i]=backs.size();backs.emplace_back();}if(!backs.empty()){std::ifstream g(baked+".leafback.f32",std::ios::binary);if(!g.read((char*)backs.data(),backs.size()*sizeof(Out))||g.peek()!=EOF)throw std::runtime_error("invalid leaf back field");}
 vector<V> eyes;std::ifstream cfg(coords);V v;while(cfg>>v.x>>v.y>>v.z)eyes.push_back(v);if(eyes.empty()||eyes.size()>64)throw std::runtime_error("invalid probes config");
 vector<ProbePixel> image(size_t(W)*H*eyes.size());
 parallel(H*eyes.size(),threads,[&](int line){int y=line%H,layer=line/H;for(int x=0;x<W;x++){V col{};float tCenter=128.f;
 for(int k=0;k<spp;k++){float u=(x+(k==0?.5f:fract(ri(k)+.317f)))/W,v=(y+(k==0?.5f:fract(float(k)*.61803398875f)))/H,phi=(u-.5f)*TAU,a=(v-.5f)*PI;V d{std::cos(phi)*std::cos(a),std::sin(a),std::sin(phi)*std::cos(a)};
 auto ev=w.ray(eyes[layer],d);V Li=w.sky.at(d);
 if(ev.id>=0){const int id=ev.id;auto&t=w.tri[id];float dist=std::sqrt(dot(ev.p-eyes[layer],ev.p-eyes[layer]));if(k==0)tCenter=std::min(128.f,std::max(.08f,dist));bool back=dot(t.n,d)>0;
 if(back&&bi[id]<0)Li={};else{auto&h=(back?backs[bi[id]]:field[id]);V N=back?t.n*(-1.f):t.n;auto surf=w.maps.at(t,id,ev.u,ev.v,N);Li=surf.rho*(h.indirect+sunOverPi*(std::max(0.f,dot(surf.n,sun))*h.visibility));
 if(bi[id]>=0){auto&o=(back?field[id]:backs[bi[id]]);Li=Li+transmit(t.rho)*(o.indirect+sunOverPi*(std::max(0.f,-dot(N,sun))*o.visibility));}}}
 col=col+Li*ev.through;}image[size_t(line)*W+x]={col*(1.f/spp),tCenter};}});
 std::ofstream f(out,std::ios::binary);if(!f.write((char*)image.data(),image.size()*sizeof(ProbePixel)))throw std::runtime_error("failed to write probes");
}
#include "ground.inc"
int number(const char*s,int low,int hi){int a=std::stoi(s);if(a<low||a>hi)throw std::runtime_error("integer outside permitted range");return a;}
int main(int argc,char**argv){try{
 if(argc<2||!(std::string(argv[1])=="bake"||std::string(argv[1])=="camera"||std::string(argv[1])=="probes"||std::string(argv[1])=="ground"))throw std::runtime_error("Usage: transport bake soup optics|- sky out samples bounces threads; transport camera soup optics|- sky out.pfm W H spp depth threads ex ey ez tx ty tz vfov");
 bool runBake=string(argv[1])=="bake",runProbes=string(argv[1])=="probes",runGround=string(argv[1])=="ground";if(argc!=(runBake?9:runProbes?12:runGround?10:18))throw std::runtime_error("wrong argument count");
 auto t=std::chrono::steady_clock::now();World w;w.load(argv[2],argv[3],argv[4]);if(runBake)bake(w,argv[5],number(argv[6],4,512),number(argv[7],0,8),number(argv[8],1,64));else if(runProbes)probes(w,argv[5],argv[6],argv[7],number(argv[8],16,2048),number(argv[9],8,1024),number(argv[10],1,256),number(argv[11],1,64));else if(runGround)ground(w,argv[5],number(argv[6],64,2048),number(argv[7],64,4096),number(argv[8],1,64),number(argv[9],1,64));else camera(w,argv[5],number(argv[6],1,4096),number(argv[7],1,2160),number(argv[8],1,4096),number(argv[10],1,64),{std::stof(argv[11]),std::stof(argv[12]),std::stof(argv[13])},{std::stof(argv[14]),std::stof(argv[15]),std::stof(argv[16])},std::stof(argv[17]),number(argv[9],0,8)); 
 std::cout<<"{\"triangles\":"<<w.tri.size()<<",\"traceable\":"<<w.ord.size()<<",\"bvhNodes\":"<<w.nodes.size()<<",\"seconds\":"<<std::chrono::duration<double>(std::chrono::steady_clock::now()-t).count()<<"}\n";return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 1;}}
