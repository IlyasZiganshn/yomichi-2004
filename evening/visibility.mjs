// Conservative culling only. No LOD swaps, simplified silhouettes, depth reads or
// occlusion feedback lag. Every rejected AABB is behind strictly covered cells.
export const GRID_W=64,GRID_H=36;
const GUARD_M=.035,GUARD_CELL=.035;
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const sub=(a,b)=>a.map((v,i)=>v-b[i]);
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const point=(p,i)=>[p[3*i],p[3*i+1],p[3*i+2]];
const tx=(m,p)=>[0,1,2].map(i=>m[i]*p[0]+m[i+4]*p[1]+m[i+8]*p[2]+m[i+12]);
const empty=()=>[[Infinity,Infinity,Infinity],[-Infinity,-Infinity,-Infinity]];
function include(box,p){for(let i=0;i<3;i++){box[0][i]=Math.min(box[0][i],p[i]);box[1][i]=Math.max(box[1][i],p[i]);}}
export function preparedBounds(b,m,pad=.015){const out=empty();
 for(let x of [b[0][0],b[1][0]])for(let y of [b[0][1],b[1][1]])for(let z of [b[0][2],b[1][2]])include(out,tx(m,[x,y,z]));
 for(let j=0;j<3;j++){out[0][j]-=pad;out[1][j]+=pad;}return out;}
export function clipPlanes(m){return [[0,1],[0,-1],[1,1],[1,-1],[2,1],[2,-1]].map(([r,s])=>[0,1,2,3].map(i=>m[i*4+3]+s*m[i*4+r]));}
export function intersects(b,f,clip){for(const q of f){if(q[3]+q[0]*b[q[0]>=0?1:0][0]+q[1]*b[q[1]>=0?1:0][1]+q[2]*b[q[2]>=0?1:0][2]<0.)return false;}
 if(clip&&clip[3]+clip[0]*b[clip[0]>=0?1:0][0]+clip[1]*b[clip[1]>=0?1:0][1]+clip[2]*b[clip[2]>=0?1:0][2]<0.)return false;return true;}
function area3(a,b,c){const v=cross(sub(b,a),sub(c,a));return Math.hypot(...v);}
function vertexKey(p){return p.join(',');}
function edgeKey(p,q){let a=vertexKey(p),b=vertexKey(q);return a<b?a+'|'+b:b+'|'+a;}
// Try only exactly shared edges. Never span a hole or non-coplanar surface.
function joinTriangles(p,q){
 for(let i=0;i<3;i++)for(let j=0;j<3;j++){
  const a=p[i],b=p[(i+1)%3],d=p[(i+2)%3],e=q[j],f=q[(j+1)%3],c=q[(j+2)%3];
  if(vertexKey(a)!==vertexKey(f)||vertexKey(b)!==vertexKey(e))continue;
  const n=cross(sub(b,a),sub(d,a)),len=Math.hypot(...n),dist=Math.abs(dot(n,sub(c,a)))/Math.max(len,1e-30);
  const scale=Math.max(...[sub(a,b),sub(a,c),sub(a,d)].map(v=>Math.hypot(...v)));
  if(len===0||dist>scale*1e-8)continue;
  const quad=[a,c,b,d];let valid=true;
  for(let k=0;k<4;k++){let v=cross(sub(quad[(k+1)%4],quad[k]),sub(quad[(k+2)%4],quad[(k+1)%4]));
   if(dot(v,n)<=len*1e-12){valid=false;break;}}
  if(valid)return quad;
 }return null;
}
// Contiguous, original index/vertex spans. No geometry reorder, no extra GPU
// index allocations, and exact primitive order whenever every span survives.
export function prepareRigidGeometry(pos,idx,triCount,opaque,partition){
 let packet=[],occ=[],minScore=Infinity;const n=idx?idx.length:pos.length/3;
 if(n%3!==0||n/3!==triCount)return {packets:[],polygons:[]};
 const get=i=>point(pos,idx?idx[i]:i);
 // Around 800--1500 triangles per draw packet; bounded between 2 and 32.
 // Contiguous blocks preserve precise coplanar tie-breaking exactly.
 let span=partition?Math.ceil(Math.max(768,triCount/32)):triCount,local=empty();
 for(let t=0;t<triCount;t++){let a=get(3*t),b=get(3*t+1),c=get(3*t+2);
  if(partition){include(local,a);include(local,b);include(local,c);if((t+1)%span===0||t+1===triCount){const start=t+1-((t%span)+1);packet.push({first:start*3,count:(t+1-start)*3,box:local});local=empty();}}
  if(opaque){
   const e=area3(a,b,c);
   // For speed hold a capped rolling reservoir of the largest real faces.
   // Anything omitted merely becomes transparent to *the culling test*.
   if(e>minScore||occ.length<192){if(e>1e-10)occ.push({p:[a,b,c],score:e});
    if(occ.length>=384){occ.sort((a,b)=>b.score-a.score);occ.length=192;minScore=occ.at(-1).score;}}
  }
 }
 if(occ.length>192){occ.sort((a,b)=>b.score-a.score);occ.length=192;}
 const edges=new Map(),used=new Set(),polygons=[];
 for(let i=0;i<occ.length;i++)for(let j=0;j<3;j++){
  let p=occ[i].p,k=edgeKey(p[j],p[(j+1)%3]);if(!edges.has(k))edges.set(k,[]);edges.get(k).push(i);}
 for(let i=0;i<occ.length;i++){if(used.has(i))continue;let p=occ[i].p,merged=null,partner=-1;
  for(let j=0;j<3&&!merged;j++){const key=edgeKey(p[j],p[(j+1)%3]);
   for(const k of edges.get(key)){if(k===i||used.has(k))continue;merged=joinTriangles(p,occ[k].p);if(merged){partner=k;break;}}}
  if(merged){used.add(partner);polygons.push(merged);}else polygons.push(p);
 }
 return{packets:packet,polygons};
}
export function worldPolygons(polys,m,double,sign){
 const out=[];for(const p of polys){const q=p.map(v=>tx(m,v)),area=.5*(area3(...q.slice(0,3))+(q.length===4?area3(q[0],q[2],q[3]):0));if(area<.085)continue;
 // sign controls the GL front-face setting; the projection adds mirror parity.
 const box=empty();q.forEach(v=>include(box,v));out.push({p:q,double,sign,box,area});}
 return out;
}
function clipPoly(poly,plane){let out=[];for(let k=0;k<poly.length;k++){let a=poly[k],b=poly[(k+1)%poly.length],fa=plane(a),fb=plane(b);
 if(fa>=0)out.push(a);
 if((fa<0)!==(fb<0)){let t=fa/(fa-fb);out.push(a.map((v,i)=>v+t*(b[i]-v)));}}
 return out;}
