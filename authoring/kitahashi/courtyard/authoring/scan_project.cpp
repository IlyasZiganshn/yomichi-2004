// Orthographic atlas projection of the supplied photogrammetry, including per-pixel winning scan depth.
#include <algorithm>
#include <cmath>
#include <cstdint>
extern "C" void photo(int nt,const float*pos,const float*uv,const int*indices,const unsigned char*im,int iw,int ih,unsigned char*out,float*depth,int w,int h){
for(int j=0;j<nt;j++){int i0=indices[3*j],i1=indices[3*j+1],i2=indices[3*j+2];auto p=pos+3*i0,q=pos+3*i1,r=pos+3*i2;float d=(q[1]-r[1])*(p[0]-r[0])+(r[0]-q[0])*(p[1]-r[1]);if(fabs(d)<1.e-7)continue;int xa=std::max(0,(int)floor(std::min({p[0],q[0],r[0]}))),xb=std::min(w-1,(int)ceil(std::max({p[0],q[0],r[0]})));int ya=std::max(0,(int)floor(std::min({p[1],q[1],r[1]}))),yb=std::min(h-1,(int)ceil(std::max({p[1],q[1],r[1]})));
for(int y=ya;y<=yb;y++)for(int x=xa;x<=xb;x++){float X=x+.5f,Y=y+.5f;float a=((q[1]-r[1])*(X-r[0])+(r[0]-q[0])*(Y-r[1]))/d,b=((r[1]-p[1])*(X-r[0])+(p[0]-r[0])*(Y-r[1]))/d,c=1-a-b;if(a<0||b<0||c<0)continue;float z=a*p[2]+b*q[2]+c*r[2];if(z<=depth[y*w+x])continue;float U=a*uv[2*i0]+b*uv[2*i1]+c*uv[2*i2],V=a*uv[2*i0+1]+b*uv[2*i1+1]+c*uv[2*i2+1];int ix=(int)((U-floor(U))*iw)%iw,iy=(int)((V-floor(V))*ih)%ih;auto bgr=im+3*(iy*iw+ix);auto dest=out+4*(y*w+x);std::copy(bgr,bgr+3,dest);dest[3]=255;depth[y*w+x]=z;}
}}
