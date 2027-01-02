// Exact source catalog inspection from the Aki entrance. No gameplay claim.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {requiredVisibility} from '../visibility-plan.mjs';
import {planDependencies} from '../dependency-planner.mjs';
const [worldFile,depFile]=process.argv.slice(2),world=JSON.parse(fs.readFileSync(worldFile,'utf8')),deps=JSON.parse(fs.readFileSync(depFile,'utf8'));
assert.equal(world.catalogDigestInputs,deps.sourceCatalogDigest);
const eye=[-.28,1.605,14.15],aspect=16/9,fov=66*Math.PI/180,n=.08,f=170;
const mul=(a,b)=>Array.from({length:16},(_,i)=>{let s=0;const c=Math.floor(i/4),r=i%4;for(let k=0;k<4;k++)s+=a[k*4+r]*b[c*4+k];return s});
const q=1/Math.tan(fov/2),proj=[q/aspect,0,0,0,0,q,0,0,0,0,(f+n)/(n-f),-1,0,0,2*f*n/(n-f),0];
const view=[1,0,0,0,0,1,0,0,0,0,1,0,-eye[0],-eye[1],-eye[2],1];
const visible=requiredVisibility(world,{viewProjection:mul(proj,view)});
const placedModels=new Set(world.instances.map(i=>i.model));assert.equal(visible.requiredModels.length,placedModels.size);
const unplacedModels=Object.keys(world.models).filter(m=>!placedModels.has(m));
const p=planDependencies(deps,{...visible,prefetchModels:[],retainedModels:[]},{maxTransferBytes:96*1024**2});
assert.equal(p.mandatoryFits,false);
const fallback=planDependencies(deps,{...visible,prefetchModels:[],retainedModels:[]},{profile:'fallback',maxTransferBytes:96*1024**2});
console.log(JSON.stringify({camera:{eye,fovDeg:66,aspect,near:n,far:f},geometricallyVisibleModels:visible.visibleModels.length,mandatoryModels:visible.requiredModels.length,unplacedModels,conservativeAll:visible.conservativeAll,unproven:visible.unproven,requiredEtcTransferBytes:p.requiredTransferBytes,requiredFallbackTransferBytes:fallback.requiredTransferBytes,proposedColdBudget:96*1024**2,scope:'source dependency audit, not GPU timing or accepted scene; global resources incomplete for full runtime'},null,2));
