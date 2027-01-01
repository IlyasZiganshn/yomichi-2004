import fs from 'fs';import zlib from'zlib';import path from'path';import{pathToFileURL}from'url';import{mirrorWindow}from'./mirror-window.mjs';
const root=path.resolve(process.argv[2]),{mul,persp,look}=await import(pathToFileURL(root+'/math.js')),geo=zlib.gunzipSync(fs.readFileSync(root+'/scene.bin.gz'));
const v=new DataView(geo.buffer,geo.byteOffset,geo.length),fac=new Map(),glass=[];
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
const coord=(m,p)=>[0,1,2,3].map(i=>m[i]*p[0]+m[i+4]*p[1]+m[i+8]*p[2]+m[i+12]);
const lerp=(a,b,c,x,y)=>a.map((v,i)=>v*(1-x-y)+b[i]*x+c[i]*y);
for(let off=0;off<geo.length;off+=84){if(v.getInt8(off+15)!==1)continue;let n=[0,1,2].map(j=>v.getInt8(off+12+j)/127),major=n.map(Math.abs).indexOf(Math.max(...n.map(Math.abs))),pts=[0,28,56].map(o=>[0,4,8].map(a=>v.getFloat32(off+o+a,true)));glass.push({major,points:pts,min:[0,1,2].map(j=>Math.min(...pts.map(p=>p[j]))),max:[0,1,2].map(j=>Math.max(...pts.map(p=>p[j])))});
 if(Math.abs(n[major])<.98)continue;n=[0,0,0];n[major]=1;let d=dot(n,pts[0]),id=major+':'+Math.round(d*24);if(!fac.has(id))fac.set(id,{id,n,d,points:[]});fac.get(id).points.push(...pts);}
function mirror(n,d){let s=new Float32Array(16);for(let j=0;j<3;j++)for(let i=0;i<3;i++)s[4*j+i]=(i===j?1:0)-2*n[i]*n[j];for(let i=0;i<3;i++)s[12+i]=2*d*n[i];s[15]=1;return s}
let sampled=0,passes=0,full=0,pixels=0,max=0,viewsWithMirror=0,all=0;for(let x of [-12,-4,0,5,14,18,24,35,50,57])for(let z of [-58,-30,-12,4,19,23.5,27.37])for(let yaw=0;yaw<Math.PI*2-.01;yaw+=Math.PI/8){
 const P=[x,1.64,z],pitch=-.05,cp=Math.cos(pitch),f=[Math.sin(yaw)*cp,Math.sin(pitch),-Math.cos(yaw)*cp],w=256,h=144,mvp=mul(persp(70*Math.PI/180,w/h),look(P,f));let selected=[];
 for(let pl of fac.values()){if(Math.abs(dot(P,pl.n)-pl.d)<.05)continue;let S=[Infinity,Infinity,-Infinity,-Infinity];for(let p of pl.points){let q=coord(mvp,p);if(q[3]<.06)continue;S[0]=Math.min(S[0],q[0]/q[3]);S[1]=Math.min(S[1],q[1]/q[3]);S[2]=Math.max(S[2],q[0]/q[3]);S[3]=Math.max(S[3],q[1]/q[3]);}
 let s=Math.max(0,Math.min(1,S[2])-Math.max(-1,S[0]))*Math.max(0,Math.min(1,S[3])-Math.max(-1,S[1]));if(s>.002)selected.push({pl,s});}
 selected.sort((a,b)=>b.s-a.s);selected=selected.slice(0,2);all++;if(selected.length)viewsWithMirror++;
 for(let {pl} of selected){let m=mul(mvp,mirror(pl.n,pl.d)),rect=mirrorWindow(m,pl,glass,w,h);
  passes++;full+=w*h;pixels+=rect.w*rect.h;max=Math.max(max,rect.w*rect.h/(w*h));
  for(let r of glass){let j=pl.n.indexOf(1);if(r.min[j]>pl.d+.055||r.max[j]<pl.d-.055)continue;
   for(let i=0;i<=8;i++)for(let k=0;k<=8-i;k++){let p=lerp(...r.points,i/8,k/8);if(Math.abs(p[j]-pl.d)>.055)continue;let a=coord(m,p);if(a[3]<=0)continue;let U=a[0]/a[3]*.5+.5,V=a[1]/a[3]*.5+.5;if(Math.min(U,V,1-U,1-V)<.002)continue;sampled++;
     let X=U*w,Y=V*h;if(X<rect.x+.4&&rect.x!==0||X>rect.x+rect.w-.4&&rect.x+rect.w!==w||Y<rect.y+.4&&rect.y!==0||Y>rect.y+rect.h-.4&&rect.y+rect.h!==h)throw Error('evaluable sample outside guard');}
  }
 }
}
console.log(JSON.stringify({all,viewsWithMirror,passes,sampled,full,pixels,savedFraction:1-pixels/full,maximumFraction:max},null,2))
