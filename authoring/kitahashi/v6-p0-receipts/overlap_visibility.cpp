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
// Visibility triage intentionally conservatively separates continuous box
// contact from finite ordinary eye samples. Opaque blockers use actual indexed
// triangle geometry and material face-culling, never proxy collider boxes.
struct EyePick{float d;int i;};
struct Solid{float x,z,w,d,h,y;};
struct BoxProof{Bounds box;int count=0;bool valid=false,eyeOutside=false;int eyeExclusion=-1;vector<int> ids;};
struct Certificate{Key key;int a,b,kind,boxA,boxB;};vector<Certificate> certificates;
struct Vresult{uint64_t seen=0,checked=0,continuous=0,rayBlocked=0,rayOpen=0,rayFacing=0,noFacing=0,points=0;bool exposed=false;int pairA=-1,pairB=-1,eye=-1,blocker=-1,nearBlocker=-1;V3 point{},blockedPoint{};float blockerDistance=0;int blockedEye=-1;map<uint32_t,uint64_t> blockers;};
vector<V3> eyes;vector<Solid> solids;vector<BoxProof> boxes;vector<int> triBox;bool denseEyes=false;map<Key,Vresult> checks;int legacyMax=0;
V3 add(V3 a,V3 b){return{{a.v[0]+b.v[0],a.v[1]+b.v[1],a.v[2]+b.v[2]}};}
V3 mul(V3 a,float x){return{{a.v[0]*x,a.v[1]*x,a.v[2]*x}};}
float len(V3 a){return sqrt(dot(a,a));}
bool twoSided(Tri const &a){return int(a.owner)<=legacyMax||(a.flags&4);}
template<class T> vector<T> readVec(string p){ifstream f(p,ios::ate|ios::binary);assert(f.good());auto z=f.tellg();assert(z%sizeof(T)==0);vector<T>v(z/sizeof(T));f.seekg(0);f.read((char*)v.data(),z);return v;}
void buildBoxes(){
 uint32_t mx=0;for(auto&t:tr)mx=max(mx,t.owner);vector<vector<int>> owner(mx+1);for(int i=0;i<int(tr.size());i++)if((tr[i].flags&3)==0)owner[tr[i].owner].push_back(i);
 triBox.assign(tr.size(),-1);int proved=0,componentsTested=0;
 auto validate=[&](vector<int> ids){
 if(ids.size()!=12)return;BoxProof z;z.ids=ids;z.count=int(ids.size());z.box=in[ids[0]].box;for(int i:ids)z.box=join(z.box,in[i].box);auto b=z.box;float ext[3];for(int k=0;k<3;k++)ext[k]=b.hi.v[k]-b.lo.v[k];if(min({ext[0],ext[1],ext[2]})<.00001)return;bool ok=true;int counts[6]={};int corner[6][4]={};
 for(int i:z.ids){auto &t=tr[i];if((t.flags&3)||in[i].area<=1e-10){ok=false;break;}
 int ax=0;for(int k=1;k<3;k++)if(abs(in[i].norm.v[k])>abs(in[i].norm.v[ax]))ax=k;if(abs(in[i].norm.v[ax])<.999999f){ok=false;break;}int h=(in[i].norm.v[ax]>0);int u=(ax+1)%3,v=(ax+2)%3,f=2*ax+h;int mask=0;
 for(auto p:t.t){if(abs(p.v[ax]-(h?b.hi.v[ax]:b.lo.v[ax]))>2e-6){ok=false;break;}int i0=abs(p.v[u]-b.lo.v[u])<2e-6?0:abs(p.v[u]-b.hi.v[u])<2e-6?1:-1;int i1=abs(p.v[v]-b.lo.v[v])<2e-6?0:abs(p.v[v]-b.hi.v[v])<2e-6?1:-1;if(i0<0||i1<0){ok=false;break;}int c=i0+2*i1;mask|=1<<c;corner[f][c]++;}
 if(!ok||__builtin_popcount(mask)!=3||abs(in[i].area-ext[u]*ext[v]*.5f)>max(1e-7f,ext[u]*ext[v]*1e-5f)){ok=false;break;}counts[f]++;}
 for(int f=0;f<6&&ok;f++){if(counts[f]!=2)ok=false;int sum=0,twice=0;for(int j=0;j<4;j++){if(corner[f][j]<1||corner[f][j]>2)ok=false;sum+=corner[f][j];twice+=corner[f][j]==2;}if(sum!=6||twice!=2)ok=false;
 int shared=-1;for(int j=0;j<4;j++)if(corner[f][j]==2){if(shared<0)shared=j;else if((shared^j)!=3)ok=false;}}
 if(!ok)return;z.valid=true;proved++;z.eyeOutside=(b.hi.v[1]<1.0f||b.lo.v[1]>1.66f);if(z.eyeOutside)z.eyeExclusion=-2;
 for(int si=0;si<int(solids.size());si++){auto s=solids[si];if(s.y<1.6f&&s.h>.24f&&s.x-s.w*.5f-.21f<=b.lo.v[0]&&s.x+s.w*.5f+.21f>=b.hi.v[0]&&s.z-s.d*.5f-.21f<=b.lo.v[2]&&s.z+s.d*.5f+.21f>=b.hi.v[2]){z.eyeOutside=true;if(z.eyeExclusion==-1)z.eyeExclusion=si;}}
 for(int i:ids)triBox[i]=boxes.size();boxes.push_back(z);
 };
 // Elements are detected from actual edge-connected source triangles within
 // each opaque owner; exact rectilinear coverage certificate remains unchanged.
 using C=array<long long,3>;using Edge=pair<C,C>;auto code=[](V3 p){return C{llround(p.v[0]*1e6),llround(p.v[1]*1e6),llround(p.v[2]*1e6)};};
 for(auto &ids:owner){if(ids.size()==12){componentsTested++;validate(ids);continue;}if(ids.size()<12||ids.size()>2500)continue;vector<int> parent(ids.size());iota(parent.begin(),parent.end(),0);
 auto root=[&](int x){while(parent[x]!=x){parent[x]=parent[parent[x]];x=parent[x];}return x;};map<Edge,int> seen;
 for(int k=0;k<int(ids.size());k++){auto&t=tr[ids[k]];for(int e=0;e<3;e++){C a=code(t.t[e]),b=code(t.t[(e+1)%3]);if(a==b)continue;if(a>b)swap(a,b);Edge key={a,b};auto it=seen.find(key);if(it==seen.end())seen[key]=k;else parent[root(k)]=root(it->second);}}
 map<int,vector<int>> comp;for(int k=0;k<int(ids.size());k++)comp[root(k)].push_back(ids[k]);for(auto &p:comp)if(p.second.size()==12){componentsTested++;validate(p.second);}
 }
 cerr<<"closed exact 12-triangle opaque box components "<<proved<<" of "<<componentsTested<<" potential components"<<endl;
}
bool boxContact(int i,int j){
 if(triBox[i]<0||triBox[j]<0)return false;auto &a=boxes[triBox[i]],&b=boxes[triBox[j]];if(!a.eyeOutside||!b.eyeOutside)return false;
 V3 n=in[i].norm,m=in[j].norm;if(dot(n,m)>-.999999f)return false;int ax=0;for(int k=1;k<3;k++)if(abs(n.v[k])>abs(n.v[ax]))ax=k;if(abs(n.v[ax])<.999999f)return false;
 float ap=n.v[ax]>0?a.box.hi.v[ax]:a.box.lo.v[ax],bp=n.v[ax]>0?b.box.lo.v[ax]:b.box.hi.v[ax];
 return abs(ap-bp)<=1e-6f;
}
int enclosedByOpaqueBox(vector<V3>const&patch){
 if(patch.empty())return -1;for(int k=0;k<int(boxes.size());k++){auto &b=boxes[k];if(!b.eyeOutside)continue;bool inside=true;for(auto q:patch){for(int d=0;d<3;d++)if(q.v[d]<=b.box.lo.v[d]+.00017f||q.v[d]>=b.box.hi.v[d]-.00017f){inside=false;break;}if(!inside)break;} // convex complete closed box, full projected patch incl both depth-plane deviations
 if(inside)return k;}return -1;
}
bool rayBox(Bounds b,V3 o,V3 d,float ma){float lo=0,hi=ma;for(int k=0;k<3;k++){float x=d.v[k],v=o.v[k];if(abs(x)<1e-10){if(v<b.lo.v[k]||v>b.hi.v[k])return false;continue;}float a=(b.lo.v[k]-v)/x,c=(b.hi.v[k]-v)/x;if(a>c)swap(a,c);lo=max(lo,a);hi=min(hi,c);if(lo>hi)return false;}return true;}
float hitTri(int i,V3 o,V3 d,float ma){auto&t=tr[i];if((t.flags&3)||(t.flags&8))return 1e30f;V3 e=sub(t.t[1],t.t[0]),f=sub(t.t[2],t.t[0]),p=cross(d,f);float det=dot(e,p);if((twoSided(t)?abs(det):det)<1e-9)return 1e30f;float inv=1/det;V3 q=sub(o,t.t[0]);float u=dot(q,p)*inv;if(u<-1e-6f||u>1.000001f)return 1e30f;V3 r=cross(q,e);float v=dot(d,r)*inv;if(v<-1e-6f||u+v>1.000001f)return 1e30f;float h=dot(f,r)*inv;return h>1e-5f&&h<ma?h:1e30f;}
bool rayAny(int ni,V3 o,V3 d,float dist,int a,int b,int &block,float &h){auto&node=nodes[ni];if(!rayBox(node.box,o,d,dist))return false;if(node.l<0){for(int k=node.b;k<node.e;k++){int i=ix[k];if(i==a||i==b)continue;float t=hitTri(i,o,d,dist);if(t<dist){block=i;h=t;return true;}}return false;}return rayAny(node.l,o,d,dist,a,b,block,h)||rayAny(node.r,o,d,dist,a,b,block,h);}
vector<int> chooseEyes(V3 p){ // exact nearest standing/crouched + azimuth/distance diversity
 vector<EyePick> vv;vv.reserve(eyes.size());const int B=16,H=2,D=5;EyePick best[B*H*D];for(auto &q:best)q={1e30f,-1};
 for(int k=0;k<int(eyes.size());k++){V3 v=sub(eyes[k],p);float dd=dot(v,v);vv.push_back({dd,k});float r=sqrt(v.v[0]*v.v[0]+v.v[2]*v.v[2]);int d=r<6?0:r<15?1:r<30?2:r<50?3:4;int a=int((atan2(v.v[2],v.v[0])+3.14159265f)/(6.2831853f/B));a=min(B-1,max(0,a));int h=eyes[k].v[1]<1.3?0:1;int ix=(a*D+d)*H+h;if(dd<best[ix].d)best[ix]={dd,k};}
 int n=min(int(vv.size()),48);nth_element(vv.begin(),vv.begin()+n,vv.end(),[](auto a,auto b){return tie(a.d,a.i)<tie(b.d,b.i);});sort(vv.begin(),vv.begin()+n,[](auto a,auto b){return tie(a.d,a.i)<tie(b.d,b.i);});vector<int> out;for(int i=0;i<n;i++)out.push_back(vv[i].i);for(auto q:best)if(q.i>=0&&find(out.begin(),out.end(),q.i)==out.end())out.push_back(q.i);return out;}
