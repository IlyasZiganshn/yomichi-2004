const fs=require('fs'),vm=require('vm'),zlib=require('zlib'),assert=require('assert/strict'),crypto=require('crypto');
const base=process.argv[2]||'../r17-light';
const old=fs.readFileSync(base+'/district-edge.mjs','utf8'),indexed=fs.readFileSync('district-edge.mjs','utf8');
const oldRaw=zlib.gunzipSync(fs.readFileSync(base+'/edge-scene.bin.gz')),newRaw=zlib.gunzipSync(fs.readFileSync('edge-scene-indexed.bin.gz'));
let constants=0;
const normalise=a=>{let l=Math.hypot(...a)||1;return a.map(x=>x/l)};
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const dot=(a,b)=>a.reduce((n,v,i)=>n+v*b[i],0);
function look(p,f){let z=normalise(f.map(x=>-x)),x=normalise(cross([0,1,0],z)),y=cross(z,x);return new Float32Array([x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-dot(x,p),-dot(y,p),-dot(z,p),1]);}
function mul(a,b){let c=new Float32Array(16);for(let j=0;j<4;j++)for(let i=0;i<4;i++)for(let k=0;k<4;k++)c[j*4+i]+=a[k*4+i]*b[j*4+k];return c;}
function ortho(w,h,n,f){return new Float32Array([1/w,0,0,0,0,1/h,0,0,0,0,-2/(f-n),0,0,0,-(f+n)/(f-n),1]);}
function persp(aspect){let n=.07,f=180,t=1/Math.tan(66*Math.PI/360);return new Float32Array([t/aspect,0,0,0,0,t,0,0,0,0,(f+n)/(n-f),-1,0,0,2*f*n/(n-f),0]);}
function compile(src){
 src=src.replace(/^import .*;$/gm,'').replace('export async function createDistrictEdge','async function createDistrictEdge').replaceAll('import.meta.url',JSON.stringify('https://test.local/district-edge.mjs'));
 let ctx={normalize:normalise,mul,look,ortho,constEdgeSky:{day:Array.from({length:9},()=>[1,1,1])},shadowCompareGLSL:'/* shadow */',URL,fetch:async()=>({ok:true,blob:async()=>({})}),createImageBitmap:async()=>({width:512,height:512,close(){}}),DataView,Float32Array,Uint32Array};
 return vm.runInNewContext(src+'\ncreateDistrictEdge;',ctx);
}
// A strict trace-only GL adapter. NOT a real WebGL or pixel test.
// It models VAO-specific ELEMENT_ARRAY_BUFFER state, exact index byte offsets,
// opaque/transparent depth/blend state, and catches range/state mistakes.
function mockGL(corners,unique){
 const names=new Map();let seq=1,currentVAO=null,VBO=null,currentProgram=null,depthMask=true,drawTrace=[],shaderTrace=[],attribTrace=[],elementUploaded=0;
 const vaoState=new Map(),bufferData=new Map(),flags=new Set();let g;
 let api={
  createVertexArray(){let v={k:'vao',i:seq++};vaoState.set(v,null);return v},
  createBuffer(){return {k:'buffer',i:seq++}},
  createTexture(){return {k:'tex',i:seq++}},createFramebuffer(){return {k:'fbo',i:seq++}},
  bindVertexArray(v){currentVAO=v},
  bindBuffer(t,b){if(t===g.ARRAY_BUFFER)VBO=b;else if(t===g.ELEMENT_ARRAY_BUFFER){assert(currentVAO);vaoState.set(currentVAO,b)}},
  bufferData(t,data){if(t===g.ARRAY_BUFFER){assert(VBO);bufferData.set(VBO,data.byteLength);}
   else if(t===g.ELEMENT_ARRAY_BUFFER){assert(vaoState.get(currentVAO));bufferData.set(vaoState.get(currentVAO),data);elementUploaded=data.byteLength;
    assert.equal(data.length,corners);assert.equal(data.BYTES_PER_ELEMENT,4);for(let i=0;i<data.length;i++)assert(data[i]<unique)}
  },
  getParameter(t){if(t===g.MAX_TEXTURE_SIZE)return 4096;if(t===g.MAX_ELEMENT_INDEX)return 4294967294;return 0},
  checkFramebufferStatus(){return g.FRAMEBUFFER_COMPLETE},
  enable(t){flags.add(t)},disable(t){flags.delete(t)},depthMask(v){depthMask=v},
  useProgram(p){currentProgram=p},getUniformLocation(p,n){return {p,n}},
  uniform1i(){},uniform3fv(){},uniform1f(){},uniform4fv(){},uniformMatrix4fv(){},
  enableVertexAttribArray(){},vertexAttribPointer(...args){attribTrace.push(args)},
  drawArrays(mode,start,n){assert(currentVAO);drawTrace.push({start,n,mode,program:currentProgram?.label??null,depthMask,blend:flags.has(g.BLEND),depthTest:flags.has(g.DEPTH_TEST),cull:flags.has(g.CULL_FACE)})},
  drawElements(mode,n,type,offset){assert(type===g.UNSIGNED_INT);assert(currentVAO);const data=bufferData.get(vaoState.get(currentVAO));assert(data&&offset%4===0);assert(offset/4+n<=data.length);this.drawArrays(mode,offset/4,n)},
  bindFramebuffer(){},framebufferTexture2D(){},drawBuffers(){},readBuffer(){},viewport(){},clear(){},
  bindTexture(){},texStorage2D(){},texStorage3D(){},texParameteri(){},texSubImage3D(){},generateMipmap(){},activeTexture(){},blendFunc(){},
 };
 g=new Proxy(api,{get(obj,k){if(k in obj)return obj[k];if(!names.has(k))names.set(k,'GL_'+k);return names.get(k)}});
 const program=(g,vs,fs)=>{const label=shaderTrace.length===0?'lit':'depth';shaderTrace.push({label,vs,fs});return {label}};
 return {g,program,drawTrace,shaderTrace,attribTrace,elementUploaded:()=>elementUploaded};
}
(async()=>{
 const f0=compile(old),f1=compile(indexed);let summary=[];
 for(const [kind,elev] of [['day',44],['evening',6],['night',-20]]){
  let d0=mockGL(982953,982953),d1=mockGL(982953,676064);
  const arg=(d,raw)=>({program:d.program,arrays:[{},{}],profile:{kind,solarDirection:[.5,.7,.4],solarEoverPi:[1,1,1],solarElevationDegrees:elev,radianceScale:1},optics:{bindSky(){}},skyGLSL:'/* sky */',bytes:async()=>raw.buffer.slice(raw.byteOffset,raw.byteOffset+raw.byteLength)});
  let m0=await f0(d0.g,arg(d0,oldRaw)),m1=await f1(d1.g,arg(d1,newRaw));
  assert.deepEqual(d0.shaderTrace,d1.shaderTrace);assert.deepEqual(d0.attribTrace,d1.attribTrace);assert.deepEqual(d0.drawTrace,d1.drawTrace);
  assert.equal(d1.elementUploaded(),982953*4);
  const startupCalls=d0.drawTrace.length;let cameras=0;
  for(const [pos,yaw,pitch] of [
   [[10.6,1.605,23.95],Math.PI/2,0], [[-15,1.605,18],-1.5708,.02], [[-13.2,1.605,23],3.7,.03], [[0,1.605,25.3],Math.PI,.02], [[-.28,1.605,14.15],Math.PI,.02],
   ...Array.from({length:36},(_,i)=>[[Math.sin(i*1.7)*100,1.6+Math.sin(i)*4,Math.cos(i*2.1)*100],i*.37,Math.sin(i)*.15])
  ]){
   const f=[Math.sin(yaw)*Math.cos(pitch),Math.sin(pitch),-Math.cos(yaw)*Math.cos(pitch)];const m=mul(persp(1.6),look(pos,f));
   const n0=d0.drawTrace.length,n1=d1.drawTrace.length;m0.draw(m,pos,[0,0,0,0],iTime(cameras));m1.draw(m,pos,[0,0,0,0],iTime(cameras));
   assert.deepEqual(d0.drawTrace.slice(n0),d1.drawTrace.slice(n1));
   let a=m0.stats(),b=m1.stats();
   for(let k of ['triangles','vertices','visibleLots','visibleTriangles','shadow','kind','lots'])assert.equal(a[k],b[k]);
   cameras++;
  }
  summary.push({kind,exactSameShaderSource:true,exactSameAttributeLayout:true,staticDepthCalls:startupCalls,camerasIdentical:cameras,drawCallsIdentical:d0.drawTrace.length,orderAndDepthBlendStateIdentical:true,eboBytes:d1.elementUploaded()});
 }
 fs.writeFileSync('draw-trace-receipt.json',JSON.stringify({method:'Strict mocked GL call/VAO trace with identical matrices, not real WebGL or image evidence',modes:summary},null,2));console.log(summary);
})();
function iTime(i){return i*.125}
