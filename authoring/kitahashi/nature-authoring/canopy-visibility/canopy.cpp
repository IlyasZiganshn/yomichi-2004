// Static alpha-aware canopy sky view. 80 quasi-Monte-Carlo cosine directions per unique vertex.
// Intersections use the actual cutout pixels on each source triangle. Wood is opaque;
// a crossed thin leaf has a small diffuse throughput. Result is indirect visibility only.
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <algorithm>
#include <numeric>
#include <cstdint>
using namespace std;
struct V {float x,y,z;
 V operator+(V a)const{return {x+a.x,y+a.y,z+a.z};} V operator-(V a)const{return{x-a.x,y-a.y,z-a.z};} V operator*(float a)const{return{x*a,y*a,z*a};}
 float dot(V a)const{return x*a.x+y*a.y+z*a.z;} V cross(V a)const{return{y*a.z-z*a.y,z*a.x-x*a.z,x*a.y-y*a.x};}
 V unit()const{return (*this)*(1.f/sqrtf(max(1e-20f,dot(*this))));}float get(int i)const{return i==0?x:i==1?y:z;}};
struct T {V a,b,c;float uv[6];int mat;}; struct M{int w,h;float cut,trans;vector<unsigned char> a;};
struct Q{V p,n;int mat;}; struct N{V a,b;int l,r,start,end;};
vector<T> tris;vector<int> idx;vector<N> nodes;vector<M> mats;float epsilon;
void bounds(V &a,V &b,V p){a={min(a.x,p.x),min(a.y,p.y),min(a.z,p.z)};b={max(b.x,p.x),max(b.y,p.y),max(b.z,p.z)};}
int build(int s,int e){V a={1e30f,1e30f,1e30f},b=a*(-1),ca=a,cb=b;for(int i=s;i<e;i++){auto&t=tris[idx[i]];bounds(a,b,t.a);bounds(a,b,t.b);bounds(a,b,t.c);bounds(ca,cb,(t.a+t.b+t.c)*(1.f/3));}
 int id=nodes.size(); nodes.push_back({a,b,-1,-1,s,e});if(e-s<=7)return id;V ext=cb-ca;int ax=ext.x>ext.y?(ext.x>ext.z?0:2):(ext.y>ext.z?1:2);int mid=(s+e)/2;nth_element(idx.begin()+s,idx.begin()+mid,idx.begin()+e,[&](int i,int j){auto&q=tris[i];auto&p=tris[j];return (q.a+q.b+q.c).get(ax)<(p.a+p.b+p.c).get(ax);});int l=build(s,mid),r=build(mid,e);nodes[id].l=l;nodes[id].r=r;return id;}
bool hits(const N&n,V o,V d){float mn=0,mx=1e12f;for(int i=0;i<3;i++){float dd=d.get(i),ox=o.get(i);if(fabsf(dd)<1e-10f){if(ox<n.a.get(i)||ox>n.b.get(i))return false;continue;}float f=(n.a.get(i)-ox)/dd,k=(n.b.get(i)-ox)/dd;mn=max(mn,min(f,k));mx=min(mx,max(f,k));}return mx>=mn;}
float trace(V o,V d){int st[128];int n=1;st[0]=0;float carry=1;while(n&&carry>.003f){auto &nd=nodes[st[--n]];if(!hits(nd,o,d))continue;
 if(nd.l>=0){st[n++]=nd.l;st[n++]=nd.r;continue;}
 for(int i=nd.start;i<nd.end;i++){auto&t=tris[idx[i]];V e1=t.b-t.a,e2=t.c-t.a,p=d.cross(e2);float det=e1.dot(p);if(fabsf(det)<1e-9f)continue;float inv=1/det;V v=o-t.a;float a=v.dot(p)*inv;if(a<0||a>1)continue;V cr=v.cross(e1);float b=d.dot(cr)*inv;if(b<0||a+b>1)continue;float dist=e2.dot(cr)*inv;if(dist<=epsilon)continue;
 auto&m=mats[t.mat];if(m.w){float u=(1-a-b)*t.uv[0]+a*t.uv[2]+b*t.uv[4],v0=(1-a-b)*t.uv[1]+a*t.uv[3]+b*t.uv[5];int x=min(m.w-1,int((u-floor(u))*m.w)),y=min(m.h-1,int((v0-floor(v0))*m.h));if(m.a[y*m.w+x] < m.cut*255.f)continue;}
 carry*=m.trans;if(carry<.003f)break;}}return carry;}
uint32_t hash32(uint32_t x){x^=x>>16;x*=0x7feb352d;x^=x>>15;x*=0x846ca68b;x^=x>>16;return x;}
int main(int argc,char**argv){if(argc<3)return 2;FILE* f=fopen(argv[1],"rb");FILE*g=fopen(argv[2],"wb");if(!f||!g)return 3;int h[4];if(fread(h,4,4,f)!=4)return 4;int nm=h[0],nt=h[1],nq=h[2],samples=h[3];if(nm<1||nm>128||nt>300000||nq>500000)return 4;for(int i=0;i<nm;i++){M m;fread(&m.w,4,1,f);fread(&m.h,4,1,f);fread(&m.cut,4,1,f);fread(&m.trans,4,1,f);m.a.resize(m.w*m.h);fread(m.a.data(),1,m.a.size(),f);mats.push_back(move(m));}tris.resize(nt);if(fread(tris.data(),sizeof(T),nt,f)!=(size_t)nt)return 5;vector<Q>q(nq);if(fread(q.data(),sizeof(Q),nq,f)!=(size_t)nq)return 6;fclose(f);idx.resize(nt);iota(idx.begin(),idx.end(),0);build(0,nt);float height=nodes[0].b.y-nodes[0].a.y;epsilon=max(.003f,.0015f*height);vector<float>out(nq);
 #pragma omp parallel for schedule(dynamic,256)
 for(int i=0;i<nq;i++){const Q&v=q[i];V n=v.n.unit(),t=n.cross(abs(n.y)<.9f?V{0,1,0}:V{1,0,0}).unit(),b=n.cross(t);uint32_t hp=hash32(uint32_t(lroundf(v.p.x*800)))^hash32(uint32_t(lroundf(v.p.y*800)))^hash32(uint32_t(lroundf(v.p.z*800)));float phase=float(hp&65535)*(6.2831853/65536),occ=0;bool thin=mats[v.mat].trans>0;
 for(int k=0;k<samples;k++){int l=thin?k/2:k,nn=thin?samples/2:samples;float r=sqrtf((l+.5f)/nn),angle=l*2.39996323f+phase,c=sqrtf(1-r*r)*(thin&&(k&1)?-1.f:1.f);V d=t*(r*cosf(angle))+b*(r*sinf(angle))+n*c;occ+=trace(v.p,d);}
 out[i]=occ/samples;}fwrite(out.data(),4,out.size(),g);fclose(g);return 0;}
