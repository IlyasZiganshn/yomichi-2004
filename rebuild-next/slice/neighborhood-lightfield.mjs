// Exact five-asset neighborhood field. Every shader payload checked, optical
// receipt supplied by caller (not self-authenticating remote metadata).
const req=(v,m)=>{if(!v)throw Error(m)},sha=async a=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a)),v=>v.toString(16).padStart(2,'0')).join('');
const hash=x=>typeof x==='string'&&/^[0-9a-f]{64}$/.test(x);
const SAME=(a,b)=>Array.isArray(a)&&a.length===b.length&&a.every((v,i)=>v===b[i]);
export const ART=['6fa179b5ae1c9eddd82223603bf45f702a6d8e6cc9d2616543d813a42c2c1ac1','9fca3e975b840e0c25207783fa7b0254296bb38a58d441f86d005e720ee24207','6088223e0206b169511a246db783ca9bd686e210a85fa4305ed5be210b0481f3','ada72cf92e51203a05ff3b4f6541362a3d88e15a5d7067d52693f0308c733d42','fbc431d82bf8c47a5899a83ba977616cc832ec0ec92307c46bde90f7481405fc'];
const SOURCE='a80905955b67e06cb09215d7ffd49212c84e74895acc2d1af920d8c88b3db266',REG='b4ea05053d89f3b9bb7643166f135cae0b912749956ee1f4616698465d04014a';
const DIM=[
 ['outdoor',[-18,.1,-46],[37,9,73],1,50,0,0],
 ['hinata',[3.605,.17,-9.91],[18,12,24],.25,30,0,0],
 ['w4',[-10.855,.278,-17.755],[26,11,20],.25,18,168,24],
 ['e5',[5.9225,.295,-23.364],[25,11,21],.25,18,308,44]
];
const BOUNDS={hinata:[[3.58,.145,-9.935],[7.87,2.84,-4.175]],w4:[[-10.88,.253,-17.78],[-4.77,2.573,-13.16]],e5:[[5.8975,.27,-23.389],[11.77,2.57,-18.521]]};
async function bytes(url){const r=await fetch(url);req(r.ok,'Neighborhood field: '+r.status+' '+url);return new Uint8Array(await r.arrayBuffer());}
async function decode(d){return d[0]===31&&d[1]===139?new Uint8Array(await new Response(new Blob([d]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()):d;}
function fmt(g,target,tex,min=g.NEAREST,mag=g.NEAREST,wrap=g.CLAMP_TO_EDGE){g.bindTexture(target,tex);g.texParameteri(target,g.TEXTURE_MIN_FILTER,min);g.texParameteri(target,g.TEXTURE_MAG_FILTER,mag);g.texParameteri(target,g.TEXTURE_WRAP_S,wrap);g.texParameteri(target,g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE);if(target===g.TEXTURE_3D)g.texParameteri(target,g.TEXTURE_WRAP_R,g.CLAMP_TO_EDGE);}
export function verifyNeighborhoodMeta(m,expected){
 req(hash(expected?.metadataSHA256)&&hash(expected?.inputDigest)&&hash(expected?.canonicalGeometry)&&SAME(expected.artSHA256,ART),'Missing exact neighborhood optical binding');
 req(m.schema==='yomichi/neighborhood-candidate-lightfield/1'&&m.sourceManifestSHA256===SOURCE&&m.sourceRegistrySHA256===REG&&SAME(m.sourceArtSHA256,ART)&&m.sourceTriangles===6143177&&m.probeCount===116&&m.inputDigest===expected.inputDigest&&m.canonicalGeometry===expected.canonicalGeometry&&m.runtimeApproval===false,'Neighborhood source optical identity');
 for(const [n,o,d,step,count,irrZ,selZ]of DIM){
  const q=m.domains[n];req(SAME(q.origin,o)&&SAME(q.dim,d)&&q.stepM===step&&q.probeCount===count,'Neighborhood domain mismatch '+n);
  if(n!=='outdoor')req(q.irrZ===irrZ&&q.selZ===selZ&&SAME(m.roomBounds[n][0],BOUNDS[n][0])&&SAME(m.roomBounds[n][1],BOUNDS[n][1]),'Indoor atlas source bounds '+n);
 }
 req(SAME(m.indoorAtlas.irrDim,[26,12,455])&&SAME(m.indoorAtlas.selDim,[26,12,65]),'Indoor atlas dimensions');
 req(m.specularMips.length===6&&m.probeInfo.count===116&&m.probeInfo.height===8,'Probe ABI');
 return true;
}
export async function loadNeighborhoodLightfield(g,base,expected){
 const raw=await bytes(new URL('neighborhood-lightfield.json',base));req(await sha(raw)===expected.metadataSHA256,'Neighborhood exact metadata SHA changed');
 const m=JSON.parse(new TextDecoder().decode(raw));verifyNeighborhoodMeta(m,expected);
 async function file(q,n){req(q&&hash(q.packedSHA256)&&hash(q.rawSHA256)&&q.rawBytes===n&&Number.isInteger(q.packedBytes)&&q.packedBytes>0&&/^[a-z0-9-]+\.bin\.gz$/.test(q.path),'Neighborhood binary metadata');const z=await bytes(new URL(q.path,base));req(z.length===q.packedBytes&&await sha(z)===q.packedSHA256,'Neighborhood packed SHA '+q.path);const b=await decode(z);req(b.length===n&&await sha(b)===q.rawSHA256,'Neighborhood raw SHA '+q.path);return b;}
 req(g.getParameter(g.MAX_3D_TEXTURE_SIZE)>=511&&g.getParameter(g.MAX_ARRAY_TEXTURE_LAYERS)>=116&&g.getParameter(g.MAX_TEXTURE_IMAGE_UNITS)>=16,'Insufficient exact neighborhood field texture limits');
 async function volume(q,r,dim,selDim){
  const [w,h,d]=dim,[x,y,z]=selDim,ir=await file(q,w*h*d*8),sel=await file(r,x*y*z*4);req(sel.every(v=>v<=116),'Invalid neighborhood probe IDs');
  const it=g.createTexture(),st=g.createTexture();fmt(g,g.TEXTURE_3D,it,g.LINEAR,g.LINEAR);g.texImage3D(g.TEXTURE_3D,0,g.RGBA16F,w,h,d,0,g.RGBA,g.HALF_FLOAT,new Uint16Array(ir.buffer,ir.byteOffset,ir.byteLength/2));fmt(g,g.TEXTURE_3D,st);g.texImage3D(g.TEXTURE_3D,0,g.RGBA8UI,x,y,z,0,g.RGBA_INTEGER,g.UNSIGNED_BYTE,sel);
  return {irr:it,selection:st};
 }
 const d=m.domains.outdoor,domains={outdoor:await volume(d.irradiance,d.selection,[37,9,511],[37,9,73]),indoor:await volume(m.indoorAtlas.irradiance,m.indoorAtlas.selection,[26,12,455],[26,12,65])};
 const spec=g.createTexture();fmt(g,g.TEXTURE_2D_ARRAY,spec,g.LINEAR_MIPMAP_LINEAR,g.LINEAR,g.REPEAT);g.texStorage3D(g.TEXTURE_2D_ARRAY,6,g.RGBA16F,64,32,116);
 for(let i=0;i<6;i++){const q=m.specularMips[i],w=64>>i,h=32>>i;req(q.width===w&&q.height===h&&q.layers===116&&Math.abs(q.roughness-i/5)<1e-7,'Neighborhood roughness ABI');const b=await file(q,w*h*116*8);g.texSubImage3D(g.TEXTURE_2D_ARRAY,i,0,0,0,w,h,116,g.RGBA,g.HALF_FLOAT,new Uint16Array(b.buffer,b.byteOffset,b.byteLength/2));}
 const lut=g.createTexture(),br=await file(m.brdf,96*96*4);req(m.brdf.width===96&&m.brdf.height===96,'BRDF ABI');fmt(g,g.TEXTURE_2D,lut,g.LINEAR,g.LINEAR);g.texImage2D(g.TEXTURE_2D,0,g.RG16F,96,96,0,g.RG,g.HALF_FLOAT,new Uint16Array(br.buffer,br.byteOffset,br.byteLength/2));
 const p=await file(m.probeInfo,116*8*16),pp=g.createTexture();fmt(g,g.TEXTURE_2D,pp);g.texImage2D(g.TEXTURE_2D,0,g.RGBA32F,116,8,0,g.RGBA,g.FLOAT,new Float32Array(p.buffer,p.byteOffset,p.byteLength/4));req(g.getError()===0&&!g.isContextLost(),'Neighborhood field GPU allocation failed');
 return {metadata:m,domains,spec,lut,positions:pp,metadataSHA256:expected.metadataSHA256};
}
