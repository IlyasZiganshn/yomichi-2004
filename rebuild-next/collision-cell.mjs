// Conservative spatial index for exact legacy AABB blockers, not a new
// collision mesh. Height policy matches existing ordinary-game collision.
// Source support wires, fences and moving crossing remain separate required
// systems. A missing cell cannot be declared safe until the whole world is sealed.
const check=(v,m)=>{if(!v)throw Error(m)};
const validPoint=(x,z)=>Number.isFinite(x)&&Number.isFinite(z);
const key=(x,z)=>x+':'+z;
export function makeLegacyColliderIndex(solids,{cellSize=8,bodyRadius=.21}={}){
 check(Array.isArray(solids)&&Number.isFinite(cellSize)&&cellSize>=1&&cellSize<=128&&Number.isFinite(bodyRadius)&&bodyRadius>=0&&bodyRadius<=2,'Invalid collider index parameters');
 const bins=new Map(),rows=[];
 for(let i=0;i<solids.length;i++){
  const q=solids[i];check(Array.isArray(q)&&q.length>=6&&q.slice(0,6).every(Number.isFinite)&&q[2]>=0&&q[3]>=0&&q[4]>=0,'Malformed source collider '+i);
  if(!(q[5]<1.6&&q[4]>.24))continue;
  const row={sourceID:i,x:q[0],z:q[1],halfX:q[2]/2+bodyRadius,halfZ:q[3]/2+bodyRadius};rows.push(row);
  const loX=Math.floor((row.x-row.halfX)/cellSize),hiX=Math.floor((row.x+row.halfX)/cellSize),loZ=Math.floor((row.z-row.halfZ)/cellSize),hiZ=Math.floor((row.z+row.halfZ)/cellSize);
  check((hiX-loX+1)*(hiZ-loZ+1)<=100000,'Collider too large for bounded spatial index');
  for(let x=loX;x<=hiX;x++)for(let z=loZ;z<=hiZ;z++){const k=key(x,z);if(!bins.has(k))bins.set(k,[]);bins.get(k).push(row)}
 }
 function blocked(x,z){
  check(validPoint(x,z),'Invalid collision point');
  const bs=bins.get(key(Math.floor(x/cellSize),Math.floor(z/cellSize)))||[];
  return bs.some(q=>Math.abs(x-q.x)<q.halfX&&Math.abs(z-q.z)<q.halfZ);
 }
 return {blocked,sourceColliderCount:solids.length,activeColliderCount:rows.length,cellCount:bins.size,cellSize,bodyRadius,sourceIDs:rows.map(x=>x.sourceID)};
}
export function legacyBoxBlocked(solids,x,z,bodyRadius=.21){
 return solids.some(q=>q[5]<1.6&&q[4]>.24&&Math.abs(x-q[0])<q[2]/2+bodyRadius&&Math.abs(z-q[1])<q[3]/2+bodyRadius);
}
