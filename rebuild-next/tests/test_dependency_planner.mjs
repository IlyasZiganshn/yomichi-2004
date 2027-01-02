import test from 'node:test';
import assert from 'node:assert/strict';
import {planDependencies} from '../dependency-planner.mjs';
const catalog={schema:'yomichi/material-dependency-catalog/1',globalResources:['g'],resources:{g:{bytes:10},a:{bytes:20},b:{bytes:9},c:{bytes:11}},models:{m:{etcBase:['a'],fallback:['a']},n:{etcBase:['a','b'],fallback:['c']},o:{etcBase:['b','c'],fallback:['b']}}};
const plan={requiredModels:['m'],prefetchModels:['n','o'],retainedModels:[]};
test('mandatory never dropped even when over budget',()=>{const p=planDependencies(catalog,plan,{maxTransferBytes:25});assert.equal(p.mandatoryFits,false);assert.deepEqual(p.requiredResources,['a','g']);assert.deepEqual(p.deferredModels,['n','o']);});
test('hash deduplication and atomic optional model group',()=>{const p=planDependencies(catalog,plan,{maxTransferBytes:40});assert.equal(p.requiredTransferBytes,30);assert.equal(p.optionalTransferBytes,9);assert.deepEqual(p.acceptedModels,['n']);assert.deepEqual(p.deferredModels,['o']);});
test('known cached resources cost zero',()=>{const p=planDependencies(catalog,plan,{maxTransferBytes:31,cached:['a','g']});assert.equal(p.requiredTransferBytes,0);assert.equal(p.optionalTransferBytes,20);assert.deepEqual(p.acceptedModels,['n','o']);});
test('unknown data fails rather than truncating',()=>assert.throws(()=>planDependencies(catalog,{...plan,requiredModels:['bad']}),/Unknown model/));
