// Independent exact source triangle ray proof; no native renderer/BSDF code.
// Only physical opaque source triangles can prove umbra; transmissive, cutout,
// alpha blend, and the explicit moving mechanism IDs are excluded.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <map>
#include <numeric>
#include <set>
#include <string>
#include <vector>
using namespace std;
struct V{double x=0,y=0,z=0;double operator[](int i)const{return i==0?x:i==1?y:z;}V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}V operator*(double s)const{return{x*s,y*s,z*s};}};
double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}V unit(V a){return a*(1/sqrt(dot(a,a)));}
struct Tr{float p[9];uint32_t id,mat;uint8_t ds;V at(int i)const{return{p[i*3],p[i*3+1],p[i*3+2]};}};
struct Box{float lo[3],hi[3];};
Box bbox(const Tr&t){Box b;for(int k=0;k<3;k++)b.lo[k]=min({t.p[k],t.p[k+3],t.p[k+6]}),b.hi[k]=max({t.p[k],t.p[k+3],t.p[k+6]});return b;}
Box join(Box a,Box b){for(int k=0;k<3;k++)a.lo[k]=min(a.lo[k],b.lo[k]),a.hi[k]=max(a.hi[k],b.hi[k]);return a;}
struct Node{Box b;int left=-1,right=-1,start=0,end=0;};vector<Tr> tri;vector<Node> nodes;vector<int> ix;
int build(int s,int e){Node q;q.start=s;q.end=e;q.b=bbox(tri[ix[s]]);for(int k=s+1;k<e;k++)q.b=join(q.b,bbox(tri[ix[k]]));int id=nodes.size();nodes.push_back(q);if(e-s<=8)return id;int ax=0;for(int j=1;j<3;j++)if(q.b.hi[j]-q.b.lo[j]>q.b.hi[ax]-q.b.lo[ax])ax=j;int m=(s+e)/2;nth_element(ix.begin()+s,ix.begin()+m,ix.begin()+e,[&](int a,int b){return tri[a].p[ax]+tri[a].p[ax+3]+tri[a].p[ax+6]<tri[b].p[ax]+tri[b].p[ax+3]+tri[b].p[ax+6];});nodes[id].left=build(s,m);nodes[id].right=build(m,e);return id;}
bool boxhit(Box const&b,V o,V d,double maxT){double t0=0,t1=maxT;for(int k=0;k<3;k++){if(abs(d[k])<1e-14){if(o[k]<b.lo[k]-1e-7||o[k]>b.hi[k]+1e-7)return false;continue;}double a=(b.lo[k]-o[k])/d[k],h=(b.hi[k]-o[k])/d[k];if(a>h)swap(a,h);t0=max(t0,a);t1=min(t1,h);if(t1<t0)return false;}return true;}
struct Hit{int i=-1;double t=1e9;};
void ray(const int node,V o,V d,Hit &hit,int skip=-1,double minT=1e-5){Node const& n=nodes[node];if(!boxhit(n.b,o,d,hit.t))return;if(n.left>=0){ray(n.left,o,d,hit,skip,minT);ray(n.right,o,d,hit,skip,minT);return;}for(int k=n.start;k<n.end;k++){int i=ix[k];Tr const& t=tri[i];if(int(t.id)==skip)continue;V a=t.at(0),b=t.at(1)-a,c=t.at(2)-a,p=cross(d,c);double det=dot(b,p);if(t.ds?abs(det)<1e-14:det<=1e-14)continue;V v=o-a;double u=dot(v,p)/det;if(u<0||u>1)continue;V q=cross(v,b);double w=dot(d,q)/det;if(w<0||u+w>1)continue;double z=dot(c,q)/det;if(z>minT&&z<hit.t){hit.i=i;hit.t=z;}}}
int main(int argc,char**argv){if(argc!=7&&argc!=8){cerr<<"source mixed.f32, face-info.bin, optical-materials.bin, exclusion.txt, samples.tsv, out.tsv\n";return 2;}
 double minSolarRange=argc==8?stod(argv[7]):1e-5;
 ifstream f(argv[1],ios::binary),ff(argv[2],ios::binary),fm(argv[3],ios::binary),fe(argv[4]);uint32_t hdr[4];fm.read((char*)hdr,16);if(hdr[0]!=0x324d484b)return 3;vector<array<int,2>> ma(hdr[1]);for(auto& a:ma){fm.read((char*)a.data(),8);fm.seekg(240,ios::cur);}set<int> excluded;int ei;while(fe>>ei)excluded.insert(ei);
 tri.reserve(hdr[3]/2);float p[12];char meta[76];size_t i=0,opaqueTotal=0;while(f.read((char*)p,48)){if(!ff.read(meta,76))return 4;int m;std::copy(meta,meta+4,(char*)&m);if(m<0||size_t(m)>=ma.size())return 5;if(ma[m][0]==0&&!excluded.count(i)){Tr t;copy(p,p+9,t.p);t.id=i;t.mat=m;t.ds=ma[m][1];V n=cross(t.at(1)-t.at(0),t.at(2)-t.at(0));if(dot(n,n)>1e-17){tri.push_back(t);opaqueTotal++;}}i++;}
 if(i!=hdr[3]||ff.peek()!=EOF||tri.empty())return 6;ix.resize(tri.size());iota(ix.begin(),ix.end(),0);nodes.reserve(tri.size()/2);build(0,ix.size());cerr<<"Exact input "<<i<<" faces; physical opaque nondegenerate casters/receivers "<<opaqueTotal<<" excluding "<<excluded.size()<<" moved source IDs, nodes "<<nodes.size()<<"\n";
 ifstream fs(argv[5]);ofstream out(argv[6]);double sx,sy,sz,radius;fs>>sx>>sy>>sz>>radius;V sun=unit({sx,sy,sz}),u=unit(cross(sun,{0,1,0})),v=unit(cross(u,sun));vector<V> dirs;dirs.push_back(sun);constexpr double tau=6.2831853071795865;for(int ring=1;ring<=4;ring++){int n=ring==4?32:16;double r=tan(radius)*ring/4.;for(int k=0;k<n;k++){double a=tau*(k+.17*ring)/n;dirs.push_back(unit(sun+u*(r*cos(a))+v*(r*sin(a))));}}
 // Samples use exact atlas cell positions, downward ray to independently
 // determined opaque receiver. When receiver depth doesn't match the measured
 // encoding, also test conservative full quantization interval, explicitly flagged.
 out<<"px\tpy\tx\tz\tencodedY\tYmin\tYmax\treceiverID\treceiverMat\treceiverY\treceiverNormalY\treceiverMatched\tdirections\tclearRays\tminBlockRange\tmaxBlockRange\tcenterBlockID\tcenterBlockMat\tcenterHitX\tcenterHitY\tcenterHitZ\tallBlockers\n";
 int px,py,code;double X,Z;size_t samples=0,clear=0,match=0,allrays=0;while(fs>>px>>py>>X>>Z>>code){double enc=-.30+(code-1)*1.10/254.,half=1.10/(2*254);double lo=max(-.30,enc-half),hi=min(.8005,enc+half);Hit rh;V top{X,.82,Z},down{0,-1,0};ray(0,top,down,rh);bool ok=false;double Y=enc,ny=0.;int rid=-1,rmat=-1;V rn{0,1,0};if(rh.i>=0){auto&t=tri[rh.i];rid=t.id;rmat=t.mat;Y=.82-rh.t;rn=unit(cross(t.at(1)-t.at(0),t.at(2)-t.at(0)));if(rn.y<0&&t.ds)rn=rn*(-1);ny=rn.y;ok=Y>=lo-1e-5&&Y<=hi+1e-5&&ny>.79;}
 vector<V> origins;if(ok){origins.push_back(V{X,Y,Z}+rn*.005);match++;}else{origins.push_back({X,lo+.005,Z});origins.push_back({X,enc+.005,Z});origins.push_back({X,hi+.005,Z});}
 int miss=0;double rmin=1e9,rmax=0;map<pair<int,int>,int> hmap;Hit center;V p0=origins[0];for(auto q:origins){for(size_t k=0;k<dirs.size();k++){Hit h;ray(0,q,dirs[k],h,ok?rid:-1,minSolarRange);allrays++;if(h.i<0){miss++;clear++;}else{rmin=min(rmin,h.t);rmax=max(rmax,h.t);auto&t=tri[h.i];hmap[{t.id,t.mat}]++;}if(k==0&&q.x==p0.x&&q.y==p0.y&&q.z==p0.z)center=h;}}
 int bid=-1,bmat=-1;V bP{};if(center.i>=0){auto&t=tri[center.i];bid=t.id;bmat=t.mat;bP=p0+sun*center.t;}
 out.precision(12);out<<px<<'\t'<<py<<'\t'<<X<<'\t'<<Z<<'\t'<<code<<'\t'<<lo<<'\t'<<hi<<'\t'<<rid<<'\t'<<rmat<<'\t'<<Y<<'\t'<<ny<<'\t'<<ok<<'\t'<<origins.size()*dirs.size()<<'\t'<<miss<<'\t'<<rmin<<'\t'<<rmax<<'\t'<<bid<<'\t'<<bmat<<'\t'<<bP.x<<'\t'<<bP.y<<'\t'<<bP.z<<'\t';for(auto h:hmap)out<<h.first.first<<':'<<h.first.second<<':'<<h.second<<',';out<<'\n';samples++;}
 cerr<<"Samples "<<samples<<", opaque geometric receiver matches "<<match<<", rays "<<allrays<<", unobstructed "<<clear<<"\n";return clear?7:0;}
