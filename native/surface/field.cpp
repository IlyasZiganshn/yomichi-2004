#define main yomichi_base_main
#include "../transport.cpp"
#undef main
// Resample incident diffuse energy/spatial variation on large architectural faces at the actual receiving point.
// Direct sunlight remains in the normal real-time shadow pass, and is never added to the primary receiver's indirect field here.
int main(int argc,char**argv){if(argc!=7)return 2;World w;w.load(argv[1],argv[2],argv[3]);vector<Out> front(w.tri.size()),back;std::ifstream fi(argv[4],std::ios::binary);if(!fi.read((char*)front.data(),front.size()*sizeof(Out))||fi.peek()!=EOF)return 3;vector<int> bi(w.tri.size(),-1);for(int i=0;i<(int)w.tri.size();i++)if(w.tri[i].valid&&w.tri[i].kind==2){bi[i]=(int)back.size();back.emplace_back();}std::ifstream fb(string(argv[4])+".leafback.f32",std::ios::binary);if(!back.empty()&&(!fb.read((char*)back.data(),sizeof(Out)*back.size())||fb.peek()!=EOF))return 4;
 const int S=14,K=112;vector<uint32_t> ids;
 for(int i=0;i<(int)w.tri.size();i++){auto&t=w.tri[i];float area=.5f*std::sqrt(dot(cross(t.e,t.f),cross(t.e,t.f)));V c=t.c;if(!t.valid||t.kind==1||t.kind==2||area<.95f||area>250.f||c.y>6.5f||c.y<-.07f||c.x< -21.5f||c.x>16.f||c.z< -73.f||c.z>27.f)continue;ids.push_back(i);}
 vector<V> buf(ids.size()*S*S);parallel(ids.size(),6,[&](int ti){int id=ids[ti];auto&t=w.tri[id];V N=t.n;Basis basis(N);V dir[K];
 // Identical low-discrepancy direction set on coplanar neighbours: estimator noise does not follow triangle topology.
 for(int j=0;j<K;j++)dir[j]=basis.dir((j+.5f)/K,fract(ri(j)+.38467f));
 for(int iy=0;iy<S;iy++)for(int ix=0;ix<S;ix++){float u=ix/float(S-1),v=iy/float(S-1);if(u+v>1){u=1-u;v=1-v;}
  // 2mm inset only around the patch boundary prevents self-intersections on shared slab edges.
  V p=t.a+t.e*(.00035f+.99895f*u)+t.f*(.00035f+.99895f*v)+N*.0015f,L{};
  for(int j=0;j<K;j++){V d=dir[j];auto ev=w.ray(p,d,id);V li=w.sky.at(d);
   if(ev.id>=0){int k=ev.id;auto&z=w.tri[k];bool b=dot(z.n,d)>0;li={};if(!b||bi[k]>=0){V n=b?z.n*(-1):z.n;auto&h=b?back[bi[k]]:front[k];auto&hf=h.indirect;auto surf=w.maps.at(z,k,ev.u,ev.v,n);
      // A single static field contains four previous diffuse transport orders; evaluating the local incoming hemisphere removes per-face diagonals.
      float nl=std::max(0.f,dot(surf.n,sun)),vs=0;if(nl>0){V pd=ev.p+n*.0015f;vs=w.sf(pd,sun,k);}
      li=surf.rho*(hf+sunOverPi*(nl*vs));if(bi[k]>=0){auto&o=b?front[k]:back[bi[k]];li=li+transmit(z.rho)*(o.indirect+sunOverPi*(std::max(0.f,-dot(n,sun))*o.visibility));}}}
   L=L+li*ev.through;}buf[size_t(ti)*S*S+iy*S+ix]=L*(1.f/K);}});
 std::ofstream o(argv[5],std::ios::binary);uint32_t header[]={0x32534659,(uint32_t)w.tri.size(),(uint32_t)ids.size(),S};o.write((char*)header,16);o.write((char*)ids.data(),4*ids.size());o.write((char*)buf.data(),sizeof(V)*buf.size());
 std::ofstream meta(argv[6]);meta<<"{\"triangles\":"<<w.tri.size()<<",\"receivers\":"<<ids.size()<<",\"sitesPerTriangle\":"<<S*S<<",\"directionsPerSite\":"<<K<<",\"directionsTotal\":"<<(ids.size()*S*S*K)<<",\"bouncedSourceOrders\":4}";return 0;}
