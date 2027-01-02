import {directRadiance,indirectRadiance,dielectricSlab} from '../lighting-reference.mjs';
const norm=v=>{const d=Math.hypot(...v);return v.map(x=>x/d)};
const row=(v,w)=>[...v,w];
const cases=[];
for(const roughness of [.045,.20,.56,.93])for(const metal of [0,.35,1])for(const angle of [0,.45,1.2]){
 const baseColor=[.31,.52,.17],f0=.04,N=[0,1,0],V=norm([Math.sin(angle),Math.cos(angle),0]),L=norm([-.38,.92,.09]);
 const sun=[5.1,4.8,4.2],visibility=angle===1.2?0:.63,diffuseProbe=[.6,.8,1.2],diffuseMeasured=[.18,.23,.39],measuredCoverage=metal===.35?.65:1,materialAO=.28,specularRadiance=[.03,.02,.01],specularVisibility=.42,ior=1.52,opticalDepth=.12;
 const expected=[directRadiance({baseColor,metallic:metal,roughness,f0},N,V,L,sun,visibility),
   indirectRadiance({baseColor,metallic:metal,f0,diffuseProbe,diffuseMeasured,measuredCoverage,materialAO,specularRadiance,specularVisibility}),
   Object.values(dielectricSlab(Math.cos(angle),ior,opticalDepth))];
 cases.push({input:[row(baseColor,metal),row(N,roughness),row(V,f0),row(L,visibility),row(sun,0),row(diffuseProbe,measuredCoverage),row(diffuseMeasured,materialAO),row(specularRadiance,specularVisibility),[Math.cos(angle),ior,opticalDepth,0]].flat(),expected});
}
function compare(flat){
 let maxAbsolute=0,maxRelative=0,failures=[];
 for(let i=0;i<cases.length;i++)for(let j=0;j<3;j++)for(let k=0;k<3;k++){
  const measured=flat[i*12+j*4+k],expected=cases[i].expected[j][k],error=Math.abs(measured-expected);
  maxAbsolute=Math.max(maxAbsolute,error);maxRelative=Math.max(maxRelative,error/Math.max(Math.abs(expected),.0001));
  if(!Number.isFinite(measured)||error>Math.max(.00003,Math.abs(expected)*.005))failures.push({sample:i,pass:j,channel:k,expected,measured,error});
 }
 return {passed:failures.length===0,caseCount:cases.length,channels:cases.length*9,maxAbsolute,maxRelative,failures};
}
async function webgpu(){
 if(!navigator.gpu)return {status:'BLOCKED',reason:'WebGPU API unavailable'};
 const adapter=await navigator.gpu.requestAdapter();if(!adapter)return {status:'BLOCKED',reason:'No WebGPU adapter'};
 const device=await adapter.requestDevice();let diagnostic=[];
 try{
  const src=await (await fetch('../material-lighting.wgsl')).text();
  const extra=`
@group(0) @binding(0) var<storage,read> data: array<vec4f>;
@group(0) @binding(1) var<storage,read_write> result: array<vec4f>;
@compute @workgroup_size(32)
fn main(@builtin(global_invocation_id) gid: vec3u) {
 let i=gid.x; if(i*9u>=arrayLength(&data)){return;}
 let a=i*9u;let r=i*3u;
 let base=data[a];let n=data[a+1u];let v=data[a+2u];let l=data[a+3u];
 let sun=data[a+4u];let probe=data[a+5u];let measured=data[a+6u];let spec=data[a+7u];let glass=data[a+8u];
 result[r]=vec4f(pbr_brdf(base.rgb,base.a,n.a,n.rgb,v.rgb,l.rgb,v.a)*sun.rgb*max(0.0,dot(n.rgb,l.rgb))*clamp(l.a,0.0,1.0),0.0);
 result[r+1u]=vec4f(indirect_radiance(base.rgb,base.a,v.a,probe.rgb,measured.rgb,probe.a,measured.a,spec.rgb,spec.a),0.0);
 result[r+2u]=vec4f(dielectric_slab(glass.x,glass.y,glass.z),0.0);
}`;
  const mod=device.createShaderModule({code:src+'\n'+extra});diagnostic=(await mod.getCompilationInfo()).messages.map(m=>({type:m.type,message:m.message,line:m.lineNum}));
  if(diagnostic.some(m=>m.type==='error'))return {status:'FAIL',diagnostic};
  const pipe=await device.createComputePipelineAsync({layout:'auto',compute:{module:mod,entryPoint:'main'}});
  const data=new Float32Array(cases.flatMap(c=>c.input)),sz=cases.length*12*4;
  const inbuf=device.createBuffer({size:data.byteLength,usage:GPUBufferUsage.STORAGE|GPUBufferUsage.COPY_DST}),
    out=device.createBuffer({size:sz,usage:GPUBufferUsage.STORAGE|GPUBufferUsage.COPY_SRC}),
    read=device.createBuffer({size:sz,usage:GPUBufferUsage.MAP_READ|GPUBufferUsage.COPY_DST});
  device.queue.writeBuffer(inbuf,0,data);const bind=device.createBindGroup({layout:pipe.getBindGroupLayout(0),entries:[{binding:0,resource:{buffer:inbuf}},{binding:1,resource:{buffer:out}}]});
  const enc=device.createCommandEncoder(),pass=enc.beginComputePass();pass.setPipeline(pipe);pass.setBindGroup(0,bind);pass.dispatchWorkgroups(Math.ceil(cases.length/32));pass.end();enc.copyBufferToBuffer(out,0,read,0,sz);device.queue.submit([enc.finish()]);
  await read.mapAsync(GPUMapMode.READ);const result=compare(new Float32Array(read.getMappedRange().slice(0)));read.unmap();
  const adapterInfo=adapter.info?{vendor:adapter.info.vendor,architecture:adapter.info.architecture,device:adapter.info.device,description:adapter.info.description,isFallbackAdapter:adapter.info.isFallbackAdapter}:null;
  return {...result,status:result.passed?'PASS':'FAIL',diagnostic,adapterInfo};
 }finally{device.destroy()}
}
async function webgl(){
 const gl=document.createElement('canvas').getContext('webgl2',{alpha:false,antialias:false});
 if(!gl)return {status:'BLOCKED',reason:'WebGL2 unavailable'};
 if(!gl.getExtension('EXT_color_buffer_float'))return {status:'BLOCKED',reason:'No floating-point render target'};
 const fragment=`#version 300 es
 precision highp float;uniform vec4 a[9];out vec4 color;
 const float PI=3.141592653589793;
 vec3 brdf(vec3 c,float m,float r,vec3 n,vec3 v,vec3 l,float f0){
  float nv=dot(n,v),nl=dot(n,l);if(nv<=0.||nl<=0.)return vec3(0.);
  if(dot(v+l,v+l)<1e-12)return vec3(0.);vec3 h=normalize(v+l);float nh=clamp(dot(n,h),0.,1.),vh=clamp(dot(v,h),0.,1.);
  r=clamp(r,.045,1.);m=clamp(m,0.,1.);float b=r*r;float b2=b*b;float d=(1.-nh*nh)+b2*nh*nh;
  float D=b2/(PI*d*d),vis=.5/max(1e-10,nl*sqrt(nv*nv*(1.-b2)+b2)+nv*sqrt(nl*nl*(1.-b2)+b2));
  vec3 F0=mix(vec3(clamp(f0,0.,1.)),clamp(c,0.,1.),m),F=F0+(1.-F0)*pow(1.-vh,5.);
  return (1.-F)*(1.-m)*clamp(c,0.,1.)/PI+D*vis*F;
 }
 vec3 indirect(vec4 b,vec4 v,vec4 p,vec4 m,vec4 s){vec3 c=clamp(b.rgb,0.,1.);float metal=clamp(b.a,0.,1.);vec3 f0=mix(vec3(clamp(v.a,0.,1.)),c,metal);vec3 e=mix(p.rgb*clamp(m.a,0.,1.),m.rgb,clamp(p.a,0.,1.));return e*(1.-f0)*(1.-metal)*c/PI+s.rgb*clamp(s.a,0.,1.);}
 vec3 glass(vec3 a){float ci=clamp(abs(a.x),0.,1.),eta=max(1.00001,a.y),ct=sqrt(max(0.,1.-(1.-ci*ci)/(eta*eta)));float rs=(ci-eta*ct)/(ci+eta*ct),rp=(eta*ci-ct)/(eta*ci+ct),f=.5*(rs*rs+rp*rp);if(f>=.9999999)return vec3(1,0,0);float t=exp(-max(0.,a.z)/max(ct,1e-10)),den=1.-f*f*t*t,R=f+(1.-f)*(1.-f)*f*t*t/den,T=(1.-f)*(1.-f)*t/den;return vec3(R,T,max(0.,1.-R-T));}
 void main(){int i=int(gl_FragCoord.x);vec3 r;if(i==0)r=brdf(a[0].rgb,a[0].a,a[1].a,a[1].rgb,a[2].rgb,a[3].rgb,a[2].a)*a[4].rgb*max(0.,dot(a[1].rgb,a[3].rgb))*clamp(a[3].a,0.,1.);else if(i==1)r=indirect(a[0],a[2],a[5],a[6],a[7]);else r=glass(a[8].rgb);color=vec4(r,0);}
 `;
 function shader(type,src){const x=gl.createShader(type);gl.shaderSource(x,src);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(x));return x}
 const pipe=gl.createProgram();gl.attachShader(pipe,shader(gl.VERTEX_SHADER,'#version 300 es\nvoid main(){vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));gl_Position=vec4(p*2.-1.,0,1);}'));gl.attachShader(pipe,shader(gl.FRAGMENT_SHADER,fragment));gl.linkProgram(pipe);if(!gl.getProgramParameter(pipe,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(pipe));gl.useProgram(pipe);
 const tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA32F,3,1);const fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,tex,0);if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Framebuffer incomplete');
 gl.viewport(0,0,3,1);gl.bindVertexArray(gl.createVertexArray());const location=gl.getUniformLocation(pipe,'a[0]');const flat=new Float32Array(cases.length*12);
 for(let i=0;i<cases.length;i++){gl.uniform4fv(location,new Float32Array(cases[i].input));gl.drawArrays(gl.TRIANGLES,0,3);const r=new Float32Array(12);gl.readPixels(0,0,3,1,gl.RGBA,gl.FLOAT,r);flat.set(r,i*12);}
 const info=gl.getExtension('WEBGL_debug_renderer_info'),renderer=info?gl.getParameter(info.UNMASKED_RENDERER_WEBGL):null,err=gl.getError(),q=compare(flat);
 return {...q,status:q.passed&&!err?'PASS':'FAIL',renderer,glError:err};
}
async function run(){
 const report=document.querySelector('#report'),button=document.querySelector('#run');
 button.disabled=true;report.textContent='Выполняется…';
 const api=new URLSearchParams(location.search).get('api');
 const safe=async (name,fn)=>{
  let timer;
  try {return await Promise.race([fn(),new Promise(resolve=>{timer=setTimeout(()=>resolve({status:'BLOCKED',reason:name+' did not respond within 25 s'}),25000)})]);}
  catch(e){return {status:'FAIL',reason:String(e)}}finally{clearTimeout(timer);}
 };
 const result={scope:'real GPU contract comparison only, not playable renderer',requested:api||'both'};
 // Do not block GLSL evidence behind an unavailable or stalled WebGPU adapter.
 if(api!=='webgpu'){result.webgl2=await safe('WebGL2',webgl);report.textContent=JSON.stringify(result,null,2);}
 if(api!=='webgl2'){result.webgpu=await safe('WebGPU',webgpu);report.textContent=JSON.stringify(result,null,2);}
 window.yomichiGpuContract=result;report.textContent=JSON.stringify(result,null,2);button.disabled=false;
}
document.querySelector('#run').addEventListener('click',run);
window.yomichiDiagnosticReady=true;
