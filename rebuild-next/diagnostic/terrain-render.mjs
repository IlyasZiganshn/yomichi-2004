import {readTerrainCell} from '../terrain-cell.mjs';
import {uploadTerrainCell} from '../terrain-gl.mjs';
const expectedManifest='a80905955b67e06cb09215d7ffd49212c84e74895acc2d1af920d8c88b3db266',expectedModel='71d7e25a847468377ef3c57c79437ed63123120867f76284a91ab6b9783079b1';
const base=new URL('../../',location.href),catURL=new URL('generated/terrain/r24-native-soil-replacement/terrain-catalog.json',base);
const sha=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('');
const require=(v,m)=>{if(!v)throw Error(m)};
async function get(url){const r=await fetch(url);if(!r.ok)throw Error('HTTP '+r.status+' '+url);return new Uint8Array(await r.arrayBuffer())}
const doc=b=>JSON.parse(new TextDecoder().decode(b));
const canvas=document.querySelector('#view'),status=document.querySelector('#status');
async function run(){
 const gl=canvas.getContext('webgl2',{alpha:false,antialias:false,preserveDrawingBuffer:true});
 if(!gl)return {status:'BLOCKED',reason:'WebGL2 unavailable'};
 const manifestBytes=await get(new URL('manifest.sha256.json',base));require(await sha(manifestBytes)===expectedManifest,'Source manifest mismatch');
 const manifest=doc(manifestBytes),cat=doc(await get(catURL));require(cat.sourceManifestSHA256===expectedManifest&&cat.sourceModel.sourceSHA256===expectedModel,'Wrong source model');
 const sm=cat.sourceModel,src=new URL(sm.sourceModelPath,base),cache=new Map(),groups=new Map();
 async function sourceBytes(url){
  require(url.origin===base.origin&&url.pathname.startsWith(base.pathname),'External material URL');
  const p=decodeURIComponent(url.pathname.slice(base.pathname.length)),meta=manifest.files[p];require(meta,'Unmanifested texture '+p);
  const b=await get(url);require(b.byteLength===meta.bytes&&await sha(b)===meta.sha256,'Texture transfer hash mismatch '+p);return b;
 }
 async function imageBytes(im){
  const url=new URL(im.uri,src),q=im.extras?.yomichiFallback;
  if(!q)return sourceBytes(url);
  if(!groups.has(q.groupSha256))groups.set(q.groupSha256,sourceBytes(url));
  const group=await groups.get(q.groupSha256);require(group.byteLength===q.groupBytes&&await sha(group)===q.groupSha256,'Fallback group hash mismatch');
  const b=group.slice(q.offset,q.offset+q.bytes);require(b.byteLength===q.bytes&&await sha(b)===q.sha256,'Fallback slice mismatch');return b;
 }
 async function texture(info,srgb){
  if(!info)return null;const key=info.index+':'+srgb;
  if(!cache.has(key))cache.set(key,(async()=>{
   const t=sm.textures[info.index],im=sm.images[t.extensions?.EXT_texture_webp?.source??t.source],sam=sm.samplers[t.sampler]||{};
   const b=await imageBytes(im),bitmap=await createImageBitmap(new Blob([b],{type:im.mimeType||'image/png'}),{colorSpaceConversion:'none',premultiplyAlpha:'none',imageOrientation:'none'}),id=gl.createTexture();
   gl.bindTexture(gl.TEXTURE_2D,id);gl.texImage2D(gl.TEXTURE_2D,0,srgb?gl.SRGB8_ALPHA8:gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE,bitmap);bitmap.close();
   gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,sam.wrapS??gl.REPEAT);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,sam.wrapT??gl.REPEAT);gl.generateMipmap(gl.TEXTURE_2D);return id;
  })());
  const tx=info.extensions?.KHR_texture_transform||{},[sx,sy]=tx.scale||[1,1],[ox,oy]=tx.offset||[0,0],r=tx.rotation||0,c=Math.cos(r),s=Math.sin(r);
  require((tx.texCoord??info.texCoord??0)===0,'Terrain diagnostic requires UV0');
  return {id:await cache.get(key),uv:[sx*c,sx*s,0,-sy*s,sy*c,0,ox,oy,1]};
 }
 const vertex=`#version 300 es
 layout(location=0)in vec3 p;layout(location=2)in vec2 uv;out vec2 t;
 void main(){t=uv;gl_Position=vec4(p.x/30.,-(p.z+5.)/30.,clamp(-p.y/20.,-.99,.99),1.);}`;
 const frag=`#version 300 es
 precision highp float;in vec2 t;out vec4 color;uniform sampler2D baseTex;uniform vec4 factor;uniform mat3 uvTx;uniform int hasTex;
 vec3 srgb(vec3 a){a=max(a,vec3(0.));return mix(12.92*a,1.055*pow(a,vec3(1./2.4))-.055,step(vec3(.0031308),a));}
 void main(){vec4 b=factor*(hasTex==1?texture(baseTex,(uvTx*vec3(t,1.)).xy):vec4(1.));color=vec4(srgb(b.rgb),1.);}`;
 function shader(type,text){const q=gl.createShader(type);gl.shaderSource(q,text);gl.compileShader(q);require(gl.getShaderParameter(q,gl.COMPILE_STATUS),gl.getShaderInfoLog(q));return q}
 const prog=gl.createProgram();gl.attachShader(prog,shader(gl.VERTEX_SHADER,vertex));gl.attachShader(prog,shader(gl.FRAGMENT_SHADER,frag));gl.linkProgram(prog);require(gl.getProgramParameter(prog,gl.LINK_STATUS),gl.getProgramInfoLog(prog));gl.useProgram(prog);
 const target=gl.getUniformLocation(prog,'baseTex'),factor=gl.getUniformLocation(prog,'factor'),uv=gl.getUniformLocation(prog,'uvTx'),has=gl.getUniformLocation(prog,'hasTex');gl.uniform1i(target,0);
 const bounds=[-30,-35,30,25],rows=Object.entries(cat.cells).filter(([k,r])=>r.bounds[1][0]>=bounds[0]&&r.bounds[0][0]<=bounds[2]&&r.bounds[1][2]>=bounds[1]&&r.bounds[0][2]<=bounds[3]);
 require(rows.length>0,'No actual source cells');
 const gpu=[],mats=new Map();let triangles=0,vertexBytes=0,indexBytes=0;
 for(const [cell,r]of rows){const packet=await readTerrainCell({catalog:cat,cell,packedBytes:await get(new URL(r.path,catURL)),expectedSourceManifestSHA256:expectedManifest,expectedModelSHA256:expectedModel});
  for(const g of packet.groups)if(!mats.has(g.material)){const p=sm.materials[g.material].pbrMetallicRoughness||{};mats.set(g.material,{tex:await texture(p.baseColorTexture,true),factor:p.baseColorFactor||[1,1,1,1]})}
  const q=uploadTerrainCell(gl,packet);gpu.push(q);triangles+=packet.triangleCount;vertexBytes+=q.vertexBytes;indexBytes+=q.indexBytes;
 }
 gl.viewport(0,0,canvas.width,canvas.height);gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LESS);gl.clearColor(.02,.02,.02,1.);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
 const fallback=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,fallback);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([255,255,255,255]));gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
 for(const q of gpu)q.draw(i=>{const m=mats.get(i);gl.uniform4fv(factor,m.factor);gl.uniformMatrix3fv(uv,false,m.tex?.uv||[1,0,0,0,1,0,0,0,1]);gl.uniform1i(has,m.tex?1:0);gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,m.tex?.id||fallback)});
 const pixels=new Uint8Array(canvas.width*canvas.height*4);gl.readPixels(0,0,canvas.width,canvas.height,gl.RGBA,gl.UNSIGNED_BYTE,pixels);let colored=0;const colors=new Set();
 for(let i=0;i<pixels.length;i+=4){if(pixels[i]!==5||pixels[i+1]!==5||pixels[i+2]!==5){colored++;colors.add((pixels[i]>>3)*1024+(pixels[i+1]>>3)*32+(pixels[i+2]>>3));}}
 const err=gl.getError(),ext=gl.getExtension('WEBGL_debug_renderer_info'),renderer=ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):null;
 const result={status:err===0&&!gl.isContextLost()&&colored>1000&&colors.size>16?'PASS':'FAIL',scope:'Actual YGT1 terrain cell upload and source albedo draw only; no shadows, GI, game or hardware performance claim',renderer,glError:err,cells:rows.length,triangleCount:triangles,baseColorTextures:cache.size,sourceMaterialCount:mats.size,vertexBytes,indexBytes,nonBackgroundPixels:colored,quantizedColors:colors.size,sourceManifest:expectedManifest,sourceModel:expectedModel};
 // Keep rendered framebuffer for screenshot; GPU geometry resources can go.
 for(const q of gpu)q.dispose();return result;
}
document.querySelector('#run').addEventListener('click',async()=>{try{status.textContent='Loading verified source…';window.terrainResult=await run()}catch(e){window.terrainResult={status:'FAIL',reason:String(e)}}status.textContent=JSON.stringify(window.terrainResult,null,2)});
window.terrainReady=true;
