// Source-backed replacement surfaces for specific authored building materials.
// No world geometry, original glTF attributes, contact charts or solar maps are mutated.
// A new metric TEXCOORD_1 is placed only on the GPU, preserving the original atlas UV.
import {assertGraphics,drainGpu} from './gpu-budget.mjs?v=r11';
const ident=[1,0,0,0,1,0,0,0,1],sam={minFilter:9987,magFilter:9729,wrapS:10497,wrapT:10497};
const sha=async a=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a)),v=>v.toString(16).padStart(2,'0')).join('');
export async function createFacadeSurfaces(g,gpu,doc,base){
 const url=new URL('../facade-surfaces/materials.json?v=r59b-9f03',new URL(doc.textureStorage,base));
 if(url.origin!==location.origin)throw Error('Facade sources must be local');
 const response=await fetch(url);if(!response.ok)throw Error('Facade material registry missing');
 const d=await response.json();if(d.schema!==1||!Array.isArray(d.rules)||d.license!=='CC0-1.0')throw Error('Facade material registry invalid');
 const textures=new Map(),rules=new Map(),models=new Set(doc.models.map(m=>m.id));
 const aniso=g.getExtension('EXT_texture_filter_anisotropic'),maxAniso=aniso?Math.min(8,g.getParameter(aniso.MAX_TEXTURE_MAX_ANISOTROPY_EXT)):1;
 async function load(q,role){
  if(!q||!/^[a-zA-Z]+-[a-z]+\.webp$/.test(q.file)||!Array.isArray(q.size)||!(/^[a-f0-9]{64}$/.test(q.sha256)))throw Error('Invalid facade map');
  const u=new URL(q.file,url),r=await fetch(u);if(!r.ok)throw Error('Facade scan not available '+q.file);const a=await r.arrayBuffer();
  if(a.byteLength!==q.bytes||await sha(a)!==q.sha256)throw Error('Facade scan hash mismatch '+q.file);
  const blob=new Blob([a],{type:'image/webp'}),[sw,sh]=q.size,edge=Math.max(gpu.edgeCap,512),scale=Math.min(1,edge/Math.max(sw,sh)),w=Math.max(1,Math.round(sw*scale)),h=Math.max(1,Math.round(sh*scale));
  const im=await createImageBitmap(blob,{colorSpaceConversion:'none',premultiplyAlpha:'none',imageOrientation:'none',resizeWidth:w,resizeHeight:h,resizeQuality:'high'});
  const t=g.createTexture();g.bindTexture(g.TEXTURE_2D,t);g.texImage2D(g.TEXTURE_2D,0,role==='base'?g.SRGB8_ALPHA8:g.RGBA8,g.RGBA,g.UNSIGNED_BYTE,im);im.close();g.generateMipmap(g.TEXTURE_2D);
  for(const [k,v]of [[g.TEXTURE_MIN_FILTER,9987],[g.TEXTURE_MAG_FILTER,9729],[g.TEXTURE_WRAP_S,10497],[g.TEXTURE_WRAP_T,10497]])g.texParameteri(g.TEXTURE_2D,k,v);
  if(aniso)g.texParameterf(g.TEXTURE_2D,aniso.TEXTURE_MAX_ANISOTROPY_EXT,maxAniso);
  gpu.registerFallback(t,blob,sw,sh,role==='base',sam,Math.max(w,h));
  return t;
 }
 const active=new Set();
 for(const q of d.rules){
  const k=q.model+'|'+q.material;if(!models.has(q.model)||rules.has(k)||!d.materials[q.scan]||!['matched','wood','flat','detail'].includes(q.style)||!Array.isArray(q.tint)||q.tint.length!==3||!q.tint.every(x=>Number.isFinite(x)&&x>0&&x<=2))throw Error('Invalid facade material rule '+k);
  rules.set(k,q);active.add(q.scan);
 }
 for(const k of active){
  const q=d.materials[k];if(!q.scaleMetres.every(x=>Number.isFinite(x)&&x>.05&&x<10))throw Error('Invalid scan metric size '+k);
  const tx={base:await load(q.maps.base,'base'),normal:await load(q.maps.normal,'normal'),orm:await load(q.maps.orm,'orm'),scale:q.scaleMetres,strength:q.normalScale};
  textures.set(k,tx);await drainGpu(g,'фасадные фотоматериалы');
 }
 const used=new Set();
 return {material(model,m){
  const k=model+'|'+m.label,q=rules.get(k);if(!q)return m;
  if(m.mode!=='OPAQUE'||m.thinDielectric||m.unlit)throw Error('Facade rule matched non-solid material '+k);
  const t=textures.get(q.scan);if(!t)throw Error('Missing facade scan '+k);
  used.add(k);const map=tex=>({tex,uv:1,mat:ident,gpuRole:null});
  const maps=m.maps.slice(),detail=q.style==='detail';
  if(!detail)maps[0]=map(t.base);
  maps[1]=map(t.orm);maps[2]=map(t.normal);
  if(!detail)maps[3]=map(t.orm);
  const metal=q.scan==='flatMetal'?.48:q.scan==='paintedMetal'?1:0;
  return {...m,base:detail?m.base:[...q.tint,m.base[3]],maps,metal,rough:1,normal:t.strength,ao:detail?m.ao:.32,facadeMetric:t.scale};
 },assertUsed(){if(used.size!==rules.size)throw Error('Unresolved facade rules: '+[...rules.keys()].filter(k=>!used.has(k)).join(', '));},stats:()=>({rules:rules.size,matchedRules:used.size,scans:active.size})};
}
// Metric chart independent of the original texture atlas. Hard architecture
// normals choose a local projection plane; no position/index edits or depth offset.
export function metricFacadeUV(positions,normals,m,normalM,scale,indices=null){
 // Face-area voting avoids a smoothed vertex normal changing the projection
 // between corners of an otherwise perfectly planar wall. No new triangles.
 const n=positions.length/3,uv=new Float32Array(n*2),world=new Float32Array(n*3),votes=new Float32Array(n*3);
 for(let i=0;i<positions.length;i+=3){
  const x=positions[i],y=positions[i+1],z=positions[i+2];
  world[i]=m[0]*x+m[4]*y+m[8]*z+m[12];
  world[i+1]=m[1]*x+m[5]*y+m[9]*z+m[13];
  world[i+2]=m[2]*x+m[6]*y+m[10]*z+m[14];
 }
 for(let k=0;k<(indices?.length||n);k+=3){
  const a=(indices?indices[k]:k)*3,b=(indices?indices[k+1]:k+1)*3,c=(indices?indices[k+2]:k+2)*3;
  const ux=world[b]-world[a],uy=world[b+1]-world[a+1],uz=world[b+2]-world[a+2],vx=world[c]-world[a],vy=world[c+1]-world[a+1],vz=world[c+2]-world[a+2];
  const x=Math.abs(uy*vz-uz*vy),y=Math.abs(uz*vx-ux*vz),z=Math.abs(ux*vy-uy*vx),ax=y>=x&&y>=z?1:x>=z?0:2,w=Math.hypot(x,y,z);
  votes[a+ax]+=w;votes[b+ax]+=w;votes[c+ax]+=w;
 }
 for(let i=0;i<positions.length;i+=3){
  let nx=votes[i],ny=votes[i+1],nz=votes[i+2];
  if(nx+ny+nz===0){const a=normals[i],b=normals[i+1],c=normals[i+2];nx=Math.abs(normalM[0]*a+normalM[3]*b+normalM[6]*c);ny=Math.abs(normalM[1]*a+normalM[4]*b+normalM[7]*c);nz=Math.abs(normalM[2]*a+normalM[5]*b+normalM[8]*c);}
  let u,v;if(ny>=nx&&ny>=nz){u=world[i];v=world[i+2];}else if(nx>=nz){u=world[i+2];v=-world[i+1];}else{u=world[i];v=-world[i+1];}
  uv[i/3*2]=u/scale[0];uv[i/3*2+1]=v/scale[1];
 }
 return uv;
}
// Per-triangle metric charts for unbound rigid geometry. Only duplicate a
// vertex when a genuine hard projection seam requires it; geometry positions,
// triangle order, normals and original atlas attributes stay bit-for-bit.
export function seamMetricFacade(positions,m,scale,indices){
 const n=positions.length/3,world=new Float32Array(n*3);
 for(let i=0;i<positions.length;i+=3){
  const x=positions[i],y=positions[i+1],z=positions[i+2];
  world[i]=m[0]*x+m[4]*y+m[8]*z+m[12];world[i+1]=m[1]*x+m[5]*y+m[9]*z+m[13];world[i+2]=m[2]*x+m[6]*y+m[10]*z+m[14];
 }
 const first=new Int8Array(n).fill(-1),orig=Array.from({length:n},(_,i)=>i),axes=Array(n).fill(1),newIds=new Uint32Array(indices.length),dup=new Map();
 for(let j=0;j<indices.length;j+=3){
  const a=indices[j]*3,b=indices[j+1]*3,c=indices[j+2]*3;
  const ux=world[b]-world[a],uy=world[b+1]-world[a+1],uz=world[b+2]-world[a+2],vx=world[c]-world[a],vy=world[c+1]-world[a+1],vz=world[c+2]-world[a+2];
  const x=Math.abs(uy*vz-uz*vy),y=Math.abs(uz*vx-ux*vz),z=Math.abs(ux*vy-uy*vx),axis=y>=x&&y>=z?1:x>=z?0:2;
  for(let k=0;k<3;k++){
   const v=indices[j+k];let row=v;
   if(first[v]===-1){first[v]=axis;axes[v]=axis;}
   else if(first[v]!==axis){
    const key=v*3+axis;if(!dup.has(key)){dup.set(key,orig.length);orig.push(v);axes.push(axis);}row=dup.get(key);
   }
   newIds[j+k]=row;
  }
 }
 const uv=new Float32Array(orig.length*2);
 for(let i=0;i<orig.length;i++){
  const v=orig[i]*3,axis=axes[i],u=axis===0?world[v+2]:world[v],w=axis===1?world[v+2]:-world[v+1];
  uv[i*2]=u/scale[0];uv[i*2+1]=w/scale[1];
 }
 return {uv,orig,newIds,changed:orig.length!==n};
}
