import test from 'node:test';
import assert from 'node:assert/strict';
import {makeLegacyColliderIndex,legacyBoxBlocked} from '../collision-cell.mjs';
test('strict boundary, negative cells, and height predicate',()=>{
 const q=[[-8,-8,2,2,2,0],[1,2,4,3,.24,0],[3,5,2,2,3,1.6]];
 const i=makeLegacyColliderIndex(q);assert.equal(i.activeColliderCount,1);
 for(const x of [-9.21000001,-9.21,-9.20999999,-8,-6.79,-6.78999999])for(const z of [-9.21,-8,-6.79])assert.equal(i.blocked(x,z),legacyBoxBlocked(q,x,z));
 assert.throws(()=>i.blocked(NaN,0));assert.throws(()=>makeLegacyColliderIndex([[0,0,-1,1,1,0]]));
});
