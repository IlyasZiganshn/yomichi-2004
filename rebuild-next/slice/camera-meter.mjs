// Optional real HDR camera metering. No source illumination/material changes.
// A tiny GPU log-luminance target and fenced PBO avoid a full-frame sync read.
const W=32,H=18,N=W*H;
export const meterFragment=`#version 300 es
precision highp float;
in vec2 uv;uniform sampler2D hdrTex;out vec4 c;
void main(){
 vec2 q=(uv-.5)*.86+.5;
 float sum=0.;
 for(int j=0;j<2;j++)for(int i=0;i<2;i++){
  vec2 offset=(vec2(float(i),float(j))-.5)*vec2(.43/32.,.43/18.);
  vec3 a=max(texture(hdrTex,q+offset).rgb,vec3(0.));
  sum+=log2(max(1e-5,dot(a,vec3(.2126,.7152,.0722))));
 }
 c=vec4(sum*.25,0.,0.,1.);
}`;
export function meteredTarget(logs,base){
 const x=[...logs].filter(Number.isFinite).sort((a,b)=>a-b);
 if(x.length<Math.ceil(N*.9))throw Error('Insufficient valid HDR meter samples');
 const p50=2**x[Math.floor(.5*(x.length-1))],p90=2**x[Math.floor(.9*(x.length-1))];
 // Median aims for display-linear 18%; protect the upper scene decile
 // from exceeding 80% display-linear. Single global exposure, no local tone.
 const exposure=Math.max(base/4,Math.min(base*8,(.18/.82)/p50,4/p90));
 return {p50,p90,target:exposure};
}
export function adaptExposure(current,target,dt){
 // EV/sec bounds over real time: dark->bright display limited to 0.8 EV/s,
 // bright->dark display 1.8 EV/s. Cap long render stalls/pause jumps.
 const e=Math.log2(current),t=Math.log2(target),d=Math.max(0,Math.min(dt,.25));
 return 2**(e+Math.max(-1.8*d,Math.min(.8*d,t-e)));
}
export function createCameraMeter(gl,program,vao,base){
 const fb=gl.createFramebuffer(),tex=gl.createTexture(),pbo=gl.createBuffer();
 gl.bindTexture(gl.TEXTURE_2D,tex);gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA16F,W,H);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
 gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,tex,0);
 if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('HDR camera meter framebuffer');
 gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.bindBuffer(gl.PIXEL_PACK_BUFFER,pbo);gl.bufferData(gl.PIXEL_PACK_BUFFER,N*4*4,gl.STREAM_READ);gl.bindBuffer(gl.PIXEL_PACK_BUFFER,null);
 const arr=new Float32Array(N*4),logs=new Float32Array(N),uniform=gl.getUniformLocation(program,'hdrTex');
 let pending=null,lastRequest=-Infinity,lastTime=null,reading={p50:null,p90:null,target:base},samples=0,exposure=base;
 function sample(color,now){
  if(pending){
   const state=gl.clientWaitSync(pending,0,0);
   if(state===gl.WAIT_FAILED)throw Error('HDR meter fence failed');
   if(state===gl.ALREADY_SIGNALED||state===gl.CONDITION_SATISFIED){
    gl.deleteSync(pending);pending=null;
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER,pbo);gl.getBufferSubData(gl.PIXEL_PACK_BUFFER,0,arr);gl.bindBuffer(gl.PIXEL_PACK_BUFFER,null);
    for(let i=0;i<N;i++)logs[i]=arr[i*4];
    reading=meteredTarget(logs,base);samples++;
   }
  }
  if(!pending&&now-lastRequest>=.40){
   gl.bindFramebuffer(gl.FRAMEBUFFER,fb);gl.viewport(0,0,W,H);gl.disable(gl.DEPTH_TEST);gl.disable(gl.BLEND);
   gl.useProgram(program);gl.bindVertexArray(vao);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,color);gl.uniform1i(uniform,0);gl.drawArrays(gl.TRIANGLES,0,3);
   gl.bindBuffer(gl.PIXEL_PACK_BUFFER,pbo);gl.readPixels(0,0,W,H,gl.RGBA,gl.FLOAT,0);gl.bindBuffer(gl.PIXEL_PACK_BUFFER,null);
   pending=gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE,0);if(!pending)throw Error('HDR meter fence unavailable');gl.flush();lastRequest=now;
  }
  exposure=adaptExposure(exposure,reading.target,lastTime===null?0:now-lastTime);lastTime=now;return exposure;
 }
 return {sample,stats:()=>({...reading,samples,exposure,pending:!!pending})};
}
