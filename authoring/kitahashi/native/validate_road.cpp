#define main yomichi_transport_cli
#include "../../../native/transport.cpp"
#undef main
#include "mixed_bsdf.inc"
int main(int argc,char**argv){if(argc!=3)return 2;RoadOptical r;r.load(argv[1]);if(!r.active)return 3;std::ifstream f(argv[2]);V P,N;while(f>>P.x>>P.y>>P.z>>N.x>>N.y>>N.z){V C{};float rough=0.;r.measure(P,N,C,N,rough);std::cout.precision(8);std::cout<<C.x<<' '<<C.y<<' '<<C.z<<' '<<N.x<<' '<<N.y<<' '<<N.z<<' '<<rough<<'\n';}return 0;}
