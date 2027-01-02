// CPU transfer plan, not a streaming renderer. Models in mandatory cells
// and the declared global resources can never be discarded to fit budget.
// Prefetch is an incremental set, with exact content-hash deduplication.
const assert=(p,m)=>{if(!p)throw new Error(m)};
export function planDependencies(catalog,modelPlan,{profile='etcBase',maxTransferBytes=Infinity,cached=[]}={}){
  assert(catalog.schema==='yomichi/material-dependency-catalog/1','Wrong material catalog');
  assert(['etcBase','fallback'].includes(profile),'Unsupported texture profile');
  assert(maxTransferBytes===Infinity||Number.isSafeInteger(maxTransferBytes)&&maxTransferBytes>=0,'Invalid budget');
  const resident=new Set(cached), required=new Set(catalog.globalResources),optional=new Set();
  const valid=(id)=>{const r=catalog.resources[id];assert(r&&Number.isSafeInteger(r.bytes)&&r.bytes>=0,'Unknown resource '+id);return r};
  const deps=(id)=>{const m=catalog.models[id];assert(m&&Array.isArray(m[profile]),'Unknown model '+id);return m[profile]};
  for(const id of resident)valid(id);
  for(const id of modelPlan.requiredModels)for(const h of deps(id))required.add(h);
  const bytes=(set)=>[...set].reduce((a,h)=>a+(resident.has(h)?0:valid(h).bytes),0);
  const needed=bytes(required),mandatoryFits=needed<=maxTransferBytes,accepted=[],deferred=[];
  // Near/future models should be supplied in a priority order by the
  // caller. Each group is atomic; half a model cannot satisfy residency.
  let remaining=maxTransferBytes-needed;
  const seen=new Set(modelPlan.requiredModels);
  for(const id of [...modelPlan.prefetchModels,...modelPlan.retainedModels]){
    if(seen.has(id))continue;seen.add(id);
    const delta=new Set(deps(id).filter(h=>!required.has(h)&&!optional.has(h)));
    const b=bytes(delta);
    if(!mandatoryFits||b>remaining){deferred.push(id);continue}
    accepted.push(id);for(const h of delta)optional.add(h);remaining-=b;
  }
  return {profile,mandatoryFits,requiredTransferBytes:needed,optionalTransferBytes:bytes(optional),
    requiredResources:[...required].sort(),prefetchResources:[...optional].sort(),acceptedModels:accepted,deferredModels:deferred,
    missingRequiredResources:[...required].filter(h=>!resident.has(h)).sort(),streamingReady:false};
}
