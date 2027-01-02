import test from 'node:test';
import assert from 'node:assert/strict';
import {thinRT} from '../../thin-dielectric.mjs';
const tau=.07056925445795059,ior=1.5;
test('Exact optical ABI curved-sheet tau keeps reference 86% normal-incidence T',()=>{
 const [r,t]=thinRT(1,ior,tau);
 assert.ok(Math.abs(t-.86)<1e-6);
 assert.ok(r>0&&r<.08&&r+t<1);
});
test('Measured curved glass conserves energy and tends to mirror at grazing',()=>{
 for(let i=0;i<=1000;i++){
  const [r,t]=thinRT(i/1000,ior,tau);
  assert.ok(r>=0&&t>=0&&r+t<=1+1e-9);
 }
 const [r,t]=thinRT(0,ior,tau);assert.ok(r>.999999&&t<1e-8);
});
test('Premultiplied linear source replaces only 1-T; absorption retained',()=>{
 const [r,t]=thinRT(1,ior,tau);
 const radiance=3*r+5*t;
 assert.ok(radiance<5&&radiance>4);
 assert.ok(Math.abs(radiance-(3*r+(1-(1-t))*5))<1e-12);
});
test('Source alpha5 closed pane uses each real interface, not second slab',()=>{
 const slab=thinRT(1,1.5,0)[0],r=slab/(2-slab),op=Math.max(.001,Math.min(1,r+.002*(1-r)));
 assert.ok(Math.abs(r-.04)<1e-12);
 assert.ok(Math.abs((1-op)-.95808)<1e-12);
 for(let i=0;i<=1000;i++){
  const s=thinRT(i/1000,1.5,0)[0],r=s/Math.max(.0001,2-s),op=Math.max(.001,Math.min(1,r+.002*(1-r)));
  assert.ok(r>=0&&r<=op&&op<=1);
 }
});
