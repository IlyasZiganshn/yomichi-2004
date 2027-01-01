// Included ONLY as Scene members in the optional native emitter-NEE overlay.
// Real source emissive triangle areas, bounded exact proposal, no invented point light.
struct Emitter{int face;float area,weight;double cumulative;std::array<int,3> cell;};
struct EmitterCell{vector<int> ids;vector<double> cdf;double total=0;};
struct LocalEmitterProposal{vector<const EmitterCell*> cells;vector<double> cdf;double total=0;};
struct LightSample{V d{},L{};float pdf=0,tr=0;};
vector<Emitter> emitters;vector<int> emitterByFace;
std::map<std::array<int,3>,EmitterCell> emitterCells;
std::map<std::array<int,3>,LocalEmitterProposal> localEmitters;
double totalEmitterWeight=0;
static std::array<int,3> emitterCell(V p){return {int(std::floor(p.x/8)),int(std::floor(p.y/8)),int(std::floor(p.z/8))};}
void buildEmitters(){
 for(size_t i=0;i<tri.size();i++){
  const auto&t=tri[i];const auto&m=mats[faces[i].mi];float y=lum(from(m.em));if(!t.valid||m.alpha!=0||m.unlit||y<=0)continue;
  float area=.5f*std::sqrt(dot(cross(t.e,t.f),cross(t.e,t.f))),weight=area*y*(m.ds?2.f:1.f);
  if(!(area>0&&weight>0&&std::isfinite(weight)))continue;
  if(emitters.size()>=100000)throw std::runtime_error("actual emissive triangle budget exceeded");
  auto key=emitterCell(t.c);totalEmitterWeight+=weight;int id=int(emitters.size());emitters.push_back({int(i),area,weight,totalEmitterWeight,key});
  auto&c=emitterCells[key];c.ids.push_back(id);c.total+=weight;c.cdf.push_back(c.total);
 }
 if(emitters.empty())return;emitterByFace.assign(tri.size(),-1);
 for(size_t i=0;i<emitters.size();i++)emitterByFace[emitters[i].face]=int(i);
 // One cached locality lookup per ray event, not a new local list per ray.
 for(const auto&z:emitterCells){const auto&k=z.first;const auto&v=z.second;
  for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++)for(int c=-1;c<=1;c++){
   auto&q=localEmitters[{k[0]+a,k[1]+b,k[2]+c}];q.cells.push_back(&v);q.total+=v.total;q.cdf.push_back(q.total);
  }
 }
}
double emitterFaceProbability(const Emitter&e,V P)const{
 auto key=emitterCell(P);auto it=localEmitters.find(key);if(it==localEmitters.end())return e.weight/totalEmitterWeight;
 bool near=true;for(int i=0;i<3;i++)near&=std::abs(key[i]-e.cell[i])<=1;
 return .2*e.weight/totalEmitterWeight+(near?.8*e.weight/it->second.total:0.);
}
float emitterPdf(int face,V fromP,V target)const{
 if(emitterByFace.empty()||face<0||size_t(face)>=emitterByFace.size())return 0;int idx=emitterByFace[face];if(idx<0)return 0;
 const auto&e=emitters[idx];V q=target-fromP;float d2=dot(q,q);if(d2<1e-12f)return 0;V d=q*(1/std::sqrt(d2));const auto&t=tri[face];const auto&m=mats[faces[face].mi];float c=-dot(t.n,d);if(m.ds)c=std::abs(c);if(c<=1e-6f)return 0;
 return float(emitterFaceProbability(e,fromP)*d2/(e.area*c));
}
float segmentEmitter(V P,V Ng,V target,int current,int lightFace)const{
 V q=target-P;float d2=dot(q,q);if(d2<1e-10f)return 0;V d=q*(1.f/std::sqrt(d2));V p=P+Ng*(dot(Ng,d)>0?bias:-bias);
 q=target-p;float total=std::sqrt(dot(q,q));d=q*(1/std::max(1e-9f,total));float tr=1,travel=0;int skip=current;
 for(int i=0;i<36;i++){
  auto h=visible(p,d,skip);if(h.id<0)return 0;float at=travel+h.t;
  if(h.id==lightFace&&std::abs(at-total)<std::max(.003f,total*1e-5f))return tr;
  if(at>=total-.001f)return 0;const auto&m=mats[faces[h.id].mi];
  if(m.alpha==3)tr*=sheetT(1,dot(tri[h.id].n,d));else if(m.alpha==4)tr*=thinRT(dot(tri[h.id].n,d),m.ior,m.reserved).T;else if(m.alpha==5||m.alpha==6)tr*=sourceClearRT(m.alpha,dot(tri[h.id].n,d),m.ior,m.reserved).T;else if(m.alpha==2)tr*=1-alpha(h);else return 0;
  if(tr<1e-5f)return 0;p=p+d*(h.t+bias);travel=at+bias;skip=h.id;
 }return 0;
}
LightSample sampleEmitter(V P,V Ng,int current,Sampler&g)const{
 if(emitters.empty())return {};int idx;auto key=emitterCell(P);auto it=localEmitters.find(key);
 if(it!=localEmitters.end()&&g.next()<.8f){
  const auto&q=it->second;size_t c=std::min(size_t(std::lower_bound(q.cdf.begin(),q.cdf.end(),g.next()*q.total)-q.cdf.begin()),q.cells.size()-1);
  const auto&v=*q.cells[c];size_t j=std::min(size_t(std::lower_bound(v.cdf.begin(),v.cdf.end(),g.next()*v.total)-v.cdf.begin()),v.ids.size()-1);idx=v.ids[j];
 }else{
  double s=g.next()*totalEmitterWeight;idx=int(std::min(size_t(std::lower_bound(emitters.begin(),emitters.end(),s,[](const Emitter&a,double b){return a.cumulative<b;})-emitters.begin()),emitters.size()-1));
 }
 const auto&e=emitters[idx];if(e.face==current)return {};const auto&t=tri[e.face];const auto&f=faces[e.face];const auto&m=mats[f.mi];
 float s=std::sqrt(g.next()),v=g.next(),u=s*(1-v),b=s*v;V Q=t.a+t.e*u+t.f*b,D=Q-P;float d2=dot(D,D);if(d2<=1e-10f)return {};D=D*(1/std::sqrt(d2));
 float pdf=emitterPdf(e.face,P,Q);if(pdf<=0||!std::isfinite(pdf))return {};
 V Le=from(m.em)*sample(m.maps[3],f,u,b,true).rgb*radianceScale;if(lum(Le)<=0)return {};
 float tr=segmentEmitter(P,Ng,Q,current,e.face);return {D,Le,pdf,tr};
}
static float misPower(float a,float b){double x=a,y=b;return x>0?float(x*x/(x*x+y*y)):0;}
static float mixedPdf(V N,V Ng,V Vw,V d,float ps,float pd,float pt,float a2){
 float nl=dot(N,d);
 if(dot(Ng,d)<=0)return pt*std::max(0.f,-dot(Ng,d))/PI;
 if(nl<=0)return 0;V H=norm(Vw+d);float vh=dot(Vw,H),nh=std::max(0.f,dot(N,H)),den=nh*nh*(a2-1)+1;
 float D=a2/(PI*std::max(1e-12f,den*den));return pd*nl/PI+(vh>0?ps*D*nh/(4*vh):0);
}
