import test from 'node:test';
import assert from 'node:assert/strict';
import {verifyWestMeta,expandedShader} from '../slice/west-expanded-lightfield.mjs';
import {meshFragment,nativeFragment} from '../slice/shaders.mjs';
import {westExpandedBinding} from '../slice/west-expanded-binding.mjs';
const H='a'.repeat(64),A=Array(8).fill(H),B={metadataSHA256:H,inputDigest:H,canonicalGeometry:H,artSHA256:A};
const names=['hinata','w4','e5','w6-g','w7-g','w7-u','w8-g','w9-g','w9-u','w10-g','w10-u','w11-g'];
function fixture(){
 const r={schema:'yomichi/west-neighborhood-candidate-lightfield/1',sourceManifestSHA256:'a80905955b67e06cb09215d7ffd49212c84e74895acc2d1af920d8c88b3db266',sourceRegistrySHA256:'b4ea05053d89f3b9bb7643166f135cae0b912749956ee1f4616698465d04014a',sourceArtSHA256:A,sourceTriangles:6327907,probeCount:234,inputDigest:H,canonicalGeometry:H,runtimeApproval:false,roomOrder:names,roomBounds:{},domains:{outdoor:{origin:[-82,-.15,-46],dim:[101,35,73],stepM:1,stepXYZ:[1,.25,1],probeCount:96}},specularMips:Array(6).fill({}),probeInfo:{count:234,height:8}};
 let z=0,x=0,y=0;
 for(const [i,n]of names.entries()){const lo=[i-30,.2,-7],hi=[i-27,2.45,-4],origin=lo.map(x=>x+.025),dim=hi.map((x,j)=>Math.ceil((x-.025-origin[j])/.25)+1);r.roomBounds[n]=[lo,hi];r.domains[n]={origin,dim,stepM:.25,probeCount:[30,18,18,8,8,8,8,8,8,8,8,8][i],irrZ:7*z,selZ:z};x=Math.max(x,dim[0]);y=Math.max(y,dim[1]);z+=dim[2];}
 r.indoorAtlas={irrDim:[x,y,z*7],selDim:[x,y,z]};return r;
}
test('unbound physical field fails closed; 12 distinct room domain metadata validates',()=>{
 const r=fixture();assert.equal(verifyWestMeta(r,B),true);assert.throws(()=>verifyWestMeta(r,null));assert.throws(()=>verifyWestMeta({...r,sourceTriangles:6143177},B));
 if(westExpandedBinding)assert.match(westExpandedBinding.metadataSHA256,/^[0-9a-f]{64}$/);
 r.domains['w7-u'].irrZ=0;assert.throws(()=>verifyWestMeta(r,B));
});
test('actual mesh and native shader sources gain static branches, exterior bounds and no dynamic domain loop',()=>{
 const r=fixture();
 for(const source of [meshFragment,nativeFragment]){
  const s=expandedShader(source,r,B);assert.ok(s.includes('return 12;'));assert.ok(s.includes('if(rid==12)'));assert.ok(s.includes('vec3(100.000000000,34.000000000,72.000000000)'));assert.ok(!s.includes('vec3(36.,8.,72.)'));assert.equal(s.split('int roomIndex(vec3 p){').length,2);assert.ok(s.includes('vec2 probeUV(vec3 d){'));
 }
});
