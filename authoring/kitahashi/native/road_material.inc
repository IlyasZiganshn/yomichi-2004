// Exact world-space measured road material from the V5 day-road.mjs contract.
// Shader source SHA 3f7975e935efc7e0ae4f11a111ccbd3bf430e0ec47f8f7dc132e075b19fd31c1
// Same original full-resolution texels/sRGB sampling, utility trench, normals,
// roughness, source coordinates and civil channels. Offline rays have no screen
// derivatives: use the shader's physically fixed .012 m seam floor at LOD0.
struct RoadOptical{
 bool active=false;std::array<vector<uint8_t>,5> maps;std::array<float,256> toLinear;static constexpr int W=1024;
 void load(const string&p){std::ifstream f(p,std::ios::binary);if(!f)return;uint32_t h[4];if(!f.read((char*)h,16)||h[0]!=0x35524459u||h[1]!=W||h[2]!=W||h[3]!=5)throw std::runtime_error("Wrong measured-road ABI");for(auto&v:maps){v.resize(W*W*4);if(!f.read((char*)v.data(),v.size()))throw std::runtime_error("Road texture truncated");}if(f.peek()!=EOF)throw std::runtime_error("Extra road bytes");for(int i=0;i<256;i++)toLinear[i]=linear(i/255.f);active=true;}
 static V mix(V a,V b,float f){return a*(1-f)+b*f;}static float mix(float a,float b,float f){return a*(1-f)+b*f;}
 static float smooth(float a,float b,float v){float f=std::clamp((v-a)/(b-a),0.f,1.f);return f*f*(3-2*f);}
 V sample(int k,float u,float v)const{float x=u*W-.5f,y=v*W-.5f;int ix=int(std::floor(x)),iy=int(std::floor(y));float fx=x-ix,fy=y-iy;V out{};for(int j=0;j<2;j++)for(int i=0;i<2;i++){int a=((ix+i)%W+W)%W,b=((iy+j)%W+W)%W;const auto*t=maps[k].data()+4*(size_t(b)*W+a);float f=(i?fx:1-fx)*(j?fy:1-fy);V c=k<2?V{toLinear[t[0]],toLinear[t[1]],toLinear[t[2]]}:V{t[0]/255.f,t[1]/255.f,t[2]/255.f};out=out+c*f;}return out;}
 void measure(V P,V geom,V& C,V& N,float& roughness)const{
  float X=P.x,Y=-P.z;V age=sample(4,std::clamp((P.x+23.f)/46.f,.0005f,.9995f),std::clamp((P.z+76.f)/112.f,.0005f,.9995f));float U4=X*.25f+.17f,V4=Y*.25f+.56f,U3=(X*.986f-Y*.167f)/3.f+.23f,V3=(X*.167f+Y*.986f)/3.f+.33f;
  float edge=(age.x-.5f)*1.5f,fx=.012f,cut=1.f-smooth(-fx,fx,edge),seal=1.f-smooth(.008f,.018f+fx,std::abs(edge));V ng=norm(geom);if(ng.y<0)ng=ng*(-1);V tangent=norm(V{1,0,0}-ng*ng.x),bitangent=norm(cross(ng,tangent));
  auto layer=[&](float u4,float v4,float u3,float v3,V& color,V& n,float& r){V c4=sample(0,u4,v4),c3=sample(1,u3,v3),n4=sample(2,u4,v4),n3=sample(3,u3,v3);V a{n4.x*2-1,n4.y*2-1,0},b{n3.x*2-1,n3.y*2-1,0};b={.986f*b.x+.167f*b.y,-.167f*b.x+.986f*b.y,0};V micro=mix(a,b,age.y)*.88f;color=mix(c4*.72f,c3*.95f,age.y)*mix(.90f,1.10f,age.z);n=norm(tangent*micro.x+bitangent*micro.y+ng*std::sqrt(std::max(.12f,1-dot(micro,micro))));r=mix(n4.z,n3.z,age.y);};
  V dry,asphaltN,patchDry,patchN;float rough,patchRough;layer(U4,V4,U3,V3,dry,asphaltN,rough);layer(U4+.439f,V4+.237f,U3+.271f,V3+.613f,patchDry,patchN,patchRough);patchDry=patchDry*.88f;dry=mix(dry,patchDry,cut);dry=mix(dry,dry*.72f,seal*.60f);C=dry;N=norm(mix(asphaltN,patchN,cut));roughness=std::clamp(mix(mix(rough,patchRough,cut),.53f,seal),.32f,.98f);
 }
};
