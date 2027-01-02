import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {makeLegacyColliderIndex,legacyBoxBlocked} from '../collision-cell.mjs';
const raw=fs.readFileSync(process.argv[2]),manifest=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
assert.equal(createHash('sha256').update(raw).digest('hex'),manifest.files['world.json'].sha256);
const world=JSON.parse(raw),solids=world.solids,i=makeLegacyColliderIndex(solids);
let samples=0;const query=(x,z)=>{assert.equal(i.blocked(x,z),legacyBoxBlocked(solids,x,z),`Collision mismatch at ${x},${z}`);samples++};
for(const q of solids){
 const hx=q[2]/2+.21,hz=q[3]/2+.21;
 for(const eps of [-1e-7,0,1e-7])for(const dx of [-hx,0,hx])for(const dz of [-hz,0,hz])query(q[0]+dx+eps,q[1]+dz-eps);
}
let rng=9272635;
for(let j=0;j<20000;j++){rng=(Math.imul(rng,1664525)+1013904223)>>>0;const x=rng/2**32*160-80;rng=(Math.imul(rng,1664525)+1013904223)>>>0;query(x,rng/2**32*220-160)}
console.log(JSON.stringify({sourceSHA256:manifest.files['world.json'].sha256,sourceBoxes:i.sourceColliderCount,activeBoxes:i.activeColliderCount,cells:i.cellCount,queries:samples,equivalent:true,scope:'static legacy AABB only, not support, fences, crossing or gameplay'},null,2));
