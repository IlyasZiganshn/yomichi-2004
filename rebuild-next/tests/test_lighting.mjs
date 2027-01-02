import {test} from 'node:test';
import assert from 'node:assert/strict';
import {brdf,directRadiance,indirectRadiance,dielectricSlab,legacyEOverPiToIrradiance,PI} from '../lighting-reference.mjs';
const N=[0,1,0],L=[.6,.8,0],V=[0,.8,.6];
test('BRDF reciprocity: same f when incident and outgoing vectors are swapped',()=>{
 for(const r of [.05,.25,.6,1])for(const m of [0,.5,1]){let a=brdf([.2,.6,.9],m,r,N,V,L),b=brdf([.2,.6,.9],m,r,N,L,V);a.forEach((x,i)=>assert(Math.abs(x-b[i])<1e-12));}
});
test('direct irradiance uses surface cosine and no occluded sunlight',()=>{
 const material={baseColor:[.4,.4,.4],metallic:0,roughness:.5};
 assert.deepEqual(directRadiance(material,N,V,L,[1,1,1],0),[0,0,0]);
 assert.deepEqual(directRadiance(material,N,V,[0,-1,0],[1,1,1],1),[0,0,0]);
 assert(directRadiance(material,N,V,L,[1,1,1],1)[0]>0);
});
test('measured bounce is not darkened by material AO twice',()=>{
 const x={baseColor:[.5,.5,.5],metallic:0,diffuseProbe:[1,1,1],diffuseMeasured:[.3,.3,.3],measuredCoverage:1,materialAO:0,specularRadiance:[0,0,0]};
 let a=indirectRadiance(x);assert(a[0]>0);assert(a.every((v,i)=>Math.abs(v-indirectRadiance({...x,materialAO:1})[i])<1e-12));
 assert.deepEqual(indirectRadiance({...x,measuredCoverage:0}),[0,0,0]);
});
test('thin clear slab conserves energy and absorption increases with density',()=>{
 for(const theta of [0,.0001,.05,.3,.75,1])for(const ior of [1.01,1.33,1.5,2]){
  const clear=dielectricSlab(theta,ior,0),opaque=dielectricSlab(theta,ior,2);
  assert(Math.abs(clear.reflection+clear.transmission-1)<1e-9);
  assert(opaque.transmission<=clear.transmission+1e-9);
  for(const x of [clear,opaque]){assert(Object.values(x).every(v=>Number.isFinite(v)&&v>=0&&v<=1+1e-9));assert(Math.abs(x.reflection+x.transmission+x.absorption-1)<1e-9);}
 }
 assert(Math.abs(dielectricSlab(1,1.5).reflection-2*.04/1.04)<1e-9);
});
test('finite single-scattering white furnace check at moderate roughness/angles',()=>{
 // Midpoint integration of outgoing hemisphere at fixed outgoing V.
 // Does not establish all angular cases, multiscattering or GPU equivalence.
 const n=100,az=180;let max=0;
 for(const angle of [0,.3,.65])for(const metal of [0,.5,1])for(const r of [.3,.5,.8,1]){
  const v=[Math.sin(angle),Math.cos(angle),0];let energy=0;
  for(let i=0;i<n;i++){const y=(i+.5)/n,s=Math.sqrt(1-y*y);for(let j=0;j<az;j++){const a=(j+.5)*2*PI/az;
   energy+=brdf([1,1,1],metal,r,N,v,[s*Math.cos(a),y,s*Math.sin(a)])[0]*y*2*PI/n/az;}}
  max=Math.max(max,energy);assert(energy>=0&&energy<=1.02,'Energy '+energy);
 }
});

test('legacy E/pi is converted once explicitly',()=>{ assert.deepEqual(legacyEOverPiToIrradiance([0,1,2]),[0,PI,2*PI]);assert.throws(()=>legacyEOverPiToIrradiance([0,-1,0]),/Invalid legacy/);});