function project(m,p){const [x,y,z]=p;let a=m[0]*x+m[4]*y+m[8]*z+m[12],b=m[1]*x+m[5]*y+m[9]*z+m[13],c=m[2]*x+m[6]*y+m[10]*z+m[14],d=m[3]*x+m[7]*y+m[11]*z+m[15];return[a,b,c,d];}
function boundsCells(m,b){
 let l=Infinity,r=-Infinity,s=Infinity,t=-Infinity,z=Infinity;
 for(let x of [b[0][0],b[1][0]])for(let y of [b[0][1],b[1][1]])for(let zz of [b[0][2],b[1][2]]){
  let a=project(m,[x,y,zz]);if(a[3]<.10||a[2]+a[3]<.015)return null;
  const u=(a[0]/a[3]*.5+.5)*GRID_W,v=(a[1]/a[3]*.5+.5)*GRID_H;
  l=Math.min(l,u);r=Math.max(r,u);s=Math.min(s,v);t=Math.max(t,v);z=Math.min(z,a[3]);}
 return [Math.max(0,Math.floor(l-GUARD_CELL)),Math.min(GRID_W,Math.ceil(r+GUARD_CELL)),Math.max(0,Math.floor(s-GUARD_CELL)),Math.min(GRID_H,Math.ceil(t+GUARD_CELL)),z];
}
export function createVisibility(polygons,nativeRectangles=[]){
 const all=polygons.slice();for(const row of nativeRectangles){const [axis,...r]=row,lo=r.slice(0,3),hi=r.slice(3),ij=[0,1,2].filter(i=>i!==axis),p=[];
  if(ij.some(i=>hi[i]-lo[i]<=.12))continue;
  for(const [a,b]of [[0,0],[1,0],[1,1],[0,1]]){let q=lo.map((v,i)=>(v+hi[i])*.5);q[ij[0]]=a?hi[ij[0]]-.035:lo[ij[0]]+.035;q[ij[1]]=b?hi[ij[1]]-.035:lo[ij[1]]+.035;p.push(q);}
  let box=empty();p.forEach(q=>include(box,q));all.push({p,double:true,sign:1,box,area:(hi[ij[0]]-lo[ij[0]])*(hi[ij[1]]-lo[ij[1]])});}
 const depth=new Float64Array(GRID_W*GRID_H),cache=new Map();let matrix=null,diagnostics={polygons:all.length,covered:0,contributed:0,eligible:0};
 function prepare(m,eye,clip,mirror){
  matrix=m;const key=Array.from(m).join(',')+';'+(clip||[]).join(',')+';'+mirror;
  if(cache.has(key)){const c=cache.get(key);depth.set(c.depth);diagnostics=c.diag;return;}
  depth.fill(Infinity);let candidates=[],planes=clipPlanes(m);
  for(const c of all){if(!intersects(c.box,planes,clip))continue;
   let d2=0;for(let j=0;j<3;j++){const o=eye[j]<c.box[0][j]?c.box[0][j]-eye[j]:eye[j]>c.box[1][j]?eye[j]-c.box[1][j]:0;d2+=o*o;}
   if(c.area/(d2+.02)<.0007)continue;
   let xy=[],far=-Infinity,poly=c.p;
   // Crop only towards *inside* the true rendered volume. This retains a
   // large real wall when an edge crosses the eye/near plane, while leaving
   // a margin from reflection clipping and any FP rounding in the shader.
   if(clip&&(clip[0]||clip[1]||clip[2]))poly=clipPoly(poly,v=>clip[0]*v[0]+clip[1]*v[1]+clip[2]*v[2]+clip[3]-.02);
   if(poly.length<3)continue;
   let q=poly.map(v=>project(m,v));
   if(q.some(a=>a[3]<.105))q=clipPoly(q,a=>a[3]-.105);
   if(q.some(a=>a[2]+a[3]<.014))q=clipPoly(q,a=>a[2]+a[3]-.014);
   if(q.some(a=>a[3]-a[2]<.000002))q=clipPoly(q,a=>a[3]-a[2]-.000002);
   if(q.length<3)continue;
   for(const a of q){xy.push([(a[0]/a[3]*.5+.5)*GRID_W,(a[1]/a[3]*.5+.5)*GRID_H]);far=Math.max(far,a[3]);}
   let polygonArea=0;for(let j=0;j<xy.length;j++){let p=xy[j],q=xy[(j+1)%xy.length];polygonArea+=p[0]*q[1]-p[1]*q[0];}
   if(Math.abs(polygonArea)<2.3)continue;
   if(!c.double&&((polygonArea<0)!==((c.sign<0)!==mirror)))continue;
   if(polygonArea<0)xy.reverse();
   let loX=Math.max(0,Math.ceil(Math.min(...xy.map(p=>p[0]))+GUARD_CELL)),hiX=Math.min(GRID_W,Math.floor(Math.max(...xy.map(p=>p[0]))-GUARD_CELL)),loY=Math.max(0,Math.ceil(Math.min(...xy.map(p=>p[1]))+GUARD_CELL)),hiY=Math.min(GRID_H,Math.floor(Math.max(...xy.map(p=>p[1]))-GUARD_CELL));
   if(hiX<=loX||hiY<=loY)continue;
   candidates.push({xy,far:far+GUARD_M,loX,hiX,loY,hiY,score:(hiX-loX)*(hiY-loY)/(1+.02*far)});
  }
  candidates.sort((a,b)=>b.score-a.score);let contributed=0,covered=0;
  // Cap only occluder effort, not rendering. A cap can reduce culling, never
  // falsely reject. Each cell needs all four corners strictly inside a face.
  for(const c of candidates.slice(0,520)){
   const edges=[];for(let i=0;i<c.xy.length;i++){let a=c.xy[i],b=c.xy[(i+1)%c.xy.length],ex=b[0]-a[0],ey=b[1]-a[1],u=-ey,v=ex,k=ey*a[0]-ex*a[1];
    edges.push([u,v,k+Math.min(0,u)+Math.min(0,v)-GUARD_CELL*Math.hypot(u,v)]);}
   let hit=false;
   for(let y=c.loY;y<c.hiY;y++)for(let x=c.loX;x<c.hiX;x++){let at=y*GRID_W+x;if(depth[at]<=c.far)continue;
    if(edges.every(([a,b,d])=>a*x+b*y+d>0)){if(depth[at]===Infinity)covered++;depth[at]=c.far;hit=true;}}
   if(hit)contributed++;
  }
  diagnostics={polygons:all.length,eligible:candidates.length,covered,contributed};
  if(cache.size>=4)cache.delete(cache.keys().next().value);cache.set(key,{depth:depth.slice(),diag:diagnostics});
 }
 function hidden(b){if(!matrix)return false;let c=boundsCells(matrix,b);if(!c)return false;let [lx,hx,ly,hy,z]=c;if(hx<=lx||hy<=ly)return false;z-=GUARD_M;
  for(let y=ly;y<hy;y++)for(let x=lx;x<hx;x++)if(depth[y*GRID_W+x]>=z)return false;return true;}
 return{prepare,hidden,stats:()=>diagnostics};
}
// Coalesce contiguous ranges; selection never alters selected triangle order.
export function spans(packets,plane,clip,vis){let ranges=[],count=0;
 for(const p of packets){if(!intersects(p.box,plane,clip)||vis?.hidden(p.box))continue;count+=p.count;
  let old=ranges.at(-1);if(old&&old.first+old.count===p.first)old.count+=p.count;else ranges.push({first:p.first,count:p.count});}
 return{ranges,count};}