void visibility(Key key,int i,int j,Poly patch,int ax,int u,int v,float dd){
 auto it=checks.find(key);if(it==checks.end())return;auto&r=it->second;r.seen++;if(r.exposed)return;r.checked++;
 auto&a=in[i];auto&b=in[j];if(boxContact(i,j)){r.continuous++;certificates.push_back({key,i,j,0,triBox[i],triBox[j]});return;}
 if(!twoSided(tr[i])&&!twoSided(tr[j])&&dd<-.999999f&&abs(a.d+b.d)<1e-6f){r.continuous++;certificates.push_back({key,i,j,1,-1,-1});return;}
 auto lift=[&](V2 q){double za=(a.d-double(a.norm.v[u])*q.x-double(a.norm.v[v])*q.y)/a.norm.v[ax];double zb=(b.d-double(b.norm.v[u])*q.x-double(b.norm.v[v])*q.y)/b.norm.v[ax];V3 t;t.v[u]=q.x;t.v[v]=q.y;t.v[ax]=(za+zb)/2;return t;};
 V2 c={0,0};for(int k=0;k<patch.n;k++){c.x+=patch.v[k].x/patch.n;c.y+=patch.v[k].y/patch.n;}V3 center=lift(c);
 vector<V3> patchVertices;for(int k=0;k<patch.n;k++)patchVertices.push_back(lift(patch.v[k]));int enclosure=enclosedByOpaqueBox(patchVertices);if(enclosure>=0){r.continuous++;certificates.push_back({key,i,j,2,enclosure,-1});return;}
 auto picks=chooseEyes(center);vector<V3> points={center};for(int k=0;k<patch.n;k++)points.push_back(lift({c.x*.35+patch.v[k].x*.65,c.y*.35+patch.v[k].y*.65}));
 bool faced=false;int pp=0;for(auto p:points){r.points++;auto current=picks;if(denseEyes&&pp++==0){current.resize(eyes.size());iota(current.begin(),current.end(),0);}for(int k:current){V3 op=sub(eyes[k],p);float dist=len(op);if(dist<.002f)continue;if((!twoSided(tr[i])&&dot(a.norm,op)<=1e-7f)||(!twoSided(tr[j])&&dot(b.norm,op)<=1e-7f)){r.rayFacing++;continue;}faced=true;V3 d=mul(op,-1/dist);int block=-1;float h=0;bool occluded=rayAny(0,eyes[k],d,dist-.00035f,i,j,block,h);
 if(!occluded){r.rayOpen++;r.exposed=true;r.eye=k;r.point=p;r.pairA=i;r.pairB=j;return;}r.rayBlocked++;r.blockers[tr[block].owner]++;if(r.blockedEye<0||dist-h<r.blockerDistance){r.blockedEye=k;r.blockedPoint=p;r.blocker=block;r.blockerDistance=dist-h;} }
 }if(!faced)r.noFacing++;
}

