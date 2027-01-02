import {PROFILE} from './lighting-profile.mjs?v=r59physical';
import {loadNightSkyCube,nightSkyDisplayGLSL} from './night-sky-cube.mjs?v=r59physical';
export {nightSkyDisplayGLSL};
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
export const meterFS=`// Night camera-only exposure: actual geometry coverage alpha, not a lighting tint.
// All material, Lambertian/GGX, lamp energy and astronomical sky remain scene-linear.
in vec2 uv;out vec4 outEV;uniform sampler2D scene;uniform sampler2D lastEV;uniform float dt;uniform int firstReading;uniform vec2 viewUV;
const float baseEV=16.980091203725,lo=-28.980091203725,hi=12.000000000000,skyRefEV=11.184231920505;const int NB=128;
void main(){
 float hist[NB],mom[NB];for(int i=0;i<NB;i++){hist[i]=0.;mom[i]=0.;}
 float geomWeight=0.,skyWeight=0.,skyLogSum=0.;
 for(int y=0;y<11;y++)for(int x=0;x<15;x++){
  vec2 q=(vec2(float(x),float(y))+.5)/vec2(15.,11.),d=(q-.5)*2.;float w=.14+.86*exp(-1.9*dot(d,d));
  vec4 c=textureLod(scene,q*viewUV,0.);float l=log2(clamp(dot(max(vec3(0.),c.rgb),vec3(.2126,.7152,.0722)),exp2(lo),exp2(hi)));
  // MSAA or transparent surfaces contribute actual fractional coverage.
  // The sky itself is alpha=0 only in HDR atmosphere; final display alpha stays 1.
  float g=w*clamp(c.a,0.,1.),s=w-g;int k=int(clamp(floor((l-lo)*3.123467914302),0.,127.000000000000));hist[k]+=g;mom[k]+=l*g;geomWeight+=g;skyWeight+=s;
  // Meter sky background, not the tiny astronomical point sources. Allow natural
  // airglow gradient and true background brightness; stars remain unchanged in output.
  skyLogSum+=s*min(l,-baseEV+1.5);
 }
 float skyLog=skyWeight>.001?skyLogSum/skyWeight:-baseEV;
 float skyEV=clamp(min(log2(0.018000000000)-skyLog,skyRefEV+.5),-7.019908796275,22.980091203725);
 float cum=0.,rw=0.,sum=0.,q90=hi,q95=hi;bool first90=true,first95=true;
 for(int k=0;k<NB;k++){float a=cum;cum+=hist[k];float v=hist[k]>.000001?mom[k]/hist[k]:lo+(float(k)+.5)*0.320156962529;float w=max(0.,min(cum,geomWeight*.85)-max(a,geomWeight*.15));rw+=w;sum+=v*w;
  if(cum>=geomWeight*.90&&first90){q90=v;first90=false;}if(cum>=geomWeight*.95&&first95){q95=v;first95=false;}}
 float meanLog=rw>.001?sum/rw:skyLog;
 // Photographic middle gray is 18%; don't bias toward an enormous fully-dark
 // sky gain when a substantial part of the view is an actually illuminated street.
 // 90th geometry percentile preserves broad material/road highlights, 95th leaves
 // headroom for local luminaires. Tiny bulbs may still legitimately approach white.
 float geomEV=geomWeight>.001?min(min(log2(0.180000000000)-meanLog,log2(0.800000000000)-q90),log2(4.000000000000)-q95):skyEV;
 // No illuminated/exposure-free overlay: one global camera. Closed rooms remain
 // dark if their physical luminance falls below the fully dark-adapted sky reference.
 geomEV=min(geomEV,skyEV);float skyFraction=skyWeight/max(geomWeight+skyWeight,.001);float skyFocus=smoothstep(.55,.90,skyFraction);
 float target=clamp(mix(geomEV,skyEV,skyFocus),-7.019908796275,22.980091203725);
 vec2 b=textureLod(lastEV,vec2(.5),0.).rg;float prev=(b.x+b.y/255.)*30.000000000000+(-7.019908796275);float delta=target-prev;
 // Physically inspired rapid light adaptation, slower dark adaptation. Actual
 // foreground exposure crosses gradually to the global sky exposure as the eye looks up.
 float tau=delta<0.?.22:2.0;float speed=1.-exp(-clamp(dt,0.,4.)/tau);float current=firstReading!=0?target:abs(delta)<.018?prev:prev+delta*speed;
 float t=clamp((current-(-7.019908796275))/30.000000000000,0.,1.);float top=floor(t*255.)/255.;outEV=vec4(top,(t-top)*255.,clamp((target-(-7.019908796275))/30.000000000000,0.,1.),clamp((mix(meanLog,skyLog,skyFocus)-lo)/(hi-lo),0.,1.));
}
`;
export async function loadOptics(g,bytes,program,II,full,displayManifest=null){
 const [j,raw,skyBytes]=await Promise.all([fetch('probe.json').then(r=>{if(!r.ok)throw Error('Отсутствует описание отражений');return r.json()}),bytes('probe.bin.gz'),bytes('sky-angular.bin.gz')]);
 if(j.positions.length>32||new Uint8Array(raw).byteLength!==8*j.width*j.height*j.positions.length)throw Error('Неверные размеры HDR-отражений');
 if(skyBytes.byteLength!==96*48*8)throw Error('Неверный формат дневного неба');
 const skyTex=g.createTexture();g.bindTexture(g.TEXTURE_2D,skyTex);g.texImage2D(g.TEXTURE_2D,0,g.RGBA16F,96,48,0,g.RGBA,g.HALF_FLOAT,new Uint16Array(skyBytes));
 for(let[k,v]of [[g.TEXTURE_MIN_FILTER,g.LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,g.REPEAT],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D,k,v);
 let displaySky=skyTex;
 const nightDisplay=PROFILE.kind==='night'?await loadNightSkyCube(g,PROFILE,'f218bf26b86790b7ee884dc56f10f750e72b177542051b2b7ec3f4abe6b79c5d'):null;
 if(displayManifest&&!nightDisplay){
  if(displayManifest!=='sky-display.json')throw Error('Invalid display sky path');
  const r=await fetch(displayManifest);if(!r.ok)throw Error('Missing measured HDR daylight');
  const j=await r.json(),w=j.width,h=j.height;
  if(j.encoding!=='rgba16f-linear'||j.bin!=='sky-display.bin.gz'||!Number.isInteger(w)||!Number.isInteger(h)||w<1||h<1||w>g.getParameter(g.MAX_TEXTURE_SIZE)||h>g.getParameter(g.MAX_TEXTURE_SIZE))throw Error('Invalid display sky metadata');
  const raw=await bytes(j.bin);if(raw.byteLength!==w*h*8)throw Error('Invalid display sky size');
  displaySky=g.createTexture();g.bindTexture(g.TEXTURE_2D,displaySky);g.texImage2D(g.TEXTURE_2D,0,g.RGBA16F,w,h,0,g.RGBA,g.HALF_FLOAT,new Uint16Array(raw));g.generateMipmap(g.TEXTURE_2D);
  for(let [k,v]of [[g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,g.REPEAT],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D,k,v);
 }
 const probe=g.createTexture();g.bindTexture(g.TEXTURE_2D_ARRAY,probe);g.texStorage3D(g.TEXTURE_2D_ARRAY,1+Math.floor(Math.log2(Math.max(j.width,j.height))),g.RGBA16F,j.width,j.height,j.positions.length);
 g.texSubImage3D(g.TEXTURE_2D_ARRAY,0,0,0,0,j.width,j.height,j.positions.length,g.RGBA,g.HALF_FLOAT,new Uint16Array(raw));g.generateMipmap(g.TEXTURE_2D_ARRAY);
 for(let[k,v]of [[g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,g.REPEAT],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D_ARRAY,k,v);
 let m=program(g,full,II+meterFS),ft=g.createFramebuffer(),idx=0,rt=[],firstReading=true,eyeSeconds=0,eyeFrames=0,eyeLast=0;
 let e=((16.980091203725)-(-7.019908796275))/30.000000000000,q=Math.floor(e*255);
 for(let i=0;i<2;i++){let t=g.createTexture();g.bindTexture(g.TEXTURE_2D,t);g.texImage2D(g.TEXTURE_2D,0,g.RGBA8,1,1,0,g.RGBA,g.UNSIGNED_BYTE,new Uint8Array([q,Math.round((e*255-q)*255),0,255]));for(let p of [g.TEXTURE_MIN_FILTER,g.TEXTURE_MAG_FILTER])g.texParameteri(g.TEXTURE_2D,p,g.NEAREST);rt.push(t);}
 return {nightSkyStats:()=>nightDisplay?.stats()||null,bindSky(p,display=false){if(display&&nightDisplay){nightDisplay.bind(p);return;}g.activeTexture(g.TEXTURE7);g.bindTexture(g.TEXTURE_2D,display?displaySky:skyTex);g.uniform1i(g.getUniformLocation(p,'yAngularSky'),7);},bind(p){this.bindSky(p);g.activeTexture(g.TEXTURE6);g.bindTexture(g.TEXTURE_2D_ARRAY,probe);g.uniform1i(g.getUniformLocation(p,'yProbe'),6);g.uniform3fv(g.getUniformLocation(p,'yPrPos[0]'),j.positions.flat());g.uniform1i(g.getUniformLocation(p,'yPrCount'),j.positions.length);},
 meter(scene,dt,viewUV=[1,1]){g.disable(g.BLEND);g.disable(g.DEPTH_TEST);g.bindVertexArray(null);g.bindFramebuffer(g.FRAMEBUFFER,ft);g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,rt[1-idx],0);g.viewport(0,0,1,1);g.useProgram(m);g.activeTexture(g.TEXTURE4);g.bindTexture(g.TEXTURE_2D,scene);g.uniform1i(g.getUniformLocation(m,'scene'),4);g.uniform2fv(g.getUniformLocation(m,'viewUV'),viewUV);g.activeTexture(g.TEXTURE5);g.bindTexture(g.TEXTURE_2D,rt[idx]);g.uniform1i(g.getUniformLocation(m,'lastEV'),5);eyeLast=Math.min(4,Math.max(0,dt));eyeSeconds+=eyeLast;eyeFrames++;g.uniform1f(g.getUniformLocation(m,'dt'),dt);g.uniform1i(g.getUniformLocation(m,'firstReading'),firstReading?1:0);firstReading=false;g.drawArrays(g.TRIANGLES,0,3);idx=1-idx;g.bindFramebuffer(g.FRAMEBUFFER,null);},
 // Explicit diagnostics only: never block a regular frame or download HDR pixels.
 readMeter(){let prev=g.getParameter(g.FRAMEBUFFER_BINDING),v=new Uint8Array(4);g.bindFramebuffer(g.FRAMEBUFFER,ft);g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,rt[idx],0);g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,v);g.bindFramebuffer(g.FRAMEBUFFER,prev);let ev=(v[0]/255+v[1]/65025)*30.000000000000+(-7.019908796275);return {eyeSeconds,eyeFrames,eyeLast,ev,relativeEV:ev-(16.980091203725),targetEV:v[2]/255*30.000000000000+(-7.019908796275),sceneMeanY:Math.pow(2,v[3]/255*40.980091203725+(-28.980091203725)),absoluteGain:Math.pow(2,ev)};},
 bindMeter(p){g.activeTexture(g.TEXTURE5);g.bindTexture(g.TEXTURE_2D,rt[idx]);g.uniform1i(g.getUniformLocation(p,'meter'),5);}};
}
