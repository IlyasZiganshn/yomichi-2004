// True local captured light, preintegrated with a rough GGX distribution; Fresnel/Smith split-sum weights.
export const roughGLSL=`
uniform highp sampler2DArray yRough;uniform highp sampler2D yDFG;uniform int yNrough;
vec3 yLayer(int loc,float t,vec2 uv){float low=floor(t);vec3 a=textureLod(yRough,vec3(uv,float(loc*5)+low),0.).rgb,b=textureLod(yRough,vec3(uv,float(loc*5)+min(low+1.,4.)),0.).rgb;return mix(a,b,fract(t));}
int yStreetIndex(int i){return i>6?22+(i-7)*2:2*i;}
vec3 yRoughLightSide(vec3 P,vec3 N,vec3 G,vec3 V,float nv,float rough,vec3 F0){
 vec2 uv=yLatlong(reflect(-V,N));float t=clamp((rough-.32)/.165,0.,4.);vec3 Li;
 // Ordered, actual capture positions every six metres (two sides); four separate building volumes use their own pairs.
 vec3 roomSide=P+G*.012;
 int room=-1;float z0=0.,z1=1.;
 if(roomSide.y<3.15&&roomSide.y>-.1){
 if(roomSide.x>3.77&&roomSide.x<9.39&&roomSide.z>3.28&&roomSide.z<11.37){room=14;z0=5.9;z1=9.25;}
 if(roomSide.x< -3.71&&roomSide.x> -8.69&&roomSide.z> -5.52&&roomSide.z<.69){room=16;z0=-3.8;z1=-.7;}
 if(roomSide.x< -4.22&&roomSide.x> -8.80&&roomSide.z>2.89&&roomSide.z<11.40){room=18;z0=5.05;z1=9.1;}
 if(roomSide.x>3.29&&roomSide.x<7.99&&roomSide.z> -9.96&&roomSide.z< -4.18){room=20;z0=-8.1;z1=-5.5;}
 if(yNrough>22){
 if(roomSide.x< -6.45&&roomSide.x> -10.46&&roomSide.z> -37.91&&roomSide.z< -31.90){room=28;z0=-33.3;z1=-36.1;}
 if(roomSide.x>6.56&&roomSide.x<9.99&&roomSide.z> -37.48&&roomSide.z< -32.05){room=30;z0=-33.5;z1=-35.2;}
 if(roomSide.x> -4.58&&roomSide.x<1.07&&roomSide.z> -48.49&&roomSide.z< -43.7){room=32;z0=-45.25;z1=-46.3;}
 }
 }
 if(room>=0)Li=mix(yLayer(room,t,uv),yLayer(room+1,t,uv),smoothstep(0.,1.,(P.z-z0)/(z1-z0)));
 else{
 int last=yNrough>=34?9:6;float iz=clamp((11.-P.z)/6.,0.,float(last));int zi=int(floor(iz));int i=yStreetIndex(zi),j=yStreetIndex(min(zi+1,last));float bx=smoothstep(-1.2,1.2,P.x);
 Li=mix(mix(yLayer(i,t,uv),yLayer(i+1,t,uv),bx),mix(yLayer(j,t,uv),yLayer(j+1,t,uv),bx),fract(iz));
 }
 if(yNrough>=43&&room<0){
 const vec2 loc[9]=vec2[9](vec2(3.35,-46.5),vec2(2.15,-52.1),vec2(1.75,-57.5),vec2(0,-61.5),vec2(-5.5,-62.),vec2(-10.8,-61.),vec2(-13.05,-55.2),vec2(-12.9,-47.2),vec2(-11.2,-40.35));
 float edge=max(smoothstep(43.,48.,-P.z),smoothstep(5.,9.,-P.x)*smoothstep(34.,39.,-P.z));
 if(edge>0.){int i0=0,i1=1;float dd=1e8,d1=1e8;for(int i=0;i<9;i++){vec2 de=P.xz-loc[i];float d=dot(de,de);if(d<dd){i1=i0;d1=dd;i0=i;dd=d;}else if(d<d1){i1=i;d1=d;}}
 // Two actual nearby lane probes plus the base street transition; distances use metres.
 float k=exp(-.12*max(0.,d1-dd));vec3 a=yLayer(i0+34,t,uv),b=yLayer(i1+34,t,uv);Li=mix(Li,(a+b*k)/(1.+k),edge);}
 }
 if(yNrough==51){
 if(roomSide.y<3.12&&roomSide.x> -20.12&&roomSide.x< -15.53&&roomSide.z> -62.39&&roomSide.z< -56.93)Li=mix(yLayer(43,t,uv),yLayer(44,t,uv),smoothstep(-60.95,-57.9,P.z));
 if(roomSide.y<2.94&&roomSide.x> -5.43&&roomSide.x<.93&&roomSide.z> -70.65&&roomSide.z< -64.67)Li=yLayer(45,t,uv);
 if(roomSide.y>=2.82&&roomSide.y<4.78&&roomSide.x> -8.70&&roomSide.x< -4.09&&roomSide.z> -5.485&&roomSide.z<.675)Li=yLayer(46,t,uv);
 if(roomSide.y>=3.22&&roomSide.y<5.04&&roomSide.x> -8.75&&roomSide.x< -6.11&&roomSide.z>4.375&&roomSide.z<11.045)Li=yLayer(47,t,uv);
 if(roomSide.y>=2.97&&roomSide.y<5.24&&roomSide.x> -10.36&&roomSide.x< -6.51&&roomSide.z> -37.78&&roomSide.z< -32.16)Li=yLayer(48,t,uv);
 if(roomSide.y>=2.91&&roomSide.y<5.2&&roomSide.x> -4.37&&roomSide.x<.96&&roomSide.z> -48.46&&roomSide.z< -43.23)Li=yLayer(49,t,uv);
 if(roomSide.y>=2.9&&roomSide.y<5.1&&roomSide.x> -9.18&&roomSide.x< -5.33&&roomSide.z> -10.&&roomSide.z< -6.46)Li=yLayer(50,t,uv);
 }
 vec2 ab=textureLod(yDFG,vec2(nv,rough),0.).rg;return Li*(F0*ab.x+ab.y);
}
// Dormant imported legacy fallback ABI; active district shader removes this.
// Native production calls the explicit geometric normal side variant.
vec3 yRoughLight(vec3 P,vec3 N,vec3 V,float nv,float rough,vec3 F0){return yRoughLightSide(P,N,N,V,nv,rough,F0);}`;
export async function loadRough(g,bytes){let [s,t]=await Promise.all([bytes('rough-ibl.bin.gz'),bytes('dc-ggx.bin.gz')]);
let q=new DataView(s),q2=new DataView(t),w=q.getUint32(4,true),h=q.getUint32(8,true),l=q.getUint32(12,true),n=q2.getUint32(4,true);
if(q.getUint32(0,true)!==0x31474959||q2.getUint32(0,true)!==0x31434759||(l!==110&&l!==170&&l!==215&&l!==255)||s.byteLength!==16+w*h*l*8||t.byteLength!==12+n*n*4)throw Error('Неверные данные отражений GGX');
let lin=(tar,wrap)=>{for(let[k,v]of [[g.TEXTURE_MIN_FILTER,g.LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,wrap],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(tar,k,v);};
let env=g.createTexture();g.bindTexture(g.TEXTURE_2D_ARRAY,env);g.texImage3D(g.TEXTURE_2D_ARRAY,0,g.RGBA16F,w,h,l,0,g.RGBA,g.HALF_FLOAT,new Uint16Array(s,16));lin(g.TEXTURE_2D_ARRAY,g.REPEAT);
let lut=g.createTexture();g.bindTexture(g.TEXTURE_2D,lut);g.texImage2D(g.TEXTURE_2D,0,g.RG16F,n,n,0,g.RG,g.HALF_FLOAT,new Uint16Array(t,12));lin(g.TEXTURE_2D,g.CLAMP_TO_EDGE);
return{bind(p){g.uniform1i(g.getUniformLocation(p,'yNrough'),l/5);g.activeTexture(g.TEXTURE11);g.bindTexture(g.TEXTURE_2D_ARRAY,env);g.uniform1i(g.getUniformLocation(p,'yRough'),11);g.activeTexture(g.TEXTURE12);g.bindTexture(g.TEXTURE_2D,lut);g.uniform1i(g.getUniformLocation(p,'yDFG'),12);}};
}
