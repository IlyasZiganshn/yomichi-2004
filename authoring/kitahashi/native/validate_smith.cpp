// Physical GGX secondary throughput unit proof: actual native helper,
// independent Cook-Torrance BRDF/PDF and white furnace. No scene tracing.
#define main yomichi_transport_cli
#include "../../../native/transport.cpp"
#undef main
#include "mixed_bsdf.inc"
double directBRDF(double nv,double nl,double nh,double vh,double a2,double F0){
 double denominator=nh*nh*(a2-1)+1,D=a2/(double(PI)*std::max(1e-12,denominator*denominator));
 double V=.5/std::max(1e-5,nl*std::sqrt(nv*nv*(1-a2)+a2)+nv*std::sqrt(nl*nl*(1-a2)+a2));
 double F=F0+(1-F0)*std::pow(1-std::clamp(vh,0.,1.),5);
 return D*V*F;
}
double gridIntegral(float r,float nv,double F0){
 double a2=std::pow(double(r),4);V view{std::sqrt(std::max(0.f,1-nv*nv)),nv,0};
 constexpr int MU=384,AZ=768;double sum=0;
 for(int y=0;y<MU;y++){double nl=(y+.5)/MU,rad=std::sqrt(1-nl*nl);
  for(int x=0;x<AZ;x++){double ph=double(TAU)*(x+.5)/AZ;double lx=rad*std::cos(ph),lz=rad*std::sin(ph);double hx=view.x+lx,hy=nv+nl,hz=lz,hlen=std::sqrt(hx*hx+hy*hy+hz*hz);double nh=std::max(0.,hy/hlen),vh=(view.x*hx+nv*hy)/hlen;sum+=directBRDF(nv,nl,nh,vh,a2,F0)*nl;}}
 return sum*double(TAU)/(MU*AZ);
}
int main(){
 try{constexpr int S=65536;double maxIdentity=0,maxFurnace=0,maxQuad=0;int rows=0,quad=0;V N{0,1,0};
 for(float rough:{.045f,.08f,.16f,.35f,.6f,1.f})for(float nv:{.02f,.1f,.3f,.6f,1.f}){
  float a2=rough*rough*rough*rough;V Vw{std::sqrt(std::max(0.f,1-nv*nv)),nv,0};Basis basis(N);
  double white=0,diel=0;unsigned kept=0;
  for(uint32_t k=0;k<S;k++){
   float u=(k+.5f)/S,phi=TAU*ri(k),ct=std::sqrt((1-u)/(1+(a2-1)*u)),st=std::sqrt(std::max(0.f,1-ct*ct));V H=norm(N*ct+(basis.x*std::cos(phi)+basis.y*std::sin(phi))*st);
   float vh=dot(Vw,H);V d=H*(2*vh)-Vw;float nl=dot(N,d);if(vh<=0||nl<=0)continue;
   float W=smithGGXPathWeight(nv,nl,ct,vh,a2,1.f);double den=double(ct)*ct*(double(a2)-1.0)+1.0,D=double(a2)/(double(PI)*std::max(1e-12,den*den)),pdf=D*ct/(4*vh);
   double ref=directBRDF(nv,nl,ct,vh,a2,1)*nl/pdf;maxIdentity=std::max(maxIdentity,std::abs(W-ref)/std::max(.001,ref));white+=W;diel+=W*(.038+.962*std::pow(1-std::clamp(vh,0.f,1.f),5));kept++;
  }
  white/=S;diel/=S;maxFurnace=std::max(maxFurnace,white);rows++;if(rough>=.35f&&(nv==.3f||nv==1.f)){double ref=gridIntegral(rough,nv,.038);double error=std::abs(diel-ref)/std::max(.001,ref);maxQuad=std::max(maxQuad,error);quad++;}
 }
 if(maxIdentity>3e-5||maxFurnace>1.02||maxQuad>.03)throw std::runtime_error("correlated Smith energy/PDF proof failed "+std::to_string(maxIdentity)+" "+std::to_string(maxFurnace)+" "+std::to_string(maxQuad));
 std::cout<<"Native correlated Smith: "<<rows<<" rough/view pairs × "<<S<<" deterministic samples; max BRDF/PDF relative error "<<maxIdentity<<"; white-furnace max "<<maxFurnace<<"; "<<quad<<" independent hemisphere grids max dielectric integral relative error "<<maxQuad<<'\n';return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}
}
