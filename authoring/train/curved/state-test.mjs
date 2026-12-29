import fs from 'node:fs';import assert from 'node:assert/strict';
const railURL='data:text/javascript;base64,'+fs.readFileSync(new URL('./rail-pose.mjs',import.meta.url)).toString('base64');
const raw=fs.readFileSync(new URL('./crossing.js',import.meta.url),'utf8').replace("'./rail-pose.mjs'",JSON.stringify(railURL));
const {createCrossing}=await import('data:text/javascript;base64,'+Buffer.from(raw).toString('base64'));const {railPose}=await import(railURL);
const A={x:0,z:-24},B={x:0,z:-35},C={x:0,z:-29.95},events=[];
let cfg={firstWait:[.1,.1],between:[5,5],retry:[2,2],warn:1,maxHold:2,lower:1.5,preTrain:1.5,raise:1.5,after:1};
const X=createCrossing({cfg,random:()=>0,onEvent:e=>events.push(e)});let held=false,released=false,openedWhileMoving=false,soundStarts=0,soundEnds=0,prevSound=false,phaseLog=[],lastPhase='',maxAxleError=0,steps=0,minTailAtOpen=1e9,first;
for(let i=0;i<5000;i++){
 let p=X.step(.02,A,true,i<220?[C]:[]);
 if(i<220){assert(!p.train.visible,'Train cannot spawn with another human in crossing');if(p.hold>0)held=true;}
 if(p.phase!==lastPhase){phaseLog.push([p.phase,Number(p.time.toFixed(3)),p.train.front,p.train.tail,p.train.visible]);lastPhase=p.phase;}
 if(p.train.visible){
  steps++;for(const c of p.train.cars){
   const a=railPose(c.s-5.17),b=railPose(c.s+5.17);assert(Math.abs(c.O[0]-(a.x+b.x)/2)<1e-10);assert(Math.abs(c.O[2]-(a.z+b.z)/2)<1e-10);
   for(let j=0;j<6;j++){const d=c.joints[j],q=railPose(d.s);maxAxleError=Math.max(maxAxleError,Math.abs(d.pos[0]-q.x),Math.abs(d.pos[2]-q.z));assert(Math.abs(Math.hypot(...d.axis)-1)<1e-10);assert(Math.abs(d.pos[1]-(.139+(j<4?.43:0)))<1e-9)}
  }
  if(p.phase==='departing'){openedWhileMoving=true;minTailAtOpen=Math.min(minTailAtOpen,p.train.tail*p.train.heading);assert(p.entryAllowed&&!X.blocksMove(A,B));}
  else{assert(!p.entryAllowed&&X.blocksMove(A,B));}
 }
 if(p.train.soundActive&&!prevSound)soundStarts++;
 if(!p.train.soundActive&&prevSound)soundEnds++;
 prevSound=p.train.soundActive;
 if(!p.train.visible&&p.cycle>1&&openedWhileMoving&&!p.entryAllowed){released=true;}
 if(p.phase==='warning'){assert(X.blocksMove(A,C));assert(!X.blocksMove(C,A));}
}
assert(held&&openedWhileMoving&&soundStarts>=2&&soundEnds>=1&&maxAxleError===0);assert(minTailAtOpen>4.60);
const F=createCrossing({cfg:{firstWait:[100,100]},random:()=>.5});const t0=F.snapshot().time;
assert(Math.abs(F.step(1.5,A).time-t0-1.5)<1e-8,'active clock follows real seconds');
let t1=F.snapshot().time;assert.equal(F.step(90,A,false).time,t1,'paused/hidden duration never accumulated');
let snap=F.step(5,A,true);assert(Math.abs(snap.time-t1-2)<1e-8);assert.equal(snap.clock.discardedForegroundSeconds,3);
const result={foregroundElapsedClock:true,hiddenTimeIgnored:true,steps,held,openedWhileMoving,minTailAtOpen,maxAxleError,soundStarts,soundEnds,events:events.filter(x=>['train-start','train-end','track-cleared'].includes(x.type)),phaseLog};console.log(JSON.stringify(result,null,2));
