#include <map>
// Surface sidecar for the mixed (native + glTF) town. The originals remain
// immutable. All four imported textures use their own transform, uv set, wrap
// and colour space. Normal maps are sampled in the converted tangent frame.
struct MRBinding{int ix,uv,ws,wt;float m[6];};
struct MRMat{int alpha,ds,fol,unlit,old,tile;float base[4],em[3],rough,metal,ns,cut,ior,mean[3],reserved;MRBinding maps[4];};
struct MRFace{int mi;float uv[2][3][2];uint8_t col[3][4];int8_t normal[3][4];};static_assert(sizeof(MRFace)==76&&sizeof(MRMat)==248);
struct Rgba{V rgb;float a;};struct Texture{int W=0,H=0;vector<uint8_t> rgb;};
struct Sur{V c,n,ng,em,F0,kd,tr;float rough;bool unlit;};
float sat(float v){return std::clamp(v,0.f,1.f);}V from(const float*x){return{x[0],x[1],x[2]};}V unit{1,1,1};
#include "road_material.inc"
// Mixed transport has no historical O(N*spp) linked-radiosity allocation.
constexpr size_t kMixedFaceLimit=4000000;
uint64_t mixedFileBytes(const string& p,bool optional=false){
 std::ifstream f(p,std::ios::binary|std::ios::ate);if(!f){if(optional)return 0;throw std::runtime_error("missing mixed file: "+p);}
 auto n=f.tellg();if(n<0)throw std::runtime_error("invalid mixed file size: "+p);return uint64_t(std::streamoff(n));
}
void mixedAllocationGuard(const string&scene,const string&side){
 const uint64_t MiB=1048576ull,bytes=mixedFileBytes(scene);
 if(!bytes||bytes%48||bytes/48>kMixedFaceLimit)throw std::runtime_error("mixed input exceeds 4.0M/invalid triangle ABI");
 const uint64_t n=bytes/48,mat=mixedFileBytes(side+"/optical-materials.bin"),faces=mixedFileBytes(side+"/face-info.bin"),road=mixedFileBytes(side+"/road-optical.bin",true);
 if(faces!=n*sizeof(MRFace)||mat<16)throw std::runtime_error("mixed face sidecar size mismatch");
 uint32_t info[4];std::ifstream m(side+"/optical-materials.bin",std::ios::binary);
 if(!m.read((char*)info,16)||info[0]!=0x324d484b||!info[1]||info[1]>20000||info[2]>4000||info[3]!=n||mat<16+uint64_t(info[1])*sizeof(MRMat))throw std::runtime_error("invalid mixed material table header");
 if(road&&road!=16ull+5ull*1024*1024*4)throw std::runtime_error("invalid road sidecar size");
 if(std::getenv("YOMI_REFERENCE_MAPS")||std::ifstream(scene+".alpha-uv.f32").good()||std::ifstream(scene+".alpha.u8").good())throw std::runtime_error("unexpected legacy maps/coverage in measured mixed scene");
 // Full reserved geometry arrays, decoded texture byte upper bound, road and
 // 128 MiB capture/thread/allocator reserve. Never silently drop geometry.
 const uint64_t budget=n*(sizeof(Tri)+sizeof(int)+sizeof(Node)+sizeof(MRFace)+1ull+sizeof(int))+mat+road+160*MiB;
 if(budget>1536*MiB)throw std::runtime_error("mixed scene exceeds bounded 1536 MiB native optical allocation estimate");
}
// Explicit neutral, incoherent absorbing thin dielectric sheet. Alpha4 is
// never inferred from ordinary BLEND. The source tag calibrates opticalDepth
// (dimensionless single-pass normal Beer optical depth) from source alpha.
struct ThinRT{float R,T;};
ThinRT thinRT(float incidence,float ior,float tau){
 double c=std::clamp(std::abs(double(incidence)),0.,1.),n=ior;
 if(c<=1e-7)return {1,0};
 double ct=std::sqrt(std::max(0.,1-(1-c*c)/(n*n)));
 double rs=(c-n*ct)/(c+n*ct),rp=(n*c-ct)/(n*c+ct),F=.5*(rs*rs+rp*rp);
 if(F>=1-1e-12)return {1,0};double A=std::exp(-double(tau)/std::max(ct,1e-3)),D=(1-F)*(1-F),den=1-F*F*A*A;
 double R=F+D*F*A*A/den,T=D*A/den;
 return {float(std::clamp(R,0.,1.)),float(std::clamp(T,0.,std::max(0.,1.-R)))};
}
struct EmissionMIS{V P;float pdf;bool active;};
// Shared Cook-Torrance height-correlated Smith visibility for direct BRDF
// and the importance-sampled opaque secondary lobe. GGX NDF half-vector
// density is D*NoH, reflection density D*NoH/(4*VoH).
float smithGGXVisibility(float nv,float nl,float a2){
 return .5f/std::max(1e-5f,nl*std::sqrt(nv*nv*(1-a2)+a2)+nv*std::sqrt(nl*nl*(1-a2)+a2));
}
float smithGGXPathWeight(float nv,float nl,float nh,float vh,float a2,float branchProbability){
 if(nv<=0||nl<=0||nh<=0||vh<=0||branchProbability<=0)return 0;
 return 4.f*smithGGXVisibility(nv,nl,a2)*nl*vh/std::max(1e-8f,nh*branchProbability);
}
ThinRT sourceClearRT(int mode,float incidence,float ior,float absorption){
 // Actual R16 closed pane renderer: R is exact single-interface Fresnel, residual
 // 0.2% absorption. Edge's source thin slab R and .035 absorption, clamp opacity.
 auto slab=thinRT(incidence,ior,0.f);float R=mode==5?slab.R/std::max(.0001f,2.f-slab.R):slab.R;
 float op=mode==5?std::clamp(R+absorption*(1.f-R),.001f,1.f):std::clamp(R+absorption,.07f,.98f);
 return {std::min(R,op),1.f-op};
}
struct Scene:World{
 vector<MRFace> faces;vector<MRMat> mats;vector<Texture> tex;float lut[256];RoadOptical road;
 void setup(const string& scene,const string& side,const string& skyFile){mixedAllocationGuard(scene,side);load(scene,"-",skyFile,kMixedFaceLimit);for(int i=0;i<256;i++)lut[i]=linear(i/255.f);
 std::ifstream m(side+"/optical-materials.bin",std::ios::binary),f(side+"/face-info.bin",std::ios::binary);uint32_t info[4];if(!m.read((char*)info,16)||info[0]!=0x324d484b||info[1]>20000||info[2]>4000||info[3]!=tri.size())throw std::runtime_error("material table doesn't describe the scene");mats.resize(info[1]);faces.resize(info[3]);if(!m.read((char*)mats.data(),mats.size()*sizeof(MRMat))||!f.read((char*)faces.data(),faces.size()*sizeof(MRFace))||f.peek()!=EOF)throw std::runtime_error("bad per-face data");for(unsigned i=0;i<info[2];i++){Texture t;uint32_t a[2];if(!m.read((char*)a,8)||!a[0]||!a[1]||a[0]>2048||a[1]>2048)throw std::runtime_error("bad mip shape");t.W=a[0];t.H=a[1];t.rgb.resize(size_t(t.W)*t.H*4);if(!m.read((char*)t.rgb.data(),t.rgb.size()))throw std::runtime_error("texture truncated");tex.emplace_back(std::move(t));}if(m.peek()!=EOF)throw std::runtime_error("trailing surface data");for(auto& x:mats){if(x.alpha<0||x.alpha>6||((x.alpha==5||x.alpha==6)&&(!x.ds||x.ior<1.0001f||x.ior>2.5f||x.reserved<0||x.reserved>.1f||x.maps[0].ix>=0))||(x.alpha==4&&(!x.ds||!std::isfinite(x.ior)||x.ior<1.0001f||x.ior>2.5f||!std::isfinite(x.reserved)||x.reserved<0||x.reserved>32.f||x.metal!=0||x.maps[0].ix>=0)))throw std::runtime_error("invalid tagged thin dielectric");}for(auto& x:mats)for(auto& b:x.maps)if(b.ix< -1||b.ix>=int(tex.size())||(b.uv!=0&&b.uv!=1))throw std::runtime_error("invalid texture slot");for(auto& x:faces)if(x.mi<0||x.mi>=int(mats.size()))throw std::runtime_error("invalid material on geometry");road.load(side+"/road-optical.bin");buildEmitters();}
 static int wrap(int x,int extent,int mode){if(mode==33071)return std::clamp(x,0,extent-1);if(mode==33648){int a=x%(2*extent);if(a<0)a+=2*extent;return a<extent?a:2*extent-1-a;}int a=x%extent;return a<0?a+extent:a;}
 Rgba sample(const MRBinding& bind,const MRFace& f,float u,float v,bool srgb=false)const{if(bind.ix<0)return {unit,1};const auto& t=tex[bind.ix];auto uv=f.uv[bind.uv];float q=1-u-v,U=q*uv[0][0]+u*uv[1][0]+v*uv[2][0],Vv=q*uv[0][1]+u*uv[1][1]+v*uv[2][1];float x=(bind.m[0]*U+bind.m[1]*Vv+bind.m[2])*t.W-.5f,y=(bind.m[3]*U+bind.m[4]*Vv+bind.m[5])*t.H-.5f;int ix=std::floor(x),iy=std::floor(y);float rx=x-ix,ry=y-iy,C[4]={};int xx[2]={wrap(ix,t.W,bind.ws),wrap(ix+1,t.W,bind.ws)},yy[2]={wrap(iy,t.H,bind.wt),wrap(iy+1,t.H,bind.wt)};
 for(int j=0;j<2;j++)for(int i=0;i<2;i++){float k=(j?ry:1-ry)*(i?rx:1-rx);auto p=&t.rgb[4*(yy[j]*t.W+xx[i])];for(int e=0;e<3;e++)C[e]+=k*(srgb?lut[p[e]]:p[e]/255.f);C[3]+=k*(p[3]/255.f);}return {{C[0],C[1],C[2]},C[3]};}
 float alpha(const Hit& h)const{auto& f=faces[h.id];auto& m=mats[f.mi];auto& b=m.maps[0];return sat(m.base[3]*(((1-h.u-h.v)*f.col[0][3]+h.u*f.col[1][3]+h.v*f.col[2][3])/255.f)*(b.ix<0?1.f:sample(b,f,h.u,h.v).a));}
 // Match glTF front-face and alpha-mask intersection semantics inside a single
 // BVH traversal. Reject a candidate, not the ray interval behind it: exact
 // paired opposite source sheets must not be skipped by advancing the origin.
 Hit visible(V o,V d,int skip=-1)const{
  auto inv=[](float a){return 1.f/(std::abs(a)>1e-14f?a:std::copysign(1e-14f,a));};
  V iv{inv(d.x),inv(d.y),inv(d.z)};Hit hit;std::array<int,64> stack;unsigned sp=0;stack[sp++]=0;
  while(sp){auto&n=nodes[stack[--sp]];if(n.box.near(o,iv,hit.t)>=1e29f)continue;
   if(n.l>=0){float l=nodes[n.l].box.near(o,iv,hit.t),r=nodes[n.r].box.near(o,iv,hit.t);
    if(l<r){if(r<1e29f)stack[sp++]=n.r;if(l<1e29f)stack[sp++]=n.l;}
    else{if(l<1e29f)stack[sp++]=n.l;if(r<1e29f)stack[sp++]=n.r;}continue;}
   for(int k=n.b;k<n.e;k++){int id=ord[k];if(id==skip)continue;
    const auto&t=tri[id];const auto&m=mats[faces[id].mi];if(!m.ds&&dot(t.n,d)>=0)continue;
    V q=cross(d,t.f);float det=dot(t.e,q);if(std::abs(det)<1e-11f)continue;float invDet=1.f/det;
    V tv=o-t.a;float u=dot(tv,q)*invDet;if(u<0||u>1)continue;
    V r=cross(tv,t.e);float v=dot(d,r)*invDet;if(v<0||u+v>1)continue;
    float z=dot(t.f,r)*invDet;if(z<=bias*.2f||z>=hit.t||!coverage.covered(id,u,v))continue;
    Hit cand{id,z,u,v};if(m.alpha==1&&alpha(cand)<m.cut)continue;hit=cand;
   }
  }return hit;
 }
 float firstOpaqueRange(V p,V d)const{float dist=0;int skip=-1;for(int j=0;j<32;j++){auto h=visible(p,d,skip);if(h.id<0)return 400;auto& m=mats[faces[h.id].mi];dist+=h.t;if(m.alpha!=3&&m.alpha!=4&&m.alpha!=5&&m.alpha!=6&&(m.alpha!=2||alpha(h)>=.5f))return std::min(400.f,std::max(.018f,dist));p=p+d*(h.t+bias);dist+=bias;skip=h.id;}return std::clamp(dist,.018f,400.f);}
 float direct(V p,V d,int skip)const{float tr=1;for(int i=0;i<36;i++){auto h=visible(p,d,skip);if(h.id<0)return tr;auto& m=mats[faces[h.id].mi];if(m.alpha==3)tr*=sheetT(1,dot(tri[h.id].n,d));else if(m.alpha==4)tr*=thinRT(dot(tri[h.id].n,d),m.ior,m.reserved).T;else if(m.alpha==5||m.alpha==6)tr*=sourceClearRT(m.alpha,dot(tri[h.id].n,d),m.ior,m.reserved).T;else if(m.alpha==2)tr*=1-alpha(h);else return 0; if(tr<.0001f)return 0;p=p+d*(h.t+bias);skip=h.id;}return 0;}
#include "emitter_nee.inc"
 Sur surface(Hit h,V d)const{const auto&t=tri[h.id];const auto&f=faces[h.id];const auto&m=mats[f.mi];const float u=h.u,v=h.v,a=1-u-v;V N{};float C[3];for(int j=0;j<3;j++){float ns=(f.normal[0][j]*a+f.normal[1][j]*u+f.normal[2][j]*v)/127.f;if(j==0)N.x=ns;else if(j==1)N.y=ns;else N.z=ns;C[j]=(f.col[0][j]*a+f.col[1][j]*u+f.col[2][j]*v)/255.f;}
 V authorN=dot(N,N)>.04f?norm(N):t.n;bool back=dot(t.n,d)>0;V ng=back?t.n*(-1):t.n;if(back)N=N*(-1);N=dot(N,N)>.04?norm(N):ng;if(dot(N,d)>=-.001f)N=ng;
 V c=from(C)*from(m.base);auto base=sample(m.maps[0],f,u,v,m.old<0&&m.old!=-2);auto mr=sample(m.maps[1],f,u,v).rgb;
 bool legacy=m.old>=0;float rough=m.rough*mr.y,metal=m.metal*mr.z;
 if(legacy){auto mm=from(m.mean);bool raw=m.tile>=14&&m.tile<=19;auto cal=[&](float sc,float sample,float mn){return linear(std::clamp(raw?sample:(m.tile==0?sc:sc*sample/std::max(.1f,mn)),.008f,1.f));};c={cal(c.x,base.rgb.x,mm.x),cal(c.y,base.rgb.y,mm.y),cal(c.z,base.rgb.z,mm.z)};rough=m.old==4?.37f:std::clamp(mr.z,.32f,.98f);metal=0;}else if(m.old==-2){V q=c*base.rgb;c={linear(std::clamp(q.x,.008f,1.f)),linear(std::clamp(q.y,.008f,1.f)),linear(std::clamp(q.z,.008f,1.f))};}else c=c*base.rgb;
 const auto& bind=m.maps[2];if(bind.ix>=0&&!(legacy&&m.tile==0)){
 V s=sample(bind,f,u,v).rgb*2.f-unit;s.x*=m.ns;s.y*=m.ns;if(legacy)s.z=std::sqrt(std::max(.02f,1-s.x*s.x-s.y*s.y));auto uv=f.uv[bind.uv];float a0=uv[1][0]-uv[0][0],a1=uv[1][1]-uv[0][1],b0=uv[2][0]-uv[0][0],b1=uv[2][1]-uv[0][1];float u1=a0*bind.m[0]+a1*bind.m[1],v1=a0*bind.m[3]+a1*bind.m[4],u2=b0*bind.m[0]+b1*bind.m[1],v2=b0*bind.m[3]+b1*bind.m[4],det=u1*v2-u2*v1;
 if(std::abs(det)>1e-12){V T=(t.e*v2-t.f*v1)*(1.f/det),B=(t.f*u1-t.e*u2)*(1.f/det);T=T-N*dot(T,N);if(dot(T,T)>1e-12&&dot(B,B)>1e-12){T=norm(T);V bt=cross(N,T);B=bt*(dot(bt,B)<0?-1:1);V ns=norm(T*s.x+B*s.y+N*s.z);if(dot(ns,d)<-.001f&&dot(ns,ng)>.012f)N=ns;}}}
 if(road.active&&legacy&&m.tile==1&&authorN.y>.78f){V P=t.a+t.e*u+t.f*v;if(P.y<.6f){road.measure(P,authorN,c,N,rough);if(dot(N,d)>=-.001f||dot(N,ng)<.012f)N=ng;}}
 float f0=legacy?.038f:std::pow((m.ior-1)/(m.ior+1),2);V F0=legacy&&m.old==4?V{.38f,.38f,.38f}*.65f+c*.35f:unit*f0*(1-metal)+c*metal;V tr=m.fol?(legacy?transmit(c):c*.08f):V{};V kd=c*(unit-F0)*(1-metal),em=from(m.em)*sample(m.maps[3],f,u,v,true).rgb;
 return {c,N,ng,em,F0,kd,tr,std::clamp(rough,.045f,1.f),bool(m.unlit)};}
 V trace(V o,V d,Sampler& g,int numDiffuse,int initialSkip=-1,EmissionMIS initial={{},0,false})const{V L{},through=unit;int skip=initialSkip,scatters=0;EmissionMIS last=initial;for(int step=0;step<36;step++){
  auto h=visible(o,d,skip);if(h.id<0)return L+through*sky.at(d);const auto&t=tri[h.id];auto&m=mats[faces[h.id].mi];V P=o+d*h.t;
  if(m.alpha==3){float F=interfaceF(dot(t.n,d)),R=2*F/(1+F);if(g.next()<R){last.active=false;d=d-t.n*(2*dot(t.n,d));}else through=through*.994f;o=P+d*bias;skip=h.id;continue;}
  if(m.alpha==4||m.alpha==5||m.alpha==6){
   V n=dot(d,t.n)<0?t.n:t.n*(-1.f),Vw=d*(-1.f);float nv=std::max(.001f,dot(n,Vw));
   auto rt=m.alpha==4?thinRT(dot(n,Vw),m.ior,m.reserved):sourceClearRT(m.alpha,dot(n,Vw),m.ior,m.reserved);float choice=g.next();
   if(choice>=rt.R+rt.T)return L; // absorption, no fictitious diffuse
   if(choice<rt.R){last.active=false;
    // Macro exact slab reflectance; effective source-rough GGX lobe. Runtime
    // uses the same R * prefiltered GGX/DFG, straight transmission (no rough volume).
    float r=std::clamp(m.rough,.045f,1.f),a2=r*r*r*r,u=g.next(),phi=TAU*g.next(),ct=std::sqrt((1-u)/(1+(a2-1)*u)),st=std::sqrt(std::max(0.f,1-ct*ct));
    Basis b(n);V H=norm(n*ct+(b.x*std::cos(phi)+b.y*std::sin(phi))*st);float vh=dot(Vw,H);
    d=H*(2*vh)-Vw;float no=dot(n,d);if(vh<=0||no<=0)return L;
    // Height-correlated Smith visibility (same macro-R policy as runtime).
    float joint=.5f/std::max(1e-8f,no*std::sqrt(nv*nv*(1-a2)+a2)+nv*std::sqrt(no*no*(1-a2)+a2));
    through=through*(4.f*joint*no*vh/std::max(1e-8f,ct));
   }
   o=P+d*bias;skip=h.id;continue;
  }
  if(m.alpha==2&&g.next()>=alpha(h)){o=P+d*bias;skip=h.id;continue;}
  auto s=surface(h,d);if(s.unlit)return L+through*s.c*radianceScale;float ew=last.active?misPower(last.pdf,emitterPdf(h.id,last.P,P)):1.f;L=L+through*s.em*(radianceScale*ew);V n=s.n,ng=s.ng,Vw=d*(-1.f);float nv=std::max(.001f,dot(n,Vw)),aa=s.rough*s.rough,a2=aa*aa;V sd=sb.dir(g.next(),g.next(),std::tan(discRadius));float nl=std::max(0.f,dot(n,sd));
  auto fr=[&](float vh){return s.F0+(unit-s.F0)*std::pow(1-sat(vh),5.f);};
  if(nl>0&&dot(ng,sd)>0){V H=norm(Vw+sd);float nh=std::max(0.f,dot(n,H)),dn=nh*nh*(a2-1)+1,D=a2/(PI*std::max(1.e-12f,dn*dn)),vis=smithGGXVisibility(nv,nl,a2);V v=s.kd+fr(dot(Vw,H))*(PI*D*vis);L=L+through*(sunOverPi*v)*(nl*direct(P+ng*bias,sd,h.id));}
  if(lum(s.tr)>0.f&&dot(ng,sd)<0){L=L+through*s.tr*sunOverPi*(std::max(0.f,-dot(n,sd))*direct(P-ng*bias,sd,h.id));}
  // Continue to the next event for up to numDiffuse reflections. A missed last
  // ray contributes the physically visible sky; a hit at the cap emits only.
  float spec=std::max(.0001f,lum(fr(nv))),diff=std::max(.0001f,lum(s.kd)),trans=std::max(0.f,lum(s.tr)),total=spec+diff+trans;
  float ps=std::clamp(spec/total,.05f,.97f),pt=(1-ps)*trans/(diff+trans),pd=1-ps-pt;
  auto le=sampleEmitter(P,ng,h.id,g);
  if(le.pdf>0&&le.tr>0){
   V f{};float cosine=0;float nl=dot(n,le.d);
   if(nl>0&&dot(ng,le.d)>0){
    V H=norm(Vw+le.d);float nh=std::max(0.f,dot(n,H)),dn=nh*nh*(a2-1)+1,D=a2/(PI*std::max(1.e-12f,dn*dn)),vis=smithGGXVisibility(nv,nl,a2);
    f=s.kd*(1.f/PI)+fr(dot(Vw,H))*(D*vis);cosine=nl;
   }else if(lum(s.tr)>0.f&&dot(ng,le.d)<0){f=s.tr*(1.f/PI);cosine=std::max(0.f,-dot(n,le.d));}
   float bp=mixedPdf(n,ng,Vw,le.d,ps,pd,pt,a2),w=(scatters+1>=numDiffuse)?1.f:misPower(le.pdf,bp);
   L=L+through*le.L*f*(cosine*le.tr*w/le.pdf);
  }
  float which=g.next();bool tx=false;
  if(which<ps){float u=g.next(),phi=TAU*g.next(),ct=std::sqrt((1-u)/(1+(a2-1)*u)),st=std::sqrt(std::max(0.f,1-ct*ct));Basis b(n);V H=norm(n*ct+(b.x*std::cos(phi)+b.y*std::sin(phi))*st);float vh=dot(Vw,H);d=H*(2*vh)-Vw;float no=dot(n,d);if(vh<=0||no<=0||dot(ng,d)<=0)break;through=through*fr(vh)*smithGGXPathWeight(nv,no,ct,vh,a2,ps);}
  else if(which<ps+pd){d=Basis(n).dir(g.next(),g.next());if(dot(ng,d)<=0)break;through=through*s.kd*(1.f/pd);}else{d=Basis(ng*(-1.f)).dir(g.next(),g.next());through=through*s.tr*(1.f/pt);tx=true;}
  last={P,mixedPdf(n,ng,Vw,d,ps,pd,pt,a2),true};o=P+ng*(tx?-bias:bias);skip=h.id;if(++scatters>=numDiffuse){float tsky=direct(o,d,skip);return L+through*sky.at(d)*tsky;}if(scatters>2){float rr=std::min(.95f,std::max(.10f,std::max({through.x,through.y,through.z})));if(g.next()>rr)break;through=through*(1/rr);}
 }return L;}
 // Receiver cosine sample + one physical emitter NEE sample. No receiver
 // material/reflectance or direct sun; output is incident E/pi. Both
 // estimators share complementary MIS weights at emitter first hits.
 V incidentSample(V P,V Ng,V N,V d,Sampler&traceRng,Sampler&lightRng,int skip,float offset=.0015f)const{
  V L{};auto light=sampleEmitter(P,Ng,skip,lightRng);
  if(light.pdf>0&&light.tr>0&&dot(Ng,light.d)>0){float c=std::max(0.f,dot(N,light.d)),p=c/PI;L=L+light.L*(p*light.tr*misPower(light.pdf,p)/light.pdf);}
  float p=std::max(0.f,dot(N,d))/PI;
  if(p>0&&dot(Ng,d)>0)L=L+trace(P+Ng*offset,d,traceRng,4,skip,{P,p,true});
  return L;
 }
};
