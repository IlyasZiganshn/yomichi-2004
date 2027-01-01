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

struct Tri {V a,b,c;int id;};
bool seg(V p,V q,const Tri&t){V r=q-p,k=t.b-t.a,z=t.c-t.a,cp=r.cross(z);float det=k.dot(cp);if(abs(det)<1e-8)return false;float inv=1/det;V h=p-t.a;float a=h.dot(cp)*inv;if(a<0||a>1)return false;V d=h.cross(k);float b=r.dot(d)*inv;if(b<0||a+b>1)return false;float s=z.dot(d)*inv;return s>=0&&s<=1;}
bool lane(const Tri&t){float mn=1e7f,mx=-1e7f;const V v[3]={t.a,t.b,t.c};const float lo=.20f,hi=1.82f;for(int i=0;i<3;i++){auto a=v[i],b=v[(i+1)%3];if(a.y>=lo&&a.y<=hi){mn=min(mn,a.x);mx=max(mx,a.x);}for(float y:{lo,hi})if((a.y-y)*(b.y-y)<0){float x=a.x+(b.x-a.x)*(y-a.y)/(b.y-a.y);mn=min(mn,x);mx=max(mx,x);}}return mx>-.86f&&mn<.86f;}
int main(int argc,char**argv){FILE*f=fopen(argv[1],"rb");int n,m;fread(&n,4,1,f);fread(&m,4,1,f);vector<Tri>bg(n),tree(m);fread(bg.data(),sizeof(Tri),n,f);fread(tree.data(),sizeof(Tri),m,f);fclose(f);V base{atof(argv[2]),atof(argv[3]),atof(argv[4])};for(auto&t:bg){T o{};o.a=t.a;o.b=t.b;o.c=t.c;tris.push_back(o);}idx.resize(n);iota(idx.begin(),idx.end(),0);build(0,n);float yaw,tilt,sx,sy,sz,dx,dz;int full;while(scanf("%f%f%f%f%f%f%f%d",&yaw,&tilt,&sx,&sy,&sz,&dx,&dz,&full)==8){float cy=cos(yaw),ss=sin(yaw),ct=cos(tilt),st=sin(tilt);auto xf=[&](V v){float x=cy*v.x*sx+ss*v.z*sz,y=v.y*sy;return V{ x*ct+y*st+base.x+dx, -x*st+y*ct+base.y,(-ss*v.x*sx+cy*v.z*sz)+base.z+dz};};for(int k=0;k<m;k++){auto&u=tree[k];bool hit=false;Tri t{xf(u.a),xf(u.b),xf(u.c)};if(lane(t)){printf("%d ",k); continue;}V a=t.a,b=t.a;bounds(a,b,t.b);bounds(a,b,t.c);if(b.y<base.y+.65)continue;int stack[100]={0},sz=1;while(sz){auto&k=nodes[stack[--sz]];if(k.a.x>b.x||k.a.y>b.y||k.a.z>b.z||k.b.x<a.x||k.b.y<a.y||k.b.z<a.z)continue;if(k.l>=0){stack[sz++]=k.l;stack[sz++]=k.r;continue;}for(int i=k.start;i<k.end;i++){const auto&q=bg[idx[i]];if(seg(t.a,t.b,q)||seg(t.b,t.c,q)||seg(t.c,t.a,q)||seg(q.a,q.b,t)||seg(q.b,q.c,t)||seg(q.c,q.a,t)){hit=true;break;}}if(hit)break;}if(hit)printf("%d ",k);}puts("");fflush(stdout);}}