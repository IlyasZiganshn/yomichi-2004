// Bounded high-resolution residency. The low mip texture is always complete;
// a high texture is published only after every mip was uploaded successfully.
// Uploads happen between render frames, never from a fetch callback.
const MiB=1024*1024;
export function makeDetailCache(g,budget){
 const entries=new Map();let ready=null,loading=false,resident=0,peak=0,uploads=0,evictions=0,failed=0,disabled=false,wantCalls=0,knownRequests=0;
 const now=()=>performance.now();
 const sizeEstimate=(w,h)=>{let n=0;for(;;){n+=w*h*4;if(w===1&&h===1)return n;w=Math.max(1,w>>1);h=Math.max(1,h>>1)}};
 function register(base,spec){if(budget.detailBudget>0&&spec.maxEdge>spec.baseEdge)entries.set(base,{base,...spec,wanted:0,priority:Infinity,seen:0,dropUntil:0,detail:null,bytes:0,edge:0});}
 function want(base,cap,priority){
  wantCalls++;const e=entries.get(base);if(!e||disabled)return;knownRequests++;const t=now(),edge=Math.min(cap,budget.detailEdge,e.maxEdge);
  if(edge<=e.baseEdge)return;
  // Priority follows the current position rather than a historic closest point.
  if(t-e.seen>160){e.wanted=edge;e.priority=priority;}else{e.wanted=Math.max(e.wanted,edge);e.priority=Math.min(e.priority,priority);}
  e.seen=t;
 }
 function candidates(){
  const t=now();if(disabled||budget.detailBudget<=0)return [];
  return [...entries.values()].filter(e=>t-e.seen<15000&&t>=e.dropUntil&&e.wanted>Math.max(e.baseEdge,e.edge)).sort((a,b)=>a.priority-b.priority||b.wanted-a.wanted);
 }
 function removable(e,selected,t){return e!==selected&&e.detail&&(t-e.seen>1500||e.priority>selected.priority+4);}
 function makeRoom(e,need,apply){
  let total=resident-e.bytes;
  const victims=[...entries.values()].filter(v=>removable(v,e,now())).sort((a,b)=>(now()-a.seen>1500?-1:0)-(now()-b.seen>1500?-1:0)||b.priority-a.priority);
  let n=0;while(total+need>budget.detailBudget&&n<victims.length)total-=victims[n++].bytes;
  if(total+need>budget.detailBudget)return false;
  if(apply){for(let i=0;i<n;i++)drop(victims[i],true);if(e.detail)drop(e,false);}
  return true;
 }
 function drop(e,cooldown){g.deleteTexture(e.detail);resident-=e.bytes;e.detail=null;e.edge=0;e.bytes=0;evictions++;if(cooldown)e.dropUntil=now()+2200;}
 function choose(){for(const e of candidates()){
   let cap=e.wanted;for(let k=0;k<4&&cap>Math.max(e.baseEdge,e.edge);k++,cap=Math.floor(cap/2)){
    const s=e.spec(cap);if(s&&s.edge>Math.max(e.baseEdge,e.edge)&&makeRoom(e,s.cost,false))return {e,s};
   }
  }return null;}
 function start(){if(loading||ready||g.isContextLost()||disabled)return;
  const sel=choose();if(!sel)return;loading=true;
  sel.s.load().then(payload=>{if(g.isContextLost()||disabled){payload.dispose?.();return;}ready={...sel,payload};}).catch(()=>{sel.e.dropUntil=now()+4000;failed++;}).finally(()=>{loading=false;});
 }
 function step(){if(g.isContextLost())return false;let changed=false;
  if(ready){const {e,s,payload}=ready;ready=null;
   if(now()-e.seen<15000&&s.edge>Math.max(e.baseEdge,e.edge)&&makeRoom(e,s.cost,true)){
    // Keep the caller's active binding untouched. All commands are serialized here.
    const active=g.getParameter(g.ACTIVE_TEXTURE);g.activeTexture(g.TEXTURE0);const prev=g.getParameter(g.TEXTURE_BINDING_2D);let tex=null;
    try{tex=g.createTexture();if(!tex)throw Error('Texture allocation failed');g.bindTexture(g.TEXTURE_2D,tex);payload.upload(g);
     const err=g.getError();if(err!==g.NO_ERROR||g.isContextLost())throw Error('Detail upload WebGL '+err);
     e.detail=tex;e.edge=s.edge;e.bytes=s.cost;resident+=s.cost;peak=Math.max(peak,resident);uploads++;changed=true;
    }catch{if(tex)g.deleteTexture(tex);e.dropUntil=now()+10000;failed++;disabled=true;}
    finally{g.bindTexture(g.TEXTURE_2D,prev);g.activeTexture(active);}
   }
   payload.dispose?.();
  }
  start();return changed;
 }
 return {register,want,resolve:t=>entries.get(t)?.detail||t,step,hasPending:()=>!disabled&&(loading||!!ready||!!choose()),sizeEstimate,
  stats:()=>({enabled:budget.detailBudget>0&&!disabled,eligible:entries.size,residentEstimate:resident,peakEstimate:peak,budget:budget.detailBudget,uploads,evictions,failed,wantCalls,knownRequests,wantedEntries:[...entries.values()].filter(e=>e.wanted>e.baseEdge).length,pending:loading||!!ready,detailTextures:[...entries.values()].filter(e=>e.detail).length,
   maxResidentEdge:Math.max(0,...[...entries.values()].map(e=>e.edge))})};
}
