// Exact rectangular guard for native planar captures. The old reflected
// camera/projection/cadence are unchanged. Only texels that can be sampled by a
// genuine glass triangle (plus bilinear footprint + floating margin) are drawn.
function mul4(m,p){return[0,1,2,3].map(i=>m[i]*p[0]+m[i+4]*p[1]+m[i+8]*p[2]+m[i+12]);}
function clip(poly,f){let out=[];for(let i=0;i<poly.length;i++){let a=poly[i],b=poly[(i+1)%poly.length],fa=f(a),fb=f(b);
 if(fa>=0)out.push(a);if((fa<0)!==(fb<0)){const t=fa/(fa-fb);out.push(a.map((v,j)=>v+t*(b[j]-v)));}}
 return out;}
export function mirrorWindow(m,plane,glass,w,h){
 let bound=[Infinity,Infinity,-Infinity,-Infinity];
 for(const tri of glass){const j=plane.n.indexOf(1);if(tri.min[j]>plane.d+.056||tri.max[j]<plane.d-.056)continue;
  let p=tri.points.map(q=>mul4(m,q));
  // yMirroredGlass explicitly falls back to a ray probe outside the texture.
  // Clipping in homogeneous space includes the entire near-camera polygon,
  // not just whichever original vertices happen to be in front of the eye.
  p=clip(p,q=>q[3]-1e-6);p=clip(p,q=>q[0]+1.002*q[3]);p=clip(p,q=>1.002*q[3]-q[0]);p=clip(p,q=>q[1]+1.002*q[3]);p=clip(p,q=>1.002*q[3]-q[1]);
  for(let q of p){let x=(q[0]/q[3]*.5+.5)*w,y=(q[1]/q[3]*.5+.5)*h;bound[0]=Math.min(bound[0],x);bound[1]=Math.min(bound[1],y);bound[2]=Math.max(bound[2],x);bound[3]=Math.max(bound[3],y);}
 }
 // Unknown or degenerate bounds are full-size, not an empty capture.
 if(!bound.every(Number.isFinite))return{x:0,y:0,w,h,mvp:m};
 let x=Math.max(0,Math.min(w-1,Math.floor(bound[0])-4)),y=Math.max(0,Math.min(h-1,Math.floor(bound[1])-4)),r=Math.min(w,Math.max(x+1,Math.ceil(bound[2])+4)),t=Math.min(h,Math.max(y+1,Math.ceil(bound[3])+4));
 let cx=(x+r)/w-1,cy=(y+t)/h-1,hx=(r-x)/w,hy=(t-y)/h,k=new Float32Array(m);
 for(let j=0;j<4;j++){k[j*4]=(m[j*4]-cx*m[j*4+3])/hx;k[j*4+1]=(m[j*4+1]-cy*m[j*4+3])/hy;}
 return{x,y,w:r-x,h:t-y,mvp:k};
}
