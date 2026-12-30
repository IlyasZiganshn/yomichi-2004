import assert from'node:assert/strict';
import{createVisibility,preparedBounds,worldPolygons,prepareRigidGeometry,spans,clipPlanes,intersects}from'./visibility.mjs';
const eye=[0,0,0],n=.07,f=180,M=new Float32Array([1,0,0,0,0,1,0,0,0,0,(f+n)/(n-f),-1,0,0,2*f*n/(n-f),0]),I=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];
const square=[[-2,-2,-4],[2,-2,-4],[2,2,-4],[-2,2,-4]];
const mk=(p,double=false)=>createVisibility(worldPolygons([p],I,double,1));
let v=mk(square);v.prepare(M,eye,null,false);
const center=[[-.1,-.1,-6],[.1,.1,-5]],front=[[-.1,-.1,-3],[.1,.1,-2]],edge=[[2.6,-.1,-6],[3.1,.1,-5]],near=[[-.1,-.1,-.13],[.1,.1,.03]];
assert(v.hidden(center));assert(!v.hidden(front));assert(!v.hidden(edge));assert(!v.hidden(near));
let back=mk(square.slice().reverse());back.prepare(M,eye,null,false);assert(!back.hidden(center));
back=mk(square.slice().reverse(),true);back.prepare(M,eye,null,false);assert(back.hidden(center));
v.prepare(M,eye,[1,0,0,0],false);assert(!v.hidden(center));assert(v.hidden([[.7,-.1,-6],[.8,.1,-5]]));
// Camera next to the edge: clipping the real polygon to the near volume must
// not hide any point if the ray does not meet its original triangle(s).
const slant=[[-4,-3,-.01],[4,-3,-6],[4,3,-6],[-4,3,-.01]];
v=mk(slant,true);v.prepare(M,eye,null,false);
let seed=1234567,rand=()=>{seed=(seed*1664525+1013904223)>>>0;return seed/4294967296};
const sub=(a,b)=>a.map((v,i)=>v-b[i]),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
function hit(P,a,b,c){let e=sub(b,a),h=sub(c,a),q=cross(P,h),det=dot(e,q);if(Math.abs(det)<1e-10)return false;let t=a.map(v=>-v),u=dot(t,q)/det;if(u<0||u>1)return false;let r=cross(t,e),w=dot(P,r)/det,k=dot(h,r)/det;return w>=0&&u+w<=1&&k>0&&k<1;}
let hidden=0,samples=0;
for(let i=0;i<15000;i++){const c=[(rand()-.5)*18,(rand()-.5)*12,-.1-rand()*18],r=.01+rand()*.25,b=[c.map(v=>v-r),c.map(v=>v+r)];if(!v.hidden(b))continue;hidden++;
 for(let j=0;j<15;j++){const P=b[0].map((t,k)=>t+rand()*(b[1][k]-t));if(Math.abs(P[0]/P[2])>1||Math.abs(P[1]/P[2])>1)continue;samples++;assert(hit(P,...slant.slice(0,3))||hit(P,slant[0],slant[2],slant[3]),'false conservative reject');}
}
assert(hidden>100);
let pos=new Float32Array([-1,-1,-4,1,-1,-4,1,1,-4,-1,1,-4]),idx=new Uint16Array([0,1,2,0,2,3]);let p=prepareRigidGeometry(pos,idx,2,true,true);
assert.equal(p.polygons.length,1);assert.equal(p.polygons[0].length,4);assert.equal(p.packets.length,1);assert.equal(p.packets[0].count,6);assert.equal(p.packets[0].first,0);
assert.deepEqual(spans([{...p.packets[0],box:preparedBounds(p.packets[0].box,I)}],clipPlanes(M),null,null),{ranges:[{first:0,count:6}],count:6});
console.log(JSON.stringify({passed:true,randomAABBs:15000,hidden,rayProofSamples:samples}));
