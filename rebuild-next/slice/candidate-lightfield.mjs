// Independent source-bound candidate lightfield loader, diagnostic only.
// All payloads are exact decoded files; no implicit legacy probe fallback.
const req=(v,m)=>{if(!v)throw Error(m)},sha=async a=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a)),v=>v.toString(16).padStart(2,'0')).join('');
async function fetchBytes(url){const r=await fetch(url);req(r.ok,'Candidate lightfield: '+r.status+' '+url);return new Uint8Array(await r.arrayBuffer());}
async function decode(data){return data[0]===31&&data[1]===139?new Uint8Array(await new Response(new Blob([data]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()):data;}
const artIDs=['6fa179b5ae1c9eddd82223603bf45f702a6d8e6cc9d2616543d813a42c2c1ac1','9fca3e975b840e0c25207783fa7b0254296bb38a58d441f86d005e720ee24207'];
const SOURCE='a80905955b67e06cb09215d7ffd49212c84e74895acc2d1af920d8c88b3db266';
const hash=x=>typeof x==='string'&&/^[0-9a-f]{64}$/.test(x);
function format(g,target,tex,min=g.NEAREST,mag=g.NEAREST,wrap=g.CLAMP_TO_EDGE){
 g.bindTexture(target,tex);g.texParameteri(target,g.TEXTURE_MIN_FILTER,min);g.texParameteri(target,g.TEXTURE_MAG_FILTER,mag);g.texParameteri(target,g.TEXTURE_WRAP_S,wrap);g.texParameteri(target,g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE);if(target===g.TEXTURE_3D)g.texParameteri(target,g.TEXTURE_WRAP_R,g.CLAMP_TO_EDGE);
}
export async function loadCandidateLightfield(g,base,expected){
 // expected optical digest and meta hash MUST be explicitly bound by caller
 // to the actual verified bake, not accepted from any remote self-description.
 req(hash(expected?.metadataSHA256)&&hash(expected?.inputDigest)&&hash(expected?.canonicalGeometry),'Missing actual candidate optical receipt binding');
 req(expected.artSHA256?.length===2&&expected.artSHA256.every((v,i)=>v===artIDs[i]),'Art GLB binding changed');
 const metadata=await fetchBytes(new URL('candidate-lightfield.json',base));req(await sha(metadata)===expected.metadataSHA256,'Candidate lightfield metadata SHA changed');
 const m=JSON.parse(new TextDecoder().decode(metadata));
 req(m.schema==='yomichi/hinata-candidate-lightfield/1'&&m.sourceManifestSHA256===SOURCE&&m.sourceArtSHA256.every((v,i)=>v===artIDs[i])&&m.sourceArtSHA256.length===2&&m.inputDigest===expected.inputDigest&&m.canonicalGeometry===expected.canonicalGeometry&&m.runtimeApproval===false&&m.probeCount===80&&m.roomProbeCount===30&&m.outdoorProbeCount===50,'Candidate source capture identity');
 async function file(q,bytes){req(q&&hash(q.packedSHA256)&&hash(q.rawSHA256)&&q.rawBytes===bytes&&Number.isInteger(q.packedBytes)&&q.packedBytes>0&&/^[a-z0-9-]+\.bin\.gz$/.test(q.path),'Candidate binary metadata');const z=await fetchBytes(new URL(q.path,base));req(z.length===q.packedBytes&&await sha(z)===q.packedSHA256,'Candidate packed SHA '+q.path);const b=await decode(z);req(b.length===bytes&&await sha(b)===q.rawSHA256,'Candidate raw SHA '+q.path);return b;}
 const max3=g.getParameter(g.MAX_3D_TEXTURE_SIZE),maxArray=g.getParameter(g.MAX_ARRAY_TEXTURE_LAYERS);req(maxArray>=80&&g.getParameter(g.MAX_TEXTURE_IMAGE_UNITS)>=16,'Insufficient candidate texture limits');
 const domains={};
 for(const [name,dim,step,origin]of [['outdoor',[37,9,73],1,[-18,.1,-46]],['indoor',[18,12,24],.25,[3.605,.17,-9.91]]]){
  const d=m.domains[name],[nx,ny,nz]=dim;req(d.dim.every((v,i)=>v===dim[i])&&d.origin.every((v,i)=>v===origin[i])&&dim.every(v=>v>0&&v<=max3)&&nz*7<=max3&&d.stepM===step,'Wrong domain '+name);
  const ir=await file(d.irradiance,nx*ny*nz*28*2),sel=await file(d.selection,nx*ny*nz*4);req(sel.every(v=>v<=80),'Invalid selected probe IDs');
  const it=g.createTexture(),st=g.createTexture();format(g,g.TEXTURE_3D,it,g.LINEAR,g.LINEAR);g.texImage3D(g.TEXTURE_3D,0,g.RGBA16F,nx,ny,nz*7,0,g.RGBA,g.HALF_FLOAT,new Uint16Array(ir.buffer,ir.byteOffset,ir.byteLength/2));
  format(g,g.TEXTURE_3D,st);g.texImage3D(g.TEXTURE_3D,0,g.RGBA8UI,nx,ny,nz,0,g.RGBA_INTEGER,g.UNSIGNED_BYTE,sel);domains[name]={irr:it,selection:st,origin,dim,step};
 }
 const spec=g.createTexture();format(g,g.TEXTURE_2D_ARRAY,spec,g.LINEAR_MIPMAP_LINEAR,g.LINEAR,g.REPEAT);g.texStorage3D(g.TEXTURE_2D_ARRAY,6,g.RGBA16F,64,32,80);
 req(m.specularMips.length===6,'Candidate roughness levels');for(let i=0;i<6;i++){
  const q=m.specularMips[i],w=64>>i,h=32>>i;req(q.width===w&&q.height===h&&q.layers===80&&Math.abs(q.roughness-i/5)<1e-7,'Candidate roughness ABI');
  const b=await file(q,w*h*80*8);g.texSubImage3D(g.TEXTURE_2D_ARRAY,i,0,0,0,w,h,80,g.RGBA,g.HALF_FLOAT,new Uint16Array(b.buffer,b.byteOffset,b.byteLength/2));
 }
 const lut=g.createTexture(),b=await file(m.brdf,96*96*4);req(m.brdf.width===96&&m.brdf.height===96,'Candidate BRDF ABI');format(g,g.TEXTURE_2D,lut,g.LINEAR,g.LINEAR);g.texImage2D(g.TEXTURE_2D,0,g.RG16F,96,96,0,g.RG,g.HALF_FLOAT,new Uint16Array(b.buffer,b.byteOffset,b.byteLength/2));
 const pp=g.createTexture(),p=await file(m.positions,80*16);req(m.positions.count===80,'Candidate probe position ABI');format(g,g.TEXTURE_2D,pp);g.texImage2D(g.TEXTURE_2D,0,g.RGBA32F,80,1,0,g.RGBA,g.FLOAT,new Float32Array(p.buffer,p.byteOffset,p.byteLength/4));req(g.getError()===0&&!g.isContextLost(),'Candidate lightfield GPU allocation failed');
 return {metadata:m,domains,spec,lut,positions:pp,metadataSHA256:expected.metadataSHA256};
}
