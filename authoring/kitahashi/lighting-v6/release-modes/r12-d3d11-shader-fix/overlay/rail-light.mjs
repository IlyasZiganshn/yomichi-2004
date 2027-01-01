// Separate moving-rail optical volume. No change to the 32 house/window or 51 district rough-probe layers.
export const railLightGLSL=`
uniform highp sampler2DArray yRailEnv;uniform highp sampler2DArray yRailSun;uniform float yRailK[40];
vec3 yRailKnotPair(float s){int l=0,h=39;for(int i=0;i<6;i++){int m=(l+h)/2;if(s<yRailK[m])h=m;else l=m;}int b=min(39,l+1);return vec3(float(l),float(b),clamp((s-yRailK[l])/max(yRailK[b]-yRailK[l],.01),0.,1.));}
vec3 yRailBin(float s,vec3 direction,int k){vec3 ab=yRailKnotPair(s);vec2 uv=yLatlong(normalize(direction));return mix(textureLod(yRailEnv,vec3(uv,ab.x*6.+float(k)),0.).rgb,textureLod(yRailEnv,vec3(uv,ab.y*6.+float(k)),0.).rgb,ab.z);}
vec3 railDiffuse(float s,vec3 worldNormal){return yRailBin(s,worldNormal,5);}
vec3 railRadiance(float s,vec3 worldDirection,float r){float t=r<=.30?(r-.08)/.22:1.+(r-.30)/.23;t=clamp(t,0.,4.);vec3 ab=yRailKnotPair(s);vec2 uv=yLatlong(normalize(worldDirection));float k=floor(t),j=min(k+1.,4.);
 vec3 a=mix(textureLod(yRailEnv,vec3(uv,ab.x*6.+k),0.).rgb,textureLod(yRailEnv,vec3(uv,ab.x*6.+j),0.).rgb,t-k);
 vec3 b=mix(textureLod(yRailEnv,vec3(uv,ab.y*6.+k),0.).rgb,textureLod(yRailEnv,vec3(uv,ab.y*6.+j),0.).rgb,t-k);return mix(a,b,ab.z);}
vec4 yRailCenter(float s){float sg=s<0.?-1.:1.,t=max(0.,abs(s)-34.),ang=min(t/150.,.959931089),b=max(0.,t-150.*.959931089),c=cos(ang),a=sin(ang);return vec4(t>0.?sg*(34.+150.*a+b*c):s,-29.95+sg*(150.*(1.-c)+b*a),c,a);}
float railSunVisibility(float s,vec3 P){vec4 rail=yRailCenter(s);float n=dot(P.xz-rail.xy,vec2(-rail.w,rail.z)),ix=clamp((s+175.)*2.,0.,700.),iy=clamp((n+1.8)/3.6*10.,0.,10.),iz=clamp((P.y-.139)/5.5*12.,0.,12.);vec2 uv=(vec2(ix,iy)+.5)/vec2(701.,11.);float k=floor(iz);return mix(textureLod(yRailSun,vec3(uv,k),0.).r,textureLod(yRailSun,vec3(uv,min(k+1.,12.)),0.).r,fract(iz));}
float railSunVisibility(float s){vec4 c=yRailCenter(s);return railSunVisibility(s,vec3(c.x,2.52,c.y));}
`;
export async function loadRailLighting(g,bytes,program,U){
 const [raw,sun]=await Promise.all([bytes('rolling/rail-field.bin.gz'),bytes('rolling/rail-sun-volume.bin.gz')]);
 const d=new DataView(raw),u=new DataView(sun),W=d.getUint32(4,true),H=d.getUint32(8,true),K=d.getUint32(12,true),A=u.getUint32(4,true),B=u.getUint32(8,true),C=u.getUint32(12,true),off=16+4*K;
 if(d.getUint32(0,true)!==0x314c5259||u.getUint32(0,true)!==0x31565259||W!==64||H!==32||K!==40||raw.byteLength!==off+W*H*K*6*8||A!==701||B!==11||C!==13||sun.byteLength!==16+A*B*C)throw Error('Неверный формат освещения железной дороги');
 function make(arr,w,h,l,internal,type,format,wrap){let t=g.createTexture();g.bindTexture(g.TEXTURE_2D_ARRAY,t);g.texImage3D(g.TEXTURE_2D_ARRAY,0,internal,w,h,l,0,format,type,arr);for(let [n,v]of [[g.TEXTURE_MIN_FILTER,g.LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,wrap],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D_ARRAY,n,v);return t;}
 const obs=make(new Uint16Array(raw,off),W,H,K*6,g.RGBA16F,g.HALF_FLOAT,g.RGBA,g.REPEAT);
 const saved=g.getParameter(g.UNPACK_ALIGNMENT);g.pixelStorei(g.UNPACK_ALIGNMENT,1);
 const vis=make(new Uint8Array(sun,16),A,B,C,g.R8,g.UNSIGNED_BYTE,g.RED,g.CLAMP_TO_EDGE);g.pixelStorei(g.UNPACK_ALIGNMENT,saved);
 const knots=new Float32Array(raw,16,K);return{bind(p){g.activeTexture(g.TEXTURE14);g.bindTexture(g.TEXTURE_2D_ARRAY,obs);g.uniform1i(U(p,'yRailEnv'),14);g.activeTexture(g.TEXTURE15);g.bindTexture(g.TEXTURE_2D_ARRAY,vis);g.uniform1i(U(p,'yRailSun'),15);g.uniform1fv(U(p,'yRailK[0]'),knots);}};
}
