// Verified decoded-GLB residency for the independent next-generation renderer.
// CPU bytes only: GPU buffers, image decode and texture residency need separate
// allocation accounting. Same decoded hash = same resident data, regardless of URL.
const HEX=/^[a-f0-9]{64}$/;
const ensure=(p,m)=>{if(!p)throw new Error(m)};
async function hash(bytes, crypto){return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('')}
async function readBounded(stream, limit){
  ensure(stream && Number.isSafeInteger(limit) && limit>=0,'Invalid resource stream/limit');
  const reader=stream.getReader();const chunks=[];let total=0;
  try{
    for(;;){const {done,value}=await reader.read();if(done)break;total+=value.byteLength;
      if(total>limit){await reader.cancel();throw Error('Resource exceeds declared byte bound');}chunks.push(value);}
  }finally{reader.releaseLock();}
  const result=new Uint8Array(total);let offset=0;
  for(const chunk of chunks){result.set(chunk,offset);offset+=chunk.byteLength;}
  return result.buffer;
}
function resourceURL(base,path){
  ensure(typeof path==='string'&&path.length>0&&!/[\\:%?#]/.test(path)&&!path.startsWith('/')&&path.split('/').every(x=>x&&x!=='.'&&x!=='..'),'Invalid packaged resource path');
  const u=new URL(path,base);ensure(u.origin===base.origin&&u.pathname.startsWith(base.pathname),'Resource escapes package');return u.href;
}
function validate(meta){
  ensure(HEX.test(meta.sourceSha256)&&HEX.test(meta.transportSha256)&&Number.isSafeInteger(meta.transferBytes)&&meta.transferBytes>0&&Number.isSafeInteger(meta.decodedBytes)&&meta.decodedBytes>0,'Invalid model descriptor');
}
export class ResourcePool{
  #entries=new Map();#running=0;#queue=[];#used=0;#reserved=0;#stamp=0;
  constructor({baseURL,budgetBytes,maxConcurrent=2,fetchImpl=globalThis.fetch,cryptoImpl=globalThis.crypto}={}){
    this.base=new URL(baseURL);ensure(this.base.pathname.endsWith('/')&&!this.base.search&&!this.base.hash,'Base must be a package directory URL');
    ensure(Number.isSafeInteger(budgetBytes)&&budgetBytes>0&&Number.isInteger(maxConcurrent)&&maxConcurrent>0&&maxConcurrent<=8,'Invalid pool budget');
    ensure(typeof fetchImpl==='function'&&cryptoImpl?.subtle,'Fetch and SHA-256 required');
    this.budget=budgetBytes;this.maxConcurrent=maxConcurrent;this.fetchImpl=fetchImpl;this.crypto=cryptoImpl;
  }
  stats(){return {residentBytes:this.#used,reservedBytes:this.#reserved,budgetBytes:this.budget,entries:this.#entries.size,running:this.#running,queued:this.#queue.length,pinned:[...this.#entries.values()].filter(e=>e.pins>0).length}}
  #makeRoom(n){
    const idle=[...this.#entries.values()].filter(e=>e.state==='ready'&&e.pins===0).sort((a,b)=>a.stamp-b.stamp);
    while(this.#used+this.#reserved+n>this.budget&&idle.length){const e=idle.shift();this.#entries.delete(e.key);this.#used-=e.size;e.buffer=null;}
    ensure(this.#used+this.#reserved+n<=this.budget,'Decoded resource residency budget exhausted; reduce requested set or provide HLOD');
  }
  #schedule(task){return new Promise((resolve,reject)=>{this.#queue.push({task,resolve,reject});this.#pump();})}
  #pump(){while(this.#running<this.maxConcurrent&&this.#queue.length){const {task,resolve,reject}=this.#queue.shift();this.#running++;Promise.resolve().then(task).then(resolve,reject).finally(()=>{this.#running--;this.#pump();})}}
  async #load(meta,url){
    const response=await this.fetchImpl(url,{cache:'default'});
    ensure(response.ok,'GLB HTTP '+response.status);
    const packed=await readBounded(response.body,Math.max(meta.transferBytes,meta.decodedBytes));
    const h=await hash(packed,this.crypto);const u=new Uint8Array(packed);
    // GitHub Pages may deliver raw gzip or transparently decode it.
    if(h===meta.sourceSha256&&packed.byteLength===meta.decodedBytes)return packed;
    ensure(packed.byteLength===meta.transferBytes&&h===meta.transportSha256,'GLB transport digest mismatch');
    ensure(u[0]===31&&u[1]===139,'Unexpected GLB transport encoding');
    const decoded=await readBounded(new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip')),meta.decodedBytes);
    ensure(decoded.byteLength===meta.decodedBytes&&await hash(decoded,this.crypto)===meta.sourceSha256,'GLB decoded digest mismatch');
    return decoded;
  }
  async acquire(meta){
    validate(meta);const url=resourceURL(this.base,meta.path);const key=meta.sourceSha256;
    let e=this.#entries.get(key);
    if(e){ensure(e.size===meta.decodedBytes,'Conflicting decoded descriptor');e.pins++;e.stamp=++this.#stamp;}
    else{
      this.#makeRoom(meta.decodedBytes);
      e={key,size:meta.decodedBytes,pins:1,stamp:++this.#stamp,state:'pending',buffer:null,promise:null};
      this.#entries.set(key,e);this.#reserved+=e.size;
      e.promise=this.#schedule(()=>this.#load(meta,url)).then(buffer=>{
        this.#reserved-=e.size;this.#used+=e.size;e.buffer=buffer;e.state='ready';return buffer;
      },error=>{this.#reserved-=e.size;this.#entries.delete(key);throw error});
    }
    const bytes=await e.promise;let released=false;
    // The buffer is shared and must be treated as immutable. Copy before
    // modifying or transferring ownership to a worker.
    return {bytes,sha256:key,release:()=>{if(released)return;released=true;e.pins--;e.stamp=++this.#stamp;}};
  }
  clearIdle(){for(const e of this.#entries.values())if(e.state==='ready'&&e.pins===0){this.#entries.delete(e.key);this.#used-=e.size;e.buffer=null;}}
}
