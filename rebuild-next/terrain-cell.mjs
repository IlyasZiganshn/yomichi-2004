// Exact YGT1 GPU upload ABI. Source materials are separately content-locked.
// This reader never accepts an unknown model/manifest and never picks cells
// by the centroid string. It exposes indices and interleaved attributes to
// future WebGL2 or WebGPU upload code without altering any vertex.
const check=(v,m)=>{if(!v)throw Error(m)};
const digest=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('');
export async function readTerrainCell({catalog,cell,packedBytes,expectedSourceManifestSHA256,expectedModelSHA256}){
 check(catalog.schema==='yomichi/imported-terrain-cells/1'&&catalog.vertexStride===48&&catalog.allSourceFaceAndVertexBytesPreserved===true,'Invalid terrain catalog');
 check(typeof expectedSourceManifestSHA256==='string'&&/^[0-9a-f]{64}$/.test(expectedSourceManifestSHA256)&&typeof expectedModelSHA256==='string'&&/^[0-9a-f]{64}$/.test(expectedModelSHA256)&&catalog.sourceManifestSHA256===expectedSourceManifestSHA256&&catalog.sourceModel.sourceSHA256===expectedModelSHA256,'Stale terrain source');
 const r=catalog.cells[cell];check(r&&packedBytes instanceof Uint8Array&&packedBytes.byteLength===r.bytes&&await digest(packedBytes)===r.sha256,'Terrain transfer identity mismatch');
 const raw=new Uint8Array(await new Response(new Blob([packedBytes]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer());
 check(raw.byteLength===r.decodedBytes&&await digest(raw)===r.decodedSHA256,'Terrain decoded identity mismatch');
 const v=new DataView(raw.buffer);check(v.byteLength>=20&&String.fromCharCode(...raw.subarray(0,4))==='YGT1'&&v.getUint32(4,true)===1,'Unrecognized terrain cell ABI');
 const x=v.getInt32(8,true),z=v.getInt32(12,true),g=v.getUint32(16,true);
 check(x+':'+z===cell&&g===r.groups,'Wrong terrain cell header');
 let off=20,total=0;const groups=[],seen=new Set();
 for(let i=0;i<g;i++){
  check(off+16<=raw.length,'Truncated terrain group');
  const primitive=v.getUint32(off,true),material=v.getUint32(off+4,true),n=v.getUint32(off+8,true),s=v.getUint32(off+12,true);off+=16;
  check(!seen.has(primitive)&&material<catalog.sourceModel.materials.length&&n>0&&s>0&&off+16*n+52*s<=raw.length,'Invalid terrain group or material');seen.add(primitive);
  const faceIds=new Uint32Array(raw.buffer,off,n);off+=4*n;
  const vertexIds=new Uint32Array(raw.buffer,off,s);off+=4*s;
  const indices=new Uint32Array(raw.buffer,off,n*3);off+=12*n;
  const interleaved=new Float32Array(raw.buffer,off,s*12);off+=48*s;
  check(new Set(faceIds).size===n&&new Set(vertexIds).size===s&&indices.every(k=>k<s)&&interleaved.every(Number.isFinite),'Invalid terrain index/attribute data');
  for(let p=0;p<interleaved.length;p+=12)for(let a=0;a<3;a++)check(interleaved[p+a]>=r.bounds[0][a]&&interleaved[p+a]<=r.bounds[1][a],'Terrain vertex outside conservative bounds');
  groups.push({primitive,material,faceIds,vertexIds,indices,interleaved,vertexStride:48});total+=n;
 }
 check(off===raw.byteLength&&total===r.triangles,'Truncated/trailing terrain packet or face mismatch');
 return {cell,groups,triangleCount:total,bounds:r.bounds,sourceModel:catalog.modelID};
}
