// Exact road surface triangles: walk support from actual mesh rows, not a
// nearest center guess. User movement restricted to supported asphalt strip.
const req=(v,m)=>{if(!v)throw Error(m)};
function bary(x,z,a,b,c){
 const ux=b[0]-a[0],uz=b[2]-a[2],vx=c[0]-a[0],vz=c[2]-a[2],det=ux*vz-uz*vx;
 if(Math.abs(det)<1e-10)return null;
 const qx=x-a[0],qz=z-a[2],s=(qx*vz-qz*vx)/det,t=(ux*qz-uz*qx)/det;
 if(s< -1e-6||t< -1e-6||s+t>1+1e-6)return null;
 return a[1]+s*(b[1]-a[1])+t*(c[1]-a[1]);
}
export function createWestPath(report,loop=null,garden=null){
 req(report?.schema==='yomichi/west-lane-original/1'&&report.supportRows?.length===report.centerRoute?.length&&report.supportRows.length>180&&report.plots?.length===6,'West exact support ABI');
 const tris=[],bins=new Map(),step=2;
 function append(t){
  req(t.length===3&&t.every(q=>q.length===3&&q.every(Number.isFinite)),'Invalid support triangle');
  const r={t,loX:Math.min(...t.map(q=>q[0])),hiX:Math.max(...t.map(q=>q[0])),loZ:Math.min(...t.map(q=>q[2])),hiZ:Math.max(...t.map(q=>q[2]))};tris.push(r);
  for(let x=Math.floor((r.loX-1e-7)/step);x<=Math.floor((r.hiX+1e-7)/step);x++)for(let z=Math.floor((r.loZ-1e-7)/step);z<=Math.floor((r.hiZ+1e-7)/step);z++){const k=x+':'+z;if(!bins.has(k))bins.set(k,[]);bins.get(k).push(r);}
 }
 for(let i=0;i<report.supportRows.length-1;i++){
  let a=report.supportRows[i],b=report.supportRows[i+1];req(a.length===7&&b.length===7&&[...a,...b].every(q=>q.length===3&&q.every(Number.isFinite)),'Invalid asphalt support row');
  for(let j of [2,3]){for(const t of [[a[j],a[j+1],b[j+1]],[a[j],b[j+1],b[j]]])append(t);}
 }
 const baseTriangles=tris.length;
 if(loop){
  req(loop.schema==='yomichi/west-return-loop/1'&&loop.sourceRoadSHA256===report.glbSHA256&&loop.actualRenderedSupportTriangles?.length===574&&loop.existingShoulderSupportTriangles?.length===46&&loop.jointOverlapM2===0,'Loop support identity');
  for(const t of [...loop.actualRenderedSupportTriangles,...loop.existingShoulderSupportTriangles])append(t);
 }
 const loopTriangles=tris.length-baseTriangles;
 if(garden){
  req(loop&&garden.schema==='yomichi/pocket-garden/1'&&garden.sourceLoopSHA256===loop.glbSHA256&&garden.sourceRoadSHA256===report.glbSHA256&&garden.supportTriangles?.length===992&&garden.existingShoulderTriangles?.length===24&&garden.solids?.length===4,'Garden support identity');
  for(const t of [...garden.supportTriangles,...garden.existingShoulderTriangles])append(t);
 }
 function height(x,z){let top=null;for(const r of bins.get(Math.floor(x/step)+':'+Math.floor(z/step))||[]){if(x<r.loX-1e-7||x>r.hiX+1e-7||z<r.loZ-1e-7||z>r.hiZ+1e-7)continue;const v=bary(x,z,...r.t);if(v!==null)top=top===null?v:Math.max(top,v);}return top;}
 // A capsule radius .21 must remain entirely on actual supported paved strip.
 function supported(x,z){return height(x,z)!==null&&[[.21,0],[-.21,0],[0,.21],[0,-.21]].every(([a,b])=>height(x+a,z+b)!==null);}
 return {height,supported,triangles:tris.length,baseTriangles,loopTriangles,gardenTriangles:tris.length-baseTriangles-loopTriangles,solids:report.plots.map(q=>q.solid).concat(garden?.solids||[]),length:report.routeLengthM,loopLength:loop?.routeLengthM||0};
}
