// Two separately sampled RGB arrays: sRGB base color and tangent normal XY/roughness.
// Sampling matches the browser's per-class base-color correction rather than multiplying by baked shadows.
struct Shaded{V rho,n;float rough;int kind;};
struct SurfUV {float uv[6],tile,kind;};
struct Maps {int w=0,h=0,n=0;vector<V> means;vector<uint8_t> bytes;vector<SurfUV> uv;
void read(const string&p,size_t cnt){if(p.empty())return;std::ifstream f(p+"/sample-colors.bin",std::ios::binary),u(p+"/sample-uv.f32",std::ios::binary);uint32_t a[4];if(!f.read((char*)a,16)||a[0]!=0x314c4f43||a[1]>2048||a[2]>2048||a[3]>128)throw std::runtime_error("invalid texture input");w=a[1];h=a[2];n=a[3];means.resize(n);bytes.resize(size_t(w)*h*3*n*2);uv.resize(cnt);if(!f.read((char*)means.data(),n*12)||!f.read((char*)bytes.data(),bytes.size())||!u.read((char*)uv.data(),cnt*sizeof(SurfUV))||f.peek()!=EOF||u.peek()!=EOF)throw std::runtime_error("wrong UV/texture sidecar length");}
V tex(int t,int ch,float u,float v)const{float x=fract(u)*w-.5f,y=fract(v)*h-.5f;int i=std::floor(x),j=std::floor(y);float fx=x-i,fy=y-j;i=(i+w)%w;j=(j+h)%h;const uint8_t*base=bytes.data()+size_t(t*2+ch)*w*h*3;
 auto get=[&](int X,int Y){const uint8_t*p=base+(size_t(Y%h)*w+(X%w))*3;return V{float(p[0])/255,float(p[1])/255,float(p[2])/255};};return (get(i,j)*(1-fx)+get(i+1,j)*fx)*(1-fy)+(get(i,j+1)*(1-fx)+get(i+1,j+1)*fx)*fy;}
Shaded at(const Tri&t,int i,float u,float v,V N)const{Shaded s{t.rho,N,.78f,t.kind};if(uv.empty())return s;const auto&p=uv[i];int tile=int(p.tile);s.kind=int(p.kind);if(tile==0||tile>=n)return s;
 float U=p.uv[0]*(1-u-v)+p.uv[2]*u+p.uv[4]*v, Vv=p.uv[1]*(1-u-v)+p.uv[3]*u+p.uv[5]*v;auto c=tex(tile,0,U,Vv),z=tex(tile,1,U,Vv),m=means[tile];
 auto srgb=[](float x){return x<=.0031308f?x*12.92f:1.055f*std::pow(x,1.f/2.4f)-.055f;};
 auto cal=[&](float orig,float sample,float mean){return linear(std::clamp(srgb(orig)*sample/std::max(.1f,mean),.008f,1.f));};
 s.rho={cal(t.rho.x,c.x,m.x),cal(t.rho.y,c.y,m.y),cal(t.rho.z,c.z,m.z)};
 float u1=p.uv[2]-p.uv[0],v1=p.uv[3]-p.uv[1],u2=p.uv[4]-p.uv[0],v2=p.uv[5]-p.uv[1],det=u1*v2-u2*v1;s.rough=std::clamp(z.z,.32f,.98f);
 if(std::abs(det)>1e-7){auto T=(t.e*v2-t.f*v1)*(1.f/det);T=T-N*dot(N,T);if(dot(T,T)>1e-12){T=norm(T);auto B=norm(cross(N,T))*(det>0?1.f:-1.f);float mx=(z.x*2-1)*.64f,my=(z.y*2-1)*.64f;s.n=norm(T*mx+B*my+N*std::sqrt(std::max(.02f,1-mx*mx-my*my)));}}
 return s;}
};
