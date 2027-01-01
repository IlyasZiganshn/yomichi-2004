#define main yomichi_transport_cli
#include "transport.cpp"
#undef main
#include <iomanip>
int main(int argc,char**argv){try{
 if(argc<2)return 2;std::cout<<std::setprecision(10);
 for(int i=1;i<argc;i++){configureLightingProfile(string(argv[i])+"/capture-sky.bin");std::cout<<sun.x<<" "<<sun.y<<" "<<sun.z<<" "<<sunOverPi.x<<" "<<sunOverPi.y<<" "<<sunOverPi.z<<" "<<discRadius<<" "<<radianceScale<<"\n";}
 return 0;}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}
