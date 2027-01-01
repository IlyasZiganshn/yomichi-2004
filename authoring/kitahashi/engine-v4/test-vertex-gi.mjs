import assert from'node:assert/strict';import zlib from'zlib';import cryptoNode from'crypto';import{loadVertexGI}from'./vertex-gi.mjs';
const hash=b=>cryptoNode.createHash('sha256').update(b).digest('hex');
const modelHash='a'.repeat(64),geom='b'.repeat(64),canon='c'.repeat(64);
const irr={inputDigest:geom},doc0={models:[{id:'wall',adaptedSourceSha256:modelHash}],instances:[{model:'wall'}]};
const node={nodeIndex:0,meshIndex:0,primitiveIndex:0,geom:{attrs:[{count:1}],mode:4,mat:{mode:'OPAQUE',label:'wall'}}};
// Positive measured front, no sampled rear. Both are exactly half-float texels.
const bytes=new Uint16Array([0x3c00,0x3800,0x3400,0x3c00,0,0,0,0]),raw=Buffer.from(bytes.buffer),packed=zlib.gzipSync(raw);
const j0={version:1,texelsPerVertex:2,encoding:'rgba16f-linear-irradiance-valid',width:2,height:1,bin:'surface-gi.bin.gz',inputDigest:geom,canonicalGeometry:canon,entries:[{instanceIndex:0,modelId:'wall',nodeIndex:0,meshIndex:0,primitiveIndex:0,vertexCount:1,baseTexel:0,adaptedSourceSha256:modelHash}],sha256:hash(packed),rawHash:hash(raw)};
function fakeGL(){let g={MAX_COMBINED_TEXTURE_IMAGE_UNITS:1,MAX_VERTEX_TEXTURE_IMAGE_UNITS:2,MAX_VERTEX_ATTRIBS:3,MAX_TEXTURE_SIZE:4,TEXTURE0:20,TEXTURE_2D:21,RGBA16F:22,RGBA:23,HALF_FLOAT:24,TEXTURE_MIN_FILTER:25,TEXTURE_MAG_FILTER:26,TEXTURE_WRAP_S:27,TEXTURE_WRAP_T:28,NEAREST:29,CLAMP_TO_EDGE:30,uploaded:null,boundUniform:null,getParameter:k=>[0,32,16,16,2048][k],createTexture:()=>({}),activeTexture:()=>{},bindTexture:()=>{},texParameteri:()=>{},texImage2D(...a){g.uploaded=a.at(-1).slice();},uniform1i(n,v){g.boundUniform=[n,v];}};return g;}
function setField(j,pak=packed){let b=Buffer.from(JSON.stringify(j)),doc={...doc0,surfaceGI:{url:'surface-gi.json',sha256:hash(b)}};globalThis.fetch=async u=>new Response(String(u).endsWith('.json')?b:pak);return doc;}
let g=fakeGL(),v=await loadVertexGI(g,setField(j0),irr,new URL('https://local.invalid/imports/placements.json'));
assert.equal(v.offset(0,'wall',node),0);assert.equal(v.offset(2,'wall',node),-1);v.assertUsed();v.bind(x=>x);assert.deepEqual(g.boundUniform,['iVertexGI',16]);assert.deepEqual(g.uploaded,bytes);assert.equal(v.stats().vertices,1);
assert.throws(()=>v.offset(0,'wall',{...node,geom:{...node.geom,mode:5}}),/mismatched/);
await assert.rejects(loadVertexGI(fakeGL(),setField({...j0,inputDigest:'bad'}),irr,new URL('https://local.invalid/imports/placements.json')),/stale/);
await assert.rejects(loadVertexGI(fakeGL(),setField({...j0,entries:[{...j0.entries[0],adaptedSourceSha256:'bad'}]}),irr,new URL('https://local.invalid/imports/placements.json')),/wrong placed/);
await assert.rejects(loadVertexGI(fakeGL(),setField({...j0,entries:[...j0.entries,...j0.entries]}),irr,new URL('https://local.invalid/imports/placements.json')),/duplicate/);
globalThis.fetch=()=>{throw Error('No field should fetch when unmarked')};let absent=await loadVertexGI(fakeGL(),doc0,irr,new URL('https://local.invalid/imports/placements.json'));assert.equal(absent.offset(0,'wall',node),-1);assert.equal(absent.stats().active,false);
console.log('PASS: loader decoded true front/back half texels; no-GPU fake tests for metadata/source/geometry/duplicate/format rejection, absent marker fallback.');
