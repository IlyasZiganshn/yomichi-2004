// Conservative CPU residency planner. It reasons about actual transformed
// instance bounds, not only cell centers or camera distance. It is NOT
// an occlusion/HLOD renderer. Unproven reflected, shadow or collision
// scope defaults to all geometry rather than dropping possible casters.
const ok=(p,m)=>{if(!p)throw Error(m)};
const finiteVec=(v,n)=>Array.isArray(v)&&v.length===n&&v.every(Number.isFinite);
const boxValid=b=>Array.isArray(b)&&b.length===2&&b.every(v=>finiteVec(v,3))&&b[0].every((x,i)=>x<=b[1][i]);
export function frustumPlanes(matrix){
  ok(finiteVec(matrix,16),'View-projection must be 16 finite elements');
  const getRow=i=>[matrix[i],matrix[i+4],matrix[i+8],matrix[i+12]];
  const w=getRow(3),planes=[];
  for(let axis=0;axis<3;axis++)for(const sign of [-1,1]){
    const r=getRow(axis),p=w.map((x,i)=>x+sign*r[i]),length=Math.hypot(...p.slice(0,3));
    ok(length>1e-12,'Degenerate projection plane');planes.push(p.map(v=>v/length));
  }
  return planes;
}
export function intersectsFrustum(box,planes){
  ok(boxValid(box)&&Array.isArray(planes)&&planes.length===6&&planes.every(p=>finiteVec(p,4)),'Invalid frustum or AABB');
  return planes.every(p=>p[3]+p.slice(0,3).reduce((s,n,i)=>s+n*box[n>=0?1:0][i],0)>=-1e-5);
}
export function intersectsBounds(a,b){
  ok(boxValid(a)&&boxValid(b),'Invalid AABB');return a[0].every((x,i)=>x<=b[1][i]&&b[0][i]<=a[1][i]);
}
export function requiredVisibility(catalog,{viewProjection,reflectionProjections,shadowCasterBounds,collisionBounds}={}){
  ok(catalog.scope==='verified-static-imported-models-only','Verified scene required');
  const views=[frustumPlanes(viewProjection)],unknown=[];
  if(!Array.isArray(reflectionProjections))unknown.push('reflection scope');else for(const m of reflectionProjections)views.push(frustumPlanes(m));
  if(!Array.isArray(shadowCasterBounds))unknown.push('shadow caster scope');else ok(shadowCasterBounds.every(boxValid),'Invalid shadow caster volume');
  if(!boxValid(collisionBounds))unknown.push('collision scope');
  const mandatory=new Set(),visible=new Set(),requiredCells=new Set();
  for(const i of catalog.instances){
    if(i.cells===null){mandatory.add(i.model);continue}
    ok(boxValid(i.bounds)&&Array.isArray(i.cells),'Unverified instance bounds '+i.id);
    const inView=views.some(p=>intersectsFrustum(i.bounds,p));if(inView)visible.add(i.model);
    const needed=unknown.length||inView||shadowCasterBounds.some(v=>intersectsBounds(i.bounds,v))||intersectsBounds(i.bounds,collisionBounds);
    if(needed){mandatory.add(i.model);for(const k of i.cells)requiredCells.add(k)}
  }
  return {requiredModels:[...mandatory].sort(),requiredCells:[...requiredCells].sort(),visibleModels:[...visible].sort(),conservativeAll:!!unknown.length,unproven:unknown,streamingReady:false};
}
