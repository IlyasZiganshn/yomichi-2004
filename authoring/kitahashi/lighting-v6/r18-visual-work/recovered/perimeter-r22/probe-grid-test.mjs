import fs from 'node:fs';
const p=JSON.parse(fs.readFileSync('perimeter-r22/probe-plan.json','utf8')).positions,np=p.length;
const cand=(gridLo,cell,dims)=>{
 const margin=.25,eps=1e-5,delta=Math.hypot(...cell.map(v=>v*.5));let max=0,count=0,where=null,gt24=0;const pair=new Float64Array(np*np);
 for(let i=0;i<np;i++)for(let j=0;j<np;j++)pair[i*np+j]=p[i].reduce((s,v,k)=>s+Math.abs(v-p[j][k])*cell[k],0);
 const d2=new Float64Array(np),dist=new Float64Array(np);
 for(let z=0;z<dims[2];z++)for(let y=0;y<dims[1];y++)for(let x=0;x<dims[0];x++){
 const P=[gridLo[0]+(x+.5)*cell[0],gridLo[1]+(y+.5)*cell[1],gridLo[2]+(z+.5)*cell[2]],q=[Infinity,Infinity,Infinity,Infinity,Infinity];
 for(let i=0;i<np;i++){const a=p[i],d=(a[0]-P[0])**2+(a[1]-P[1])**2+(a[2]-P[2])**2;d2[i]=d;dist[i]=Math.sqrt(d);if(d<q[4]){let j=4;while(j>0&&d<q[j-1]){q[j]=q[j-1];j--;}q[j]=d;}}
 const near=[],keep=[],bound=Math.sqrt(q[4])+2*delta+margin+eps;
 for(let i=0;i<np;i++)if(dist[i]<=bound)near.push(i);
 for(let i of near){let dominated=0;for(let j of near){if(d2[i]-d2[j]-pair[i*np+j]>margin*(dist[i]+dist[j]+2*delta)+eps){dominated++;if(dominated>=5)break;}}if(dominated<5)keep.push(i)}
 if(keep.length>max){max=keep.length;where=P}if(keep.length>24)gt24++;count++;
 }
 return {gridLo,cell,dims,sites:np,cells:count,maxCandidates:max,where,above24:gt24,textureWidth:dims[0]*Math.ceil(max/4)};
};
let q=cand([-48,-2,-82],[2,2,2],[61,10,72]);console.log(JSON.stringify(q));fs.writeFileSync('perimeter-r22/probe-grid-test.json',JSON.stringify(q,null,2));
