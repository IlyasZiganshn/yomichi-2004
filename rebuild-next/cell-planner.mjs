// Spatial dependency planning only. Required cells must come from a complete
// visibility/shadow/collision system. Radius selection is for PRE-FETCH only;
// do not render solely the cells near the camera or distant buildings vanish.
const validCell=/^-?\d+:-?\d+$/;
function invariant(p,m){if(!p)throw Error(m)}
function coord(k){return k.split(':').map(Number)}
function ids(catalog,cells){
  const out=new Set(catalog.globalModels);
  for(const k of cells){invariant(validCell.test(k),'Invalid cell key');for(const m of catalog.cells[k]?.models||[])out.add(m);}
  return out;
}
export function planCells(catalog,{requiredCells=[],position,velocity=[0,0,0],prefetchRadius=48,predictSeconds=2,retainedCells=[],retainRadius=72}={}){
  invariant(catalog.scope==='verified-static-imported-models-only','Verified spatial catalog required');
  invariant([position,velocity].every(v=>Array.isArray(v)&&v.length===3&&v.every(Number.isFinite)),'Invalid camera coordinates');
  invariant(Number.isFinite(prefetchRadius)&&prefetchRadius>=0&&Number.isFinite(predictSeconds)&&predictSeconds>=0&&Number.isFinite(retainRadius)&&retainRadius>=prefetchRadius,'Invalid planner radii');
  const required=new Set(requiredCells);for(const k of required)invariant(validCell.test(k),'Invalid required cell');
  const prefetch=new Set(),retained=new Set();
  const future=[position[0]+velocity[0]*predictSeconds,position[2]+velocity[2]*predictSeconds];
  function distance(k,x,z){const [cx,cz]=coord(k),s=catalog.cellSizeM;
    const dx=Math.max(cx*s-x,0,x-(cx+1)*s),dz=Math.max(cz*s-z,0,z-(cz+1)*s);return Math.hypot(dx,dz)}
  for(const k of Object.keys(catalog.cells))if(!required.has(k)&&Math.min(distance(k,position[0],position[2]),distance(k,...future))<=prefetchRadius)prefetch.add(k);
  for(const k of retainedCells)if(catalog.cells[k]&&!required.has(k)&&!prefetch.has(k)&&distance(k,position[0],position[2])<=retainRadius)retained.add(k);
  const mandatory=ids(catalog,required),lookahead=ids(catalog,prefetch),keep=ids(catalog,retained);
  const seen=new Set(mandatory);const unique=set=>[...set].filter(id=>{if(seen.has(id))return false;seen.add(id);return true}).sort();
  const costs=ids=>{const hashes=new Set();let total=0;for(const id of ids){const m=catalog.models[id];invariant(m,'Missing model dependency '+id);if(!hashes.has(m.sourceSha256)){total+=m.decodedBytes;hashes.add(m.sourceSha256)}}return total;};
  return {requiredCells:[...required].sort(),prefetchCells:[...prefetch].sort(),retainedCells:[...retained].sort(),requiredModels:[...mandatory].sort(),prefetchModels:unique(lookahead),retainedModels:unique(keep),requiredDecodedBytes:costs(mandatory),plannedDecodedBytes:costs(seen)};
}
