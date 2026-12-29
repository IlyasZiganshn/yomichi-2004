// A conservative 5-plane visibility cone, shrunk inside an actually opaque 2-triangle rectangle.
// It can exclude an entire padded packet only if every possible point is hidden. No distance fade or fog.
export function makeOccluders(field){
 const rs=(field?.rectangles||[]).map(([axis,...q])=>{const ij=[0,1,2].filter(a=>a!==axis),lo=q.slice(0,3),hi=q.slice(3);let a=lo.map((v,j)=>(v+hi[j])*.5);
  let corners=[[0,0],[1,0],[1,1],[0,1]].map(bits=>{let v=a.slice();for(let k=0;k<2;k++){let j=ij[k];v[j]=bits[k]?hi[j]-.035:lo[j]+.035}return v});
  return{axis,ij,a,lo,hi,corners,area:ij.reduce((v,j)=>v*(hi[j]-lo[j]),1)}});
 function prep(m,P){if(!P||P.length!==3)return [];
  let cand=[];for(const r of rs){const a=r.a,dx=a[0]-P[0],dy=a[1]-P[1],dz=a[2]-P[2],d2=dx*dx+dy*dy+dz*dz,h=Math.abs(P[r.axis]-a[r.axis]);if(h<.16||d2>55*55)continue;
   let max=1e9;for(let j=0;j<3;j++)for(let sg of [-1,1]){let s=m[15]+sg*m[12+j];for(let k=0;k<3;k++){let c=m[k*4+3]+sg*m[k*4+j];s+=c*(c<0?r.lo[k]:r.hi[k]);}max=Math.min(max,s);}
   if(max<0)continue;let score=r.area*h/Math.pow(d2+.01,1.5);if(score>.028)cand.push([score,r]);}
  cand.sort((a,b)=>b[0]-a[0]);return cand.slice(0,18).map(([,r])=>{let p=[],far=[0,0,0];far[r.axis]=Math.sign(r.a[r.axis]-P[r.axis]);p.push([...far,-far[r.axis]*r.a[r.axis]-.025]);let target=r.a.map((q,j)=>q-P[j]);
   for(let j=0;j<4;j++){let u=r.corners[j].map((c,k)=>c-P[k]),v=r.corners[(j+1)%4].map((c,k)=>c-P[k]);let n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]],len=Math.hypot(...n),sign=n.reduce((s,x,k)=>s+x*target[k],0)<0?-1:1;n=n.map(x=>x/len*sign);p.push([...n,-n.reduce((s,x,k)=>s+x*P[k],0)-.005]);}
   return p})}
 function hidden(b,cones){for(const planes of cones){let good=true;for(const [x,y,z,t]of planes){if(x*(x<0?b.hi[0]:b.lo[0])+y*(y<0?b.hi[1]:b.lo[1])+z*(z<0?b.hi[2]:b.lo[2])+t<0){good=false;break}}if(good)return true}return false}
 return{prep,hidden}}
