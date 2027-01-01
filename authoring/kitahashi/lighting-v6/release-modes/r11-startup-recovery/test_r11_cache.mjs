import {makeDetailCache} from './r9/detail-cache.mjs';
import assert from 'node:assert/strict';
let clock=1000;Object.defineProperty(globalThis,'performance',{value:{now:()=>clock}});
let id=0,live=new Set(),deleted=[],active=0,bind=null,err=0;
const g={ACTIVE_TEXTURE:1,TEXTURE_BINDING_2D:2,TEXTURE0:100,TEXTURE_2D:200,NO_ERROR:0,OUT_OF_MEMORY:1285,isContextLost:()=>false,getParameter:x=>x===1?active:bind,
 activeTexture:x=>active=x,bindTexture:(_,x)=>bind=x,createTexture:()=>{let t={id:++id};live.add(t);return t;},deleteTexture:t=>{live.delete(t);deleted.push(t);},getError:()=>{const e=err;err=0;return e;}};
const c=makeDetailCache(g,{detailBudget:12,detailEdge:1024});
const a={base:'a'},b={base:'b'},d={base:'d'},e={base:'e'};
for(const x of [a,b,d,e])c.register(x,{baseEdge:256,maxEdge:1024,spec:cap=>({edge:cap,cost:6,load:async()=>({upload:()=>{},dispose:()=>{}})})});
const tick=async()=>{c.step();await Promise.resolve();await Promise.resolve();c.step();await Promise.resolve();await Promise.resolve();};
c.want(a,1024,1);c.want(b,1024,2);await tick();await tick();assert.equal(c.stats().detailTextures,2);assert.equal(c.stats().residentEstimate,12);assert.notEqual(c.resolve(a),a);
clock+=3000;c.want(d,1024,1);await tick();assert.equal(c.stats().detailTextures,2);assert.equal(c.resolve(a)===a||c.resolve(b)===b,true);assert.equal(c.stats().peakEstimate,12);assert(c.stats().evictions>=1);
clock+=3000;c.want(e,1024,0);c.step();await Promise.resolve();await Promise.resolve();err=g.OUT_OF_MEMORY;c.step();assert.equal(c.stats().enabled,false);assert.equal(c.resolve(e),e);assert(c.stats().peakEstimate<=12);
console.log(JSON.stringify({report:c.stats(),deleted:deleted.length,live:live.size}));
