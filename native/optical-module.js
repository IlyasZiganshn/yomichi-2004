// Two explicit optical passes. (1) Real angular HDR radiance and range from local BVH probes.
// (2) GPU photographic metering, no CPU readback or framebuffer-dependent JS clock.
export const skyGLSL = `
uniform highp sampler2D yAngularSky;
vec3 ySky(vec3 d){
 float phi=fract(atan(d.z,d.x)*.1591549431+1.);
 vec2 skyUV=vec2(phi,clamp(d.y,0.,1.));
 // Longitude is periodic. Implicit derivatives of fract/atan jump by a
 // whole panorama at the wrap seam, selecting a visibly wrong coarse mip.
 // Shortest circular finite differences exactly preserve derivatives away
 // from that seam and remain correct at the atan branch and REPEAT border.
 vec2 gx=dFdx(skyUV),gy=dFdy(skyUV);
 gx.x-=round(gx.x);gy.x-=round(gy.x);
 return textureGrad(yAngularSky,skyUV,gx,gy).rgb;
}
`;
export const probeGLSL = `
uniform highp sampler2DArray yProbe;uniform vec3 yPrPos[32];uniform int yPrCount;
vec2 yLatlong(vec3 d){return vec2(fract(atan(d.z,d.x)*.1591549431+.5),asin(clamp(d.y,-1.,1.))*.3183098862+.5);}
vec3 yTraceLocal(vec3 P,vec3 R,float rough,int idx){
 vec3 D=normalize(R),delta=P-yPrPos[idx],lookup=D;
 for(int i=0;i<2;i++){float r=textureLod(yProbe,vec3(yLatlong(lookup),float(idx)),0.).a;if(r>120.)break;
  float b=dot(delta,D),c=dot(delta,delta)-r*r,h=b*b-c;
  if(h<.005)break;float t=-b+sqrt(h);if(t<.035)break;
  lookup=normalize(delta+D*t);
 }
 return textureLod(yProbe,vec3(yLatlong(lookup),float(idx)),rough*rough*4.).rgb;
}
vec3 yReflection(vec3 P,vec3 R,float rough){int a=0,b=0;float d0=1e15,d1=1e15;
 for(int k=0;k<32;k++){if(k>=yPrCount)break;vec3 dr=P-yPrPos[k];float dsq=dot(dr,dr);
 if(dsq<d0){d1=d0;b=a;d0=dsq;a=k;}else if(dsq<d1){d1=dsq;b=k;}}
 vec3 r0=yTraceLocal(P,R,rough,a);if(yPrCount<2)return r0;
 // Keep two local captures continuous where cells meet; blend weights depend on metres.
 float blend=exp(-max(d1-d0,0.)*.19);return (r0+blend*yTraceLocal(P,R,rough,b))/(1.+blend);
}
vec3 yWindowReflection(vec3 p,vec3 v,vec3 n,float r){return yReflection(p,reflect(-v,n),r);}
`;
export const meterFS = `in vec2 uv;out vec4 outEV;uniform sampler2D scene;uniform sampler2D lastEV;uniform float dt;
float decodeEV(float b){return exp2(b*7.-4.);}
void main(){
 float wsum=0.,logs=0.;
 // The central ellipse favours the field of interest, not the brightest sky pixel.
 for(int y=0;y<7;y++){for(int x=0;x<9;x++){vec2 q=(vec2(x,y)+.5)/vec2(9.,7.);vec2 off=(q-.5)*2.;
  float w=exp(-2.2*dot(off,off));vec3 c=max(vec3(0.),texture(scene,q).rgb);
  float yL=clamp(dot(c,vec3(.2126,.7152,.0722)),.002,12.);logs+=w*log2(yL);wsum+=w;}}
 float target=clamp(log2(.25)-logs/wsum,-2.8,1.25);float old=texture(lastEV,vec2(.5)).r*7.-4.;
 float rate=target<old?2.2:.85;float current=mix(old,target,1.-exp(-clamp(dt,0.,.25)*rate));
 // RGBA8 high+low byte encoding eliminates quantization freeze near target.
 float u=clamp((current+4.)/7.,0.,1.);float c=floor(u*255.)/255.,rem=(u-c)*255.;outEV=vec4(c,rem,0.,1.);
}`.replace('float old=texture(lastEV,vec2(.5)).r*7.-4.;','vec2 prev=texture(lastEV,vec2(.5)).rg;float old=(prev.x+prev.y/255.)*7.-4.;');
export async function loadOptics(g,bytes,program,II,full){
 const [j,raw,skyBytes]=await Promise.all([fetch('probe.json').then(r=>{if(!r.ok)throw Error('Отсутствует описание отражений');return r.json()}),bytes('probe.bin.gz'),bytes('sky-angular.bin.gz')]);
 if(j.positions.length>32||new Uint8Array(raw).byteLength!==8*j.width*j.height*j.positions.length)throw Error('Неверные размеры HDR-отражений');
 if(skyBytes.byteLength!==96*48*8)throw Error('Неверный формат дневного неба');
 const skyTex=g.createTexture();g.bindTexture(g.TEXTURE_2D,skyTex);g.texImage2D(g.TEXTURE_2D,0,g.RGBA16F,96,48,0,g.RGBA,g.HALF_FLOAT,new Uint16Array(skyBytes));
 for(let[k,v]of [[g.TEXTURE_MIN_FILTER,g.LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,g.REPEAT],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D,k,v);
 const probe=g.createTexture();g.bindTexture(g.TEXTURE_2D_ARRAY,probe);g.texStorage3D(g.TEXTURE_2D_ARRAY,1+Math.floor(Math.log2(Math.max(j.width,j.height))),g.RGBA16F,j.width,j.height,j.positions.length);
 g.texSubImage3D(g.TEXTURE_2D_ARRAY,0,0,0,0,j.width,j.height,j.positions.length,g.RGBA,g.HALF_FLOAT,new Uint16Array(raw));g.generateMipmap(g.TEXTURE_2D_ARRAY);
 for(let[k,v]of [[g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,g.REPEAT],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D_ARRAY,k,v);
 let m=program(g,full,II+meterFS),ft=g.createFramebuffer(),idx=0,rt=[];
 let e=(Math.log2(.82)+4)/7,q=Math.floor(e*255);
 for(let i=0;i<2;i++){let t=g.createTexture();g.bindTexture(g.TEXTURE_2D,t);g.texImage2D(g.TEXTURE_2D,0,g.RGBA8,1,1,0,g.RGBA,g.UNSIGNED_BYTE,new Uint8Array([q,Math.round((e*255-q)*255),0,255]));for(let p of [g.TEXTURE_MIN_FILTER,g.TEXTURE_MAG_FILTER])g.texParameteri(g.TEXTURE_2D,p,g.NEAREST);rt.push(t);}
 return {bindSky(p){g.activeTexture(g.TEXTURE7);g.bindTexture(g.TEXTURE_2D,skyTex);g.uniform1i(g.getUniformLocation(p,'yAngularSky'),7);},bind(p){this.bindSky(p);g.activeTexture(g.TEXTURE6);g.bindTexture(g.TEXTURE_2D_ARRAY,probe);g.uniform1i(g.getUniformLocation(p,'yProbe'),6);g.uniform3fv(g.getUniformLocation(p,'yPrPos[0]'),j.positions.flat());g.uniform1i(g.getUniformLocation(p,'yPrCount'),j.positions.length);},
 meter(scene,dt){g.disable(g.BLEND);g.disable(g.DEPTH_TEST);g.bindVertexArray(null);g.bindFramebuffer(g.FRAMEBUFFER,ft);g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,rt[1-idx],0);g.viewport(0,0,1,1);g.useProgram(m);g.activeTexture(g.TEXTURE4);g.bindTexture(g.TEXTURE_2D,scene);g.uniform1i(g.getUniformLocation(m,'scene'),4);g.activeTexture(g.TEXTURE5);g.bindTexture(g.TEXTURE_2D,rt[idx]);g.uniform1i(g.getUniformLocation(m,'lastEV'),5);g.uniform1f(g.getUniformLocation(m,'dt'),dt);g.drawArrays(g.TRIANGLES,0,3);idx=1-idx;g.bindFramebuffer(g.FRAMEBUFFER,null);},
 bindMeter(p){g.activeTexture(g.TEXTURE5);g.bindTexture(g.TEXTURE_2D,rt[idx]);g.uniform1i(g.getUniformLocation(p,'meter'),5);}};
}
