import test from 'node:test';import assert from 'node:assert/strict';
import {meteredTarget,adaptExposure} from '../slice/camera-meter.mjs';
const base=1.138688389449667,N=576;
test('neutral outdoor and actual measured dim interior targets',()=>{
 assert.ok(Math.abs(meteredTarget(Array(N).fill(Math.log2(.1927763531759926)),base).target-base)<1e-10);
 assert.equal(meteredTarget(Array(N).fill(Math.log2(.02)),base).target,base*8);
});
test('highlight protection and bounded real-time EV change',()=>{
 const logs=Array(N).fill(Math.log2(.02));logs.fill(Math.log2(2),0,100);
 assert.equal(meteredTarget(logs,base).target,2);
 assert.ok(Math.abs(Math.log2(adaptExposure(base,base*8,2)/base)-.2)<1e-8);
 assert.ok(Math.abs(Math.log2(adaptExposure(base,base/4,2)/base)+.45)<1e-8);
 assert.throws(()=>meteredTarget(Array(N).fill(NaN),base));
});
