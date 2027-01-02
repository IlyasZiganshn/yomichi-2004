import test from 'node:test';
import assert from 'node:assert/strict';
import {frustumPlanes,intersectsFrustum,requiredVisibility} from '../visibility-plan.mjs';
const id=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];
const catalog={scope:'verified-static-imported-models-only',instances:[
 {id:'near',model:'near',cells:['0:0'],bounds:[[-.5,-.5,-.5],[.5,.5,.5]]},
 {id:'straddle',model:'straddle',cells:['1:0'],bounds:[[.9,0,0],[2,.4,.4]]},
 {id:'far',model:'far',cells:['4:0'],bounds:[[7,0,0],[8,1,1]]},
 {id:'shadow',model:'shadow',cells:['3:0'],bounds:[[4,0,0],[5,1,1]]},
 {id:'global',model:'global',cells:null,bounds:[[-10,-10,-10],[10,10,10]]}]};
test('frustum conservative edges',()=>{const p=frustumPlanes(id);assert(intersectsFrustum(catalog.instances[1].bounds,p));assert(!intersectsFrustum(catalog.instances[2].bounds,p));assert.throws(()=>frustumPlanes(Array(16).fill(0)));});
test('unknown shadows/reflections/collisions cannot drop distant geometry',()=>{const p=requiredVisibility(catalog,{viewProjection:id});assert(p.conservativeAll);assert.equal(p.requiredModels.length,5);});
test('explicit complete volumes include casters regardless of frustum',()=>{const p=requiredVisibility(catalog,{viewProjection:id,reflectionProjections:[],shadowCasterBounds:[[[4,0,0],[5,1,1]]],collisionBounds:[[-1,-1,-1],[1,1,1]]});assert(!p.conservativeAll);assert.deepEqual(p.requiredModels,['global','near','shadow','straddle']);assert.deepEqual(p.visibleModels,['near','straddle']);});
