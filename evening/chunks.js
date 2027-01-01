import{makeOccluders}from'./occluders.mjs';
// Static index reordering is separate from the canonical triangle IDs used by the physical bake.
// Each packet retains exact vertex IDs. A packet is dropped only when its entire AABB lies outside one clip plane.
export function packets(g,buf,triCount,vao,field,excluded=null){const oc=makeOccluders(field),multi=g.getExtension("WEBGL_multi_draw");let previous={};const dv=new DataView(buf),buckets=new Map();
 for(let i=0;i<triCount;i++){let base=i*84;if(dv.getInt8(base+15)===-1||excluded?.has(i))continue;let layer=dv.getInt8(base+15)===1?1:0,x=0,z=0;
  for(let j=0;j<3;j++){x+=dv.getFloat32(base+28*j,true);z+=dv.getFloat32(base+28*j+8,true)}let key=layer+':'+Math.floor(x/14.25)+':'+Math.floor(z/14.25);let b=buckets.get(key);if(!b){b={layer,dynamic:false,idx:[],lo:[1e6,1e6,1e6],hi:[-1e6,-1e6,-1e6]};buckets.set(key,b)}
  if(i>=204320&&i<204392)b.dynamic=true;for(let j=0;j<3;j++){b.idx.push(i*3+j);for(let k=0;k<3;k++){let val=dv.getFloat32(base+28*j+4*k,true);b.lo[k]=Math.min(b.lo[k],val-.04);b.hi[k]=Math.max(b.hi[k],val+.04)}}}
 let set=[...buckets.values()],indices=new Uint32Array(triCount*3),off=0;for(let b of set){b.first=off;b.count=b.idx.length;indices.set(b.idx,off);off+=b.count;delete b.idx;}
 const ib=g.createBuffer();g.bindVertexArray(vao);g.bindBuffer(g.ELEMENT_ARRAY_BUFFER,ib);g.bufferData(g.ELEMENT_ARRAY_BUFFER,indices,g.STATIC_DRAW);g.bindVertexArray(null);
 let cnt=new Int32Array(set.length),ptr=new Int32Array(set.length);
 function draw(layer,m,P,useOcc=true,hidden=null){let arr=[],rejected=0,importRejected=0;const cones=useOcc?oc.prep(m,P):[];for(let b of set){if(b.layer!==layer)continue;let outside=false;
  for(let a=0;a<3&&!outside;a++)for(let sign of [-1,1]){let bound=m[15]+sign*m[12+a];for(let k=0;k<3;k++){let f=m[k*4+3]+sign*m[k*4+a];bound+=f*(f<0?b.lo[k]:b.hi[k]);}if(bound<0){outside=true;break}}
  if(!outside){if(oc.hidden(b,cones)){rejected+=b.count/3;continue}if(hidden&&!b.dynamic&&hidden([b.lo,b.hi])){importRejected+=b.count/3;continue}arr.push(b);}
 }if(layer===1&&P)arr.sort((a,b)=>{let d=q=>q.lo.reduce((s,x,i)=>s+((x+q.hi[i])/2-P[i])**2,0);return d(b)-d(a)});
 let tris=0,calls=0;for(const b of arr)tris+=b.count/3;
 if(multi&&arr.length>0){const n=arr.length;if(n>cnt.length){cnt=new Int32Array(n);ptr=new Int32Array(n)}for(let i=0;i<n;i++){cnt[i]=arr[i].count;ptr[i]=arr[i].first*4}multi.multiDrawElementsWEBGL(g.TRIANGLES,cnt,0,g.UNSIGNED_INT,ptr,0,n);calls=1}
 else{for(const b of arr){g.drawElements(g.TRIANGLES,b.count,g.UNSIGNED_INT,b.first*4);calls++}}
 if(P&&layer===0)previous={submitted:tris,overdrawAvoided:rejected,importOcclusionAvoided:importRejected,visiblePackets:arr.length,jsDrawCalls:calls,solidCones:cones.length,multi:!!multi};return tris;}
 return{draw,count:set.length,stats:()=>({...previous})};}
