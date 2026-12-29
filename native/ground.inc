// World-space solar visibility atlas for the dry control section. Coordinates and meters specified below.
void ground(const World&w,const string&p,int W,int H,int samples,int threads){
 struct Pix{uint8_t vis=0,h=0;}; bool court=std::getenv("YOMI_SUN_COURT")!=nullptr;bool district=std::getenv("YOMI_SUN_DISTRICT")!=nullptr;bool lane=std::getenv("YOMI_SUN_LANE")!=nullptr||district;if(lane)court=true;int layers=lane?4:(court?2:1);float zn=court?-52.f:-26.f,dz=court?34.f:42.f;vector<Pix> out(size_t(W)*H*layers);
 parallel(H*layers,threads,[&](int row){for(int x=0;x<W;x++){
  int layer=row/H,sy=row%H;float x0=layer<2?-6.f:layer==2?(district?-21.f:-18.f):-2.f,xlen=layer<2?12.f:(district&&layer==2?19.f:16.f),z0=layer<2?zn+dz*layer:-72.f,zlen=layer<2?dz:35.f;
  V o{x0+xlen*(x+.5f)/W,.46f,z0+zlen*(sy+.5f)/H},down{0,-1,0};int ig=-1;
  for(int hop=0;hop<15;hop++){auto h=w.intersect(o,down,ig);if(h.id<0)break;auto&t=w.tri[h.id];V s=o+down*h.t;
    if(s.y<-.16f)break;
    bool valid=t.kind==0&&t.n.y>.82f;
    if(!w.maps.uv.empty()){const int tile=int(w.maps.uv[h.id].tile);valid=valid&&(tile==1||tile==6||tile==7);}
    if(valid){float vis=0;Basis b(sun);float offs=rnd(0x87e9f445u+uint32_t(row*W+x));for(int k=0;k<samples;k++){V d=b.dir((k+.5f)/samples,fract(ri(k)+offs),std::tan(discRadius));vis+=w.sf(s+t.n*bias,d,h.id);}
     out[size_t(row)*W+x]={uint8_t(std::round(255*vis/samples)),uint8_t(1+std::clamp(int(std::round((s.y+.16f)*254/.62f)),0,254))};break;}
    o=s+down*bias;ig=h.id;
  }
 }});
 std::ofstream f(p,std::ios::binary);uint32_t head[3]={district?0x354e5553u:lane?0x344e5553u:court?0x324e5553u:0x314e5553u,uint32_t(W),uint32_t(H)};f.write((char*)head,12);if(!f.write((char*)out.data(),out.size()*2))throw std::runtime_error("failed to write ground sun field");
}
