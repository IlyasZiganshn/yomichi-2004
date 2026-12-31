import assert from'node:assert/strict';import{createWalkMotion}from'./walk-motion.mjs';
function walk(dt,speed=1.83,options={}){const w=createWalkMotion();let out=[];for(let t=0;t<8-1e-6;t+=dt){out.push(w.advance(speed*dt,dt,options));}return {w,out};}
let a=walk(1/60),b=walk(1/120);
assert(Math.abs(a.w.state().phase-b.w.state().phase)<1e-9);assert(Math.abs(a.w.state().vertical-b.w.state().vertical)<1e-5);
assert(Math.max(...a.out.map(x=>Math.abs(x.vertical)))<=.01801);
assert(Math.max(...a.out.map(x=>Math.abs(x.side)))<=.01201);
assert(Math.max(...a.out.map(x=>Math.abs(x.pitch)))<=.00351);
const r=walk(1/60,3.65,{running:true});assert(Math.max(...r.out.map(x=>Math.abs(x.vertical)))>.02);assert(Math.max(...r.out.map(x=>Math.abs(x.vertical)))<=.02701);
const c={x:2,y:1.605,z:9,pitch:.1,yaw:.4},p=a.w.view(c),q=a.w.view(c,()=>true);assert.equal(q.x,c.x);assert.equal(q.z,c.z);assert.equal(c.y,1.605);assert(Math.abs(p.y-c.y)<=.01801);assert(Math.abs(p.pitch-c.pitch)<=.00351);
for(let i=0;i<120;i++)a.w.advance(0,1/60);assert.equal(a.w.state().amount,0);assert.deepEqual(a.w.view(c),c);
let p1=a.w.advance(.1,.06,{enabled:false});assert.equal(p1.vertical,0);assert.deepEqual(a.w.view(c),c);
const paused=createWalkMotion();paused.advance(0,.12);assert.deepEqual(paused.view(c),c);
console.log('PASS: distance phase, 60/120Hz parity, mild bounds, run and crouch, collision-safe offset, blocked/standing settle, reduced motion zero, physical pose unchanged');