int build(int b,int e){Node tmp;tmp.b=b;tmp.e=e;tmp.box=in[ix[b]].box;tmp.maxid=ix[b];for(int j=b+1;j<e;j++){tmp.box=join(tmp.box,in[ix[j]].box);tmp.maxid=max(tmp.maxid,ix[j]);}int id=nodes.size();nodes.push_back(tmp);if(e-b<=8)return id;int ax=0;for(int k=1;k<3;k++)if(tmp.box.hi.v[k]-tmp.box.lo.v[k]>tmp.box.hi.v[ax]-tmp.box.lo.v[ax])ax=k;int m=(b+e)/2;nth_element(ix.begin()+b,ix.begin()+m,ix.begin()+e,[ax](int x,int y){return in[x].box.lo.v[ax]+in[x].box.hi.v[ax]<in[y].box.lo.v[ax]+in[y].box.hi.v[ax];});int l=build(b,m),r=build(m,e);nodes[id].l=l;nodes[id].r=r;return id;}
bool sameVerts(Tri const&a,Tri const&b){for(auto v:a.t){bool found=false;for(auto w:b.t){V3 d=sub(v,w);if(dot(d,d)<EXACT*EXACT){found=true;break;}}if(!found)return false;}return true;}
void pairtest(int i,int j){
 auto &a=in[i];auto &b=in[j];if(b.area<=1e-10f||!overlap(a.box,b.box,NEAR))return;broad++;
 auto &A0=tr[i];auto &B0=tr[j];Key k0{A0.owner,B0.owner,A0.mat,B0.mat,0};if(tie(k0.a,k0.m1)>tie(k0.b,k0.m2)){swap(k0.a,k0.b);swap(k0.m1,k0.m2);}if(checks.find(k0)==checks.end())return;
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
 if(exact&&opaque){Poly e=half(p,[&](V2 q){return EXACT-sep(q);});e=half(e,[&](V2 q){return EXACT+sep(q);});visibility(key,i,j,e,ax,u,v,dd);}
 Agg &g=results[key];g.count++;g.sum+=na;g.same+=dd>0;g.opposite+=dd<0;g.duplicate+=sameVerts(A,B);g.dynamic+=!!((A.flags|B.flags)&8);g.maxExact=max(g.maxExact,ex);
 if(na>g.maxA){g.maxA=na;g.f1=i;g.f2=j;g.cx=g.cy=g.cz=0;for(auto q:A.t){g.cx+=q.v[0]/3;g.cy+=q.v[1]/3;g.cz+=q.v[2]/3;}double mn=1e99,mx=-1e99;for(int k=0;k<p.n;k++){double s=abs(sep(p.v[k]));mn=min(mn,s);mx=max(mx,s);}g.minSep=mn;g.maxSep=mx;}
}
void query(int i,int ni){auto &q=nodes[ni];if(q.maxid<=i||!overlap(in[i].box,q.box,NEAR))return;if(q.l<0){for(int k=q.b;k<q.e;k++){int j=ix[k];if(j>i)pairtest(i,j);}return;}query(i,q.l);query(i,q.r);}
int main(int argc,char**argv){if(argc<7)return 2;eyes=readVec<V3>(argv[3]);solids=readVec<Solid>(argv[4]);legacyMax=atoi(argv[5]);denseEyes=(argc>7&&string(argv[7])=="dense");ifstream fk(argv[6]);Key kk;while(fk>>kk.a>>kk.b>>kk.m1>>kk.m2>>kk.cat)checks[kk]=Vresult{};cerr<<"eyes "<<eyes.size()<<" keys "<<checks.size()<<endl;ifstream f(argv[1],ios::binary|ios::ate);auto n=f.tellg()/sizeof(Tri);f.seekg(0);tr.resize(n);f.read(reinterpret_cast<char*>(tr.data()),n*sizeof(Tri));in.resize(n);ix.reserve(n);nodes.reserve(n/2);
 for(int i=0;i<n;i++){auto &a=tr[i];auto &b=in[i];b.box={a.t[0],a.t[0]};for(auto p:a.t)for(int k=0;k<3;k++){b.box.lo.v[k]=min(b.box.lo.v[k],p.v[k]);b.box.hi.v[k]=max(b.box.hi.v[k],p.v[k]);}
  auto c=cross(sub(a.t[1],a.t[0]),sub(a.t[2],a.t[0]));float len=sqrt(dot(c,c));b.area=.5f*len;if(len>2e-10f&&isfinite(len)){for(int k=0;k<3;k++)b.norm.v[k]=c.v[k]/len;b.d=dot(b.norm,a.t[0]);ix.push_back(i);}else degenerate++;
 }
 if(ix.empty())return 2;int root=build(0,ix.size());buildBoxes();cerr<<"triangles "<<n<<" valid "<<ix.size()<<" degenerate "<<degenerate<<" nodes "<<nodes.size()<<endl;
 uint64_t total=0;for(int i:ix){query(i,root);total++;if(total%100000==0)cerr<<"queries "<<total<<", broad "<<broad<<", near positive "<<overlapCount<<", groups "<<results.size()<<endl;}
 ofstream o(argv[2]);o<<"ownerA\townerB\tmatA\tmatB\tcategory\tpairsSeen\tpairsChecked\tcontinuousBoxOrCull\tpoints\traysBlocked\traysFacingCulled\traysOpen\tpairsWithoutFacing\tclassification\ttriA\ttriB\teyeX\teyeY\teyeZ\ttargetX\ttargetY\ttargetZ\tblockerTri\tblockerOwner\tblockerDistFromTarget\tblockedEyeX\tblockedEyeY\tblockedEyeZ\tblockedPointX\tblockedPointY\tblockedPointZ\n";
 for(auto&entry:checks){auto k=entry.first;auto&r=entry.second;string tag=r.exposed?"EXPOSED":r.seen&&r.seen==r.continuous?"CONTINUOUS_BOX_OR_CULL_PROOF":r.seen&&r.seen==r.checked&&!r.noFacing&&r.rayBlocked?"SAMPLED_OCCLUDED_UNRESOLVED":"UNRESOLVED";
 o<<k.a<<'\t'<<k.b<<'\t'<<k.m1<<'\t'<<k.m2<<'\t'<<k.cat<<'\t'<<r.seen<<'\t'<<r.checked<<'\t'<<r.continuous<<'\t'<<r.points<<'\t'<<r.rayBlocked<<'\t'<<r.rayFacing<<'\t'<<r.rayOpen<<'\t'<<r.noFacing<<'\t'<<tag<<'\t'<<r.pairA<<'\t'<<r.pairB;
 auto e=r.eye>=0?eyes[r.eye]:V3{{NAN,NAN,NAN}},t=r.exposed?r.point:V3{{NAN,NAN,NAN}},be=r.blockedEye>=0?eyes[r.blockedEye]:V3{{NAN,NAN,NAN}},bp=r.blockedPoint;
 for(float q:e.v)o<<'\t'<<q;for(float q:t.v)o<<'\t'<<q;
 o<<'\t'<<r.blocker<<'\t'<<(r.blocker>=0?int(tr[r.blocker].owner):-1)<<'\t'<<r.blockerDistance;for(float q:be.v)o<<'\t'<<q;for(float q:bp.v)o<<'\t'<<q;o<<'\n';}
 ofstream cert(string(argv[2])+".continuous.tsv");cert<<"ownerA\townerB\tmatA\tmatB\ttriA\ttriB\tproofKind\tboxATriangles\tboxAABB\tboxAEyeExclusion\tboxBTriangles\tboxBAABB\tboxBEyeExclusion\n";for(auto c:certificates){auto k=c.key;cert<<k.a<<'\t'<<k.b<<'\t'<<k.m1<<'\t'<<k.m2<<'\t'<<c.a<<'\t'<<c.b<<'\t'<<c.kind;for(int bx:{c.boxA,c.boxB}){cert<<'\t';if(bx<0){cert<<"-\t-\t-";continue;}auto&b=boxes[bx];for(auto i:b.ids)cert<<i<<',';cert<<'\t';for(float x:b.box.lo.v)cert<<x<<',';for(float x:b.box.hi.v)cert<<x<<',';cert<<'\t'<<b.eyeExclusion;}cert<<'\n';}
 cerr<<"DONE queried "<<total<<" exact priority groups "<<checks.size()<<endl;}
