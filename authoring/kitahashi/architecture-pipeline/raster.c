#include <stdint.h>
#include <math.h>
void tri(int W,int H,float*z,uint8_t*out,const float*P,const float*N,const float*UV,const int*I,int T,const uint8_t*tex,int tw,int th,const float*C){
 for(int k=0;k<T;k++,I+=3){int a=I[0],b=I[1],c=I[2];const float*p=P+3*a,*q=P+3*b,*r=P+3*c;
 float den=(q[0]-p[0])*(r[1]-p[1])-(r[0]-p[0])*(q[1]-p[1]);if(fabsf(den)<0.001f)continue;
 int x0=fmaxf(0,floorf(fminf(p[0],fminf(q[0],r[0])))),x1=fminf(W-1,ceilf(fmaxf(p[0],fmaxf(q[0],r[0]))));
 int y0=fmaxf(0,floorf(fminf(p[1],fminf(q[1],r[1])))),y1=fminf(H-1,ceilf(fmaxf(p[1],fmaxf(q[1],r[1]))));
 for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float X=x+.5f-p[0],Y=y+.5f-p[1],v=(X*(r[1]-p[1])-(r[0]-p[0])*Y)/den,w=((q[0]-p[0])*Y-X*(q[1]-p[1]))/den,u=1.f-v-w;if(u<0||v<0||w<0)continue;
 float depth=u*p[2]+v*q[2]+w*r[2];int s=y*W+x;if(depth<=z[s])continue;
 float U=u*UV[2*a]+v*UV[2*b]+w*UV[2*c],V=u*UV[2*a+1]+v*UV[2*b+1]+w*UV[2*c+1];
 int xx=(int)((U-floorf(U))*tw),yy=(int)((V-floorf(V))*th);xx=(xx>=tw?tw-1:xx);yy=(yy>=th?th-1:yy);const uint8_t*t=tex+4*(yy*tw+xx);if(t[3]<100)continue;
 float li=.63f+.36f*fmaxf(0.,(N[a*3]*u+N[b*3]*v+N[c*3]*w)*.45f+(N[a*3+1]*u+N[b*3+1]*v+N[c*3+1]*w)*.72f+(N[a*3+2]*u+N[b*3+2]*v+N[c*3+2]*w)*.48f);
 z[s]=depth;for(int l=0;l<3;l++)out[3*s+l]=(uint8_t)fmin(255,t[l]*C[l]*li);
 }}
}
