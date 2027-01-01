#define main yomi_day_main
#include "../transport.cpp"
#undef main
// The moving rail corridor is sampled at true chainage. Radiance, skyline, static openings and roofs come from the same baked BVH.
int main(int n,char**a){if(n!=5)return 2;World w;w.load(a[1],a[2],a[3]);const int nx=701,nn=11,ny=13;constexpr float R=150,mx=.9599310886f;
 vector<uint8_t> v(nx*nn*ny);
 parallel(v.size(),5,[&](int i){int ix=i%nx,in=(i/nx)%nn,iy=i/(nx*nn);float s=-175+ix*.5f,N=-1.8f+3.6f*in/(nn-1),y=.139f+5.50f*iy/(ny-1),q=std::max(0.f,std::abs(s)-34),A=std::min(q/R,mx),B=std::max(0.f,q-R*mx),sg=s>=0?1.f:-1.f;
 float x=q>0?sg*(34+R*std::sin(A)+B*std::cos(A)):s,z=-29.95f+sg*(R*(1-std::cos(A))+B*std::sin(A));V p={x-N*std::sin(A),y,z+N*std::cos(A)};float val=0;
 for(int k=0;k<16;k++){V dir=w.sb.dir((k+.5f)/16,ri(k),std::tan(discRadius));val+=w.sf(p,dir,-1);}v[i]=uint8_t(std::lround(std::clamp(val/16,0.f,1.f)*255));});
 std::ofstream f(a[4],std::ios::binary);uint32_t h[]={0x31565259,nx,nn,ny};f.write((char*)h,16);f.write((char*)v.data(),v.size());return 0;}
