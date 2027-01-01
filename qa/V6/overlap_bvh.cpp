// Independent hard geometry gate: actual positive-area world-space intersections of
// near-parallel triangles, not shared edges. No input changes. Exact/near plane bands
// are clipped against the spatial overlap polygon; reports group owner/material pair.
#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <numeric>
#include <tuple>
#include <vector>
using namespace std;
struct V3{float v[3];};struct Tri{V3 t[3];uint32_t owner,mat,face,flags;};static_assert(sizeof(Tri)==52);
struct Bounds{V3 lo,hi;};struct Info{Bounds box;V3 norm;float area;float d;};
struct Node{Bounds box;int l=-1,r=-1,b=0,e=0,maxid=0;};
float dot(V3 a,V3 b){return a.v[0]*b.v[0]+a.v[1]*b.v[1]+a.v[2]*b.v[2];}
V3 sub(V3 a,V3 b){return {{a.v[0]-b.v[0],a.v[1]-b.v[1],a.v[2]-b.v[2]}};}
V3 cross(V3 a,V3 b){return {{a.v[1]*b.v[2]-a.v[2]*b.v[1],a.v[2]*b.v[0]-a.v[0]*b.v[2],a.v[0]*b.v[1]-a.v[1]*b.v[0]}};}
Bounds join(Bounds a,Bounds b){for(int k=0;k<3;k++){a.lo.v[k]=min(a.lo.v[k],b.lo.v[k]);a.hi.v[k]=max(a.hi.v[k],b.hi.v[k]);}return a;}
bool overlap(Bounds a,Bounds b,float eps){for(int k=0;k<3;k++)if(a.lo.v[k]>b.hi.v[k]+eps||b.lo.v[k]>a.hi.v[k]+eps)return false;return true;}
struct V2{double x,y;};double edge(V2 a,V2 b,V2 p){return (b.x-a.x)*(p.y-a.y)-(b.y-a.y)*(p.x-a.x);}
struct Poly{V2 v[16];int n=0;};
template<typename Fn> Poly half(Poly p,Fn dist){Poly r;if(!p.n)return r;V2 a=p.v[p.n-1];double da=dist(a);for(int i=0;i<p.n;i++){V2 b=p.v[i];double db=dist(b);bool aa=da>=-1e-12,bb=db>=-1e-12;if(aa!=bb){double t=da/(da-db);r.v[r.n++]={a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t};}if(bb)r.v[r.n++]=b;a=b;da=db;}return r;}
double area(Poly p){if(p.n<3)return 0;double a=0;for(int i=0;i<p.n;i++){V2 u=p.v[i],v=p.v[(i+1)%p.n];a+=u.x*v.y-u.y*v.x;}return abs(a)*.5;}
struct Key{uint32_t a,b,m1,m2,cat;bool operator<(Key const &x)const{return tie(a,b,m1,m2,cat)<tie(x.a,x.b,x.m1,x.m2,x.cat);}};
struct Agg{uint64_t count=0,same=0,opposite=0,duplicate=0,dynamic=0;double sum=0,maxA=0,maxExact=0;int f1=-1,f2=-1;float cx=0,cy=0,cz=0,minSep=0,maxSep=0;};
vector<Tri> tr;vector<Info> in;vector<int> ix;vector<Node> nodes;map<Key,Agg> results;uint64_t broad=0,parallel=0,tested=0,degenerate=0,overlapCount=0;constexpr float NEAR=.002f,EXACT=.00015f;
int build(int b,int e){Node tmp;tmp.b=b;tmp.e=e;tmp.box=in[ix[b]].box;tmp.maxid=ix[b];for(int j=b+1;j<e;j++){tmp.box=join(tmp.box,in[ix[j]].box);tmp.maxid=max(tmp.maxid,ix[j]);}int id=nodes.size();nodes.push_back(tmp);if(e-b<=8)return id;int ax=0;for(int k=1;k<3;k++)if(tmp.box.hi.v[k]-tmp.box.lo.v[k]>tmp.box.hi.v[ax]-tmp.box.lo.v[ax])ax=k;int m=(b+e)/2;nth_element(ix.begin()+b,ix.begin()+m,ix.begin()+e,[ax](int x,int y){return in[x].box.lo.v[ax]+in[x].box.hi.v[ax]<in[y].box.lo.v[ax]+in[y].box.hi.v[ax];});int l=build(b,m),r=build(m,e);nodes[id].l=l;nodes[id].r=r;return id;}
bool sameVerts(Tri const&a,Tri const&b){for(auto v:a.t){bool found=false;for(auto w:b.t){V3 d=sub(v,w);if(dot(d,d)<EXACT*EXACT){found=true;break;}}if(!found)return false;}return true;}
void pairtest(int i,int j){
 auto &a=in[i];auto &b=in[j];if(b.area<=1e-10f||!overlap(a.box,b.box,NEAR))return;broad++;
 float dd=dot(a.norm,b.norm);if(abs(dd)<.99995f)return;parallel++;
 double lo=1e99,hi=-1e99;for(auto p:tr[j].t){double x=double(a.norm.v[0])*p.v[0]+double(a.norm.v[1])*p.v[1]+double(a.norm.v[2])*p.v[2]-a.d;lo=min(lo,x);hi=max(hi,x);}if(lo>NEAR||hi<-NEAR)return;
 tested++;int ax=0;for(int k=1;k<3;k++)if(abs(a.norm.v[k])>abs(a.norm.v[ax]))ax=k;int u=(ax+1)%3,v=(ax+2)%3;
 auto proj=[&](V3 p){return V2{p.v[u],p.v[v]};};Poly p;for(auto q:tr[i].t)p.v[p.n++]=proj(q);V2 f[3]={proj(tr[j].t[0]),proj(tr[j].t[1]),proj(tr[j].t[2])};double sign=edge(f[0],f[1],f[2])>0?1:-1;for(int k=0;k<3&&p.n;k++)p=half(p,[&](V2 q){return sign*edge(f[k],f[(k+1)%3],q);});if(p.n<3)return;
 // Both plane equations are evaluated over actual overlapping projected polygon.
 auto sep=[&](V2 q){double da=(a.d-double(a.norm.v[u])*q.x-double(a.norm.v[v])*q.y)/a.norm.v[ax];double db=(b.d-double(b.norm.v[u])*q.x-double(b.norm.v[v])*q.y)/b.norm.v[ax];return (da-db)*abs(a.norm.v[ax]);};
 // Spatial overlap area, same plane projected by direction of dominant component.
 auto patch=[&](double eps){Poly t=half(p,[&](V2 q){return eps-sep(q);});t=half(t,[&](V2 q){return eps+sep(q);});return area(t)/abs(a.norm.v[ax]);};
 double na=patch(NEAR),ex=patch(EXACT),limit=max(1e-8, .005*min(a.area,b.area));if(na<limit)return;
 overlapCount++;auto &A=tr[i];auto &B=tr[j];bool opaque=(A.flags&3)==0&&(B.flags&3)==0;bool exact=ex>=limit;uint32_t cat=(exact?0:2)+(opaque?0:1);Key key{A.owner,B.owner,A.mat,B.mat,cat};if(tie(key.a,key.m1)>tie(key.b,key.m2)){swap(key.a,key.b);swap(key.m1,key.m2);}
 Agg &g=results[key];g.count++;g.sum+=na;g.same+=dd>0;g.opposite+=dd<0;g.duplicate+=sameVerts(A,B);g.dynamic+=!!((A.flags|B.flags)&8);g.maxExact=max(g.maxExact,ex);
 if(na>g.maxA){g.maxA=na;g.f1=i;g.f2=j;g.cx=g.cy=g.cz=0;for(auto q:A.t){g.cx+=q.v[0]/3;g.cy+=q.v[1]/3;g.cz+=q.v[2]/3;}double mn=1e99,mx=-1e99;for(int k=0;k<p.n;k++){double s=abs(sep(p.v[k]));mn=min(mn,s);mx=max(mx,s);}g.minSep=mn;g.maxSep=mx;}
}
void query(int i,int ni){auto &q=nodes[ni];if(q.maxid<=i||!overlap(in[i].box,q.box,NEAR))return;if(q.l<0){for(int k=q.b;k<q.e;k++){int j=ix[k];if(j>i)pairtest(i,j);}return;}query(i,q.l);query(i,q.r);}
int main(int argc,char**argv){if(argc<3)return 2;ifstream f(argv[1],ios::binary|ios::ate);auto n=f.tellg()/sizeof(Tri);f.seekg(0);tr.resize(n);f.read(reinterpret_cast<char*>(tr.data()),n*sizeof(Tri));in.resize(n);ix.reserve(n);nodes.reserve(n/2);
 for(int i=0;i<n;i++){auto &a=tr[i];auto &b=in[i];b.box={a.t[0],a.t[0]};for(auto p:a.t)for(int k=0;k<3;k++){b.box.lo.v[k]=min(b.box.lo.v[k],p.v[k]);b.box.hi.v[k]=max(b.box.hi.v[k],p.v[k]);}
  auto c=cross(sub(a.t[1],a.t[0]),sub(a.t[2],a.t[0]));float len=sqrt(dot(c,c));b.area=.5f*len;if(len>2e-10f&&isfinite(len)){for(int k=0;k<3;k++)b.norm.v[k]=c.v[k]/len;b.d=dot(b.norm,a.t[0]);ix.push_back(i);}else degenerate++;
 }
 if(ix.empty())return 2;int root=build(0,ix.size());cerr<<"triangles "<<n<<" valid "<<ix.size()<<" degenerate "<<degenerate<<" nodes "<<nodes.size()<<endl;
 uint64_t total=0;for(int i:ix){query(i,root);total++;if(total%100000==0)cerr<<"queries "<<total<<", broad "<<broad<<", near positive "<<overlapCount<<", groups "<<results.size()<<endl;}
 ofstream o(argv[2]);o<<"ownerA\townerB\tmatA\tmatB\tcategory\tpairs\tsameWinding\topposedWinding\tvertexDuplicates\tdynamicPairs\tsumOverlapM2\tmaxPairAreaM2\tmaxExactAreaM2\ttriA\ttriB\tx\ty\tz\tminPlaneSeparationM\tmaxPlaneSeparationM\n";
 for(auto &e:results){auto k=e.first;auto g=e.second;o<<k.a<<'\t'<<k.b<<'\t'<<k.m1<<'\t'<<k.m2<<'\t'<<k.cat<<'\t'<<g.count<<'\t'<<g.same<<'\t'<<g.opposite<<'\t'<<g.duplicate<<'\t'<<g.dynamic<<'\t'<<g.sum<<'\t'<<g.maxA<<'\t'<<g.maxExact<<'\t'<<g.f1<<'\t'<<g.f2<<'\t'<<g.cx<<'\t'<<g.cy<<'\t'<<g.cz<<'\t'<<g.minSep<<'\t'<<g.maxSep<<'\n';}
 cerr<<"DONE "<<total<<" queries, broad "<<broad<<", parallel "<<parallel<<", projected tests "<<tested<<", positive intersections "<<overlapCount<<", groups "<<results.size()<<endl;
}
