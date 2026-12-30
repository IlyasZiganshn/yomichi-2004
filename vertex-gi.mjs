// Per-instance *measured* diffuse irradiance for selected static near surfaces.
// Vertex-only sampler uses combined texture slot16; fragment sampler budget is
// unchanged. Each original POSITION vertex has adjacent RGBA16F front/back
// values. RGB = integrated cosine radiance/pi, A = physical validity.
const SLOT=16,MAX_EXACT_FLOAT_INT=16777216;
const sha=async a=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a))).map(v=>v.toString(16).padStart(2,'0')).join('');
const check=(x,m)=>{if(!x)throw Error('Surface irradiance: '+m);};
const key=(instanceIndex,modelId,nodeIndex,meshIndex,primitiveIndex)=>[instanceIndex,modelId,nodeIndex,meshIndex,primitiveIndex].join('|');
export async function loadVertexGI(g,doc,irr,base){
 check(g.getParameter(g.MAX_COMBINED_TEXTURE_IMAGE_UNITS)>SLOT&&g.getParameter(g.MAX_VERTEX_TEXTURE_IMAGE_UNITS)>0&&g.getParameter(g.MAX_VERTEX_ATTRIBS)>=15,'required WebGL2 vertex resource capability');
 const ref=doc.surfaceGI,t=g.createTexture();let entries=new Map(),used=new Set(),vertices=0,bytes=8,width=1,height=1,active=!!ref;
 let raw=new ArrayBuffer(8);
 if(active){
  check(globalThis.crypto?.subtle,'secure context required for physical field verification');
  check(ref.url==='surface-gi.json','unexpected metadata URI');
  let r=await fetch(new URL(ref.url,base));check(r.ok,'metadata unavailable');let jraw=await r.arrayBuffer();check(await sha(jraw)===ref.sha256,'metadata hash mismatch');
  const j=JSON.parse(new TextDecoder().decode(jraw));check(j.version===1&&j.texelsPerVertex===2&&j.encoding==='rgba16f-linear-irradiance-valid','unsupported field format');
  check(j.inputDigest===irr.inputDigest&&typeof j.canonicalGeometry==='string','stale native transport input');
  width=j.width;height=j.height;
  let max=g.getParameter(g.MAX_TEXTURE_SIZE);
  check(Number.isInteger(width)&&Number.isInteger(height)&&width>=1&&height>=1&&width<=max&&height<=max&&width*height<=MAX_EXACT_FLOAT_INT&&width*height*8<=48*1024*1024,'field atlas size');
  check(j.bin==='surface-gi.bin.gz','unexpected local irradiance URI');
  let b=await fetch(new URL(j.bin,base));check(b.ok,'missing measured field');raw=await b.arrayBuffer();
  if(new Uint8Array(raw)[0]===31){check(await sha(raw)===j.sha256,'compressed field hash mismatch');raw=await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();}
  check(raw.byteLength===width*height*8&&await sha(raw)===j.rawHash,'decoded field hash or length mismatch');
  bytes=raw.byteLength;let values=new Uint16Array(raw);
  for(let i=0;i<values.length;i+=4){
   for(let k=0;k<3;k++){let h=values[i+k];check((h&0x7c00)!==0x7c00&&(!(h&0x8000)||h===0x8000),'invalid irradiance sample');}
   check(values[i+3]===0||values[i+3]===0x3c00,'invalid validity channel');
  }
  check(Array.isArray(j.entries)&&j.entries.length>0,'no measured surface rows');
  const models=new Map(doc.models.map(q=>[q.id,q])),ranges=[];
  for(const e of j.entries){
   const row=doc.instances[e.instanceIndex],m=models.get(e.modelId);
   check(row&&m&&row.model===e.modelId&&(m.adaptedSourceSha256||m.sourceSha256)===e.adaptedSourceSha256,'wrong placed source model');
   check([e.instanceIndex,e.nodeIndex,e.meshIndex,e.primitiveIndex,e.vertexCount,e.baseTexel].every(Number.isSafeInteger)&&e.instanceIndex>=0&&e.nodeIndex>=0&&e.meshIndex>=0&&e.primitiveIndex>=0&&e.vertexCount>0&&e.baseTexel>=0&&e.baseTexel%2===0&&e.baseTexel+2*e.vertexCount<=width*height,'bad vertex address');
   let k=key(e.instanceIndex,e.modelId,e.nodeIndex,e.meshIndex,e.primitiveIndex);check(!entries.has(k),'duplicate physical surface row');entries.set(k,e);ranges.push([e.baseTexel,e.baseTexel+2*e.vertexCount]);vertices+=e.vertexCount;
  }
  ranges.sort((a,b)=>a[0]-b[0]);for(let i=1;i<ranges.length;i++)check(ranges[i][0]>=ranges[i-1][1],'overlapping field records');
 }
 g.activeTexture(g.TEXTURE0+SLOT);g.bindTexture(g.TEXTURE_2D,t);g.texImage2D(g.TEXTURE_2D,0,g.RGBA16F,width,height,0,g.RGBA,g.HALF_FLOAT,new Uint16Array(raw));
 for(let [k,v]of [[g.TEXTURE_MIN_FILTER,g.NEAREST],[g.TEXTURE_MAG_FILTER,g.NEAREST],[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D,k,v);
 return {
  offset(i,model,node){if(!active)return -1;const k=key(i,model,node.nodeIndex,node.meshIndex,node.primitiveIndex),e=entries.get(k);if(!e)return -1;
    check(node.geom.attrs[0].count===e.vertexCount&&node.geom.mode===4&&node.geom.mat.mode==='OPAQUE'&&node.geom.mat.label!=='Kitahashi | physical rotary grip','field applied to mismatched or dynamic primitive');
    used.add(k);return e.baseTexel;},
  assertUsed(){check(used.size===entries.size,'unresolved baked rows in final shipped scene');},
  bind(U){g.activeTexture(g.TEXTURE0+SLOT);g.bindTexture(g.TEXTURE_2D,t);g.uniform1i(U('iVertexGI'),SLOT);},
  stats:()=>({active,rows:entries.size,matchedRows:used.size,vertices,bytes,width,height,slot:SLOT,texelsPerVertex:2})
 };
}
