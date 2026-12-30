#!/usr/bin/env python3
"""Install exact-geometry rendering optimization on a staged Yomichi package."""
import sys, pathlib, shutil
home=pathlib.Path(__file__).resolve().parent
d=pathlib.Path(sys.argv[1]).resolve()
if d.name in {'candidate-v2-play','v2stage'}: raise SystemExit('Do not mutate a frozen QA stage')
def update(name,fn):
 p=d/name;s=p.read_text();t=fn(s);p.write_text(t)
def replace(s,a,b):
 if s.count(a)!=1:raise RuntimeError('expected one anchor '+a[:120])
 return s.replace(a,b,1)
shutil.copy2(home/'visibility.mjs',d/'visibility.mjs')
shutil.copy2(home/'mirror-window.mjs',d/'mirror-window.mjs')
shutil.copy2(home/'frame-timing.mjs',d/'frame-timing.mjs')
def gltf(s):
 s=replace(s,"import {mul} from './math.js';","import {mul} from './math.js';\nimport {prepareRigidGeometry} from './visibility.mjs';")
 s=replace(s,"export async function loadGLTF(g,modelURL,surfaces){","export async function loadGLTF(g,modelURL,surfaces,precalc=null){")
 s=replace(s,"const {d,bin}=split(raw);","if(precalc){const hash=globalThis.crypto?.subtle?Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw))).map(v=>v.toString(16).padStart(2,'0')).join(''):'invalid';if(hash!==precalc.sha256)precalc=null;}\n const {d,bin}=split(raw);")
 return replace(s,"cache.set(key,out);return out;",'''const frozen=out.mat.label!=='Kitahashi | physical rotary grip',occluder=frozen&&out.mat.mode==='OPAQUE',part=frozen&&out.mat.mode!=='BLEND'&&out.tri>=3000;
  let saved=precalc?.primitives?.[key];
  if(saved?.tri!==out.tri)saved=null;
  if(saved){let next=0,valid=Array.isArray(saved.packets)&&Array.isArray(saved.polygons);
   if(valid)for(const p of saved.packets){if(!Number.isInteger(p.count)||p.count<3||p.count%3!==0||p.first!==next||!Array.isArray(p.box)||p.box.length!==2||!p.box.every(v=>v.length===3&&v.every(Number.isFinite))){valid=false;break;}next+=p.count;}
   if(!valid||(next!==0&&next!==out.count)||saved.polygons.some(p=>!(p.length===3||p.length===4)||p.some(v=>v.length!==3||!v.every(Number.isFinite))))saved=null;
  }
  out.prepared=mode===4&&(occluder||part)?(saved||prepareRigidGeometry(readAccessor(a.POSITION),v.indices===undefined?null:readAccessor(v.indices,false),out.tri,occluder,part)):{packets:[],polygons:[]};
  cache.set(key,out);return out;''')
def imports(s):
 s=replace(s,"import {townGLSL,createTownField} from './town-field.mjs';","import {townGLSL,createTownField} from './town-field.mjs';\nimport {worldPolygons,preparedBounds,createVisibility,spans} from './visibility.mjs';")
 s=replace(s,"export async function createImportsRenderer(g,{program,","export async function createImportsRenderer(g,{program,blockerField,")
 s=replace(s,"const meshProgram=program(g,vertex,makeFS(probeGLSL,skyGLSL,roughGLSL,dynamicShadowGLSL)),depthProgram=program(g,vertex,shadow);","""const flags=new URL(location.href).searchParams,exactBaseline=flags.has('exactBaseline'),disableVis=exactBaseline||flags.has('noOcclusion'),active=!!irr.radiance,fullFragment=makeFS(probeGLSL,skyGLSL,roughGLSL,dynamicShadowGLSL);
 // Explicit source specialization, not a driver-dependent promise that dead
 // code frees old sampler uniforms. Reuse identical GGX/lat-long formulas.
 const lat=probeGLSL.match(/vec2 yLatlong\\(vec3 d\\)\\{[^}]+\\}/)?.[0];
 let activeFragment=fullFragment;
 if(active){if(!lat)throw Error('Missing angular lookup ABI');
  activeFragment=makeFS(lat+'\\n',skyGLSL,'uniform highp sampler2D yDFG;\\n',dynamicShadowGLSL).replace('uniform bool iTownActive;','const bool iTownActive=true;');
  const fallback='else{sp=yRoughLight(wp,N,V,nv,max(.32,r),f0);\\n  if(r<.32){vec2 ab=texture(yDFG,vec2(nv,r)).rg;vec3 sharp=yReflection(wp,reflect(-V,N),r)*(f0*ab.x+ab.y);sp=mix(sharp,sp,smoothstep(.1,.32,r));}}';
  if(!activeFragment.includes(fallback))throw Error('Legacy glossy fallback changed');
  activeFragment=activeFragment.replace(fallback,'');
 }
 const fragment=exactBaseline||flags.has('noSpecialize')?fullFragment:activeFragment;
 const meshProgram=program(g,vertex,fragment),depthProgram=program(g,vertex,shadow);
 // Opaque primary camera pass has no possible discard. Avoid the deferred
 // depth test caused by uniform branches and alpha testing in the usual program.
 // Keep a universal exact shader for masked foliage, reflection clip + blend.
 const opaqueProgram=exactBaseline||flags.has('noOpaqueFast')?meshProgram:program(g,vertex,fragment.replace('if(dot(clip,vec4(wp,1.))<0.)discard;','').replace('if(alphaThreshold>=0.&&C.a<alphaThreshold)discard;',''));""")
 s=replace(s,"const mU=new Map(),dU=new Map(),mainU=n=>{if(!mU.has(n))mU.set(n,g.getUniformLocation(meshProgram,n));return mU.get(n);},zU=", "const mU=new Map(),oU=new Map(),dU=new Map(),mainU=n=>{if(!mU.has(n))mU.set(n,g.getUniformLocation(meshProgram,n));return mU.get(n);},opaqueU=n=>{if(!oU.has(n))oU.set(n,g.getUniformLocation(opaqueProgram,n));return oU.get(n);},zU=")
 s=replace(s,"const gpu=await prepareGpuSurfaces(g,doc,base);",'''let precalc=null;
 if(doc.visibilityIndex&&globalThis.crypto?.subtle){const m=doc.visibilityIndex;if(m.url==='visibility-index.json.gz'){
  try{let r=await fetch(new URL(m.url,base));if(r.ok){let a=await r.arrayBuffer(),h=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a))).map(v=>v.toString(16).padStart(2,'0')).join('');
   if(h===m.sha256){if(new Uint8Array(a)[0]===31)a=await new Response(new Blob([a]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();let v=JSON.parse(new TextDecoder().decode(a));if(v.version===1)precalc=v.models;}}
  }catch(e){console.warn('Visibility metadata unavailable; exact runtime preparation used.');}
 }}
 const gpu=await prepareGpuSurfaces(g,doc,base);''')
 s=replace(s,"await loadGLTF(g,u.href,gpu)","await loadGLTF(g,u.href,gpu,precalc&&precalc[row.id]?.sha256===row.sourceSha256?precalc[row.id]:null)")
 s=replace(s,"const batches=[],byMesh=new Map(),bounds=", "const batches=[],byMesh=new Map(),polygons=[],bounds=")
 s=replace(s,"let row={data:new Float32Array([...m,...n,near[0][0],b[0],k,sign]),box,center};", """let row={data:new Float32Array([...m,...n,near[0][0],b[0],k,sign]),box,center,
   packets:node.geom.prepared.packets.map(q=>({...q,box:preparedBounds(q.box,m)}))};
   row.dynamic=node.geom.mat.label==='Kitahashi | physical rotary grip';
   if(!row.dynamic)polygons.push(...worldPolygons(node.geom.prepared.polygons,m,node.geom.mat.double,sign));""")
 s=replace(s,"}g.bindVertexArray(null);\n const shadowSize=", """}g.bindVertexArray(null);
 const visibility=createVisibility(polygons,blockerField?.rectangles??[]);
 const multi=g.getExtension('WEBGL_multi_draw');
 let counts=new Int32Array(32),offsets=new Int32Array(32),instances=new Int32Array(32).fill(1),visStats={};
 const shadowSize=""")
 s=replace(s,"function issue(b,rows,mirror){", "function issue(b,rows,mirror,sub=null){")
 s=replace(s,"let h=b.geom;if(h.ind)g.drawElementsInstanced(h.mode,h.count,h.ind.type,h.ind.off,rows.length);else g.drawArraysInstanced(h.mode,0,h.count,rows.length);return rows.length*h.tri;", """let h=b.geom;
  if(sub&&rows.length===1&&sub.count<h.count){
   let stride=h.ind?(h.ind.type===g.UNSIGNED_BYTE?1:h.ind.type===g.UNSIGNED_SHORT?2:4):1;
   if(multi&&sub.ranges.length>1){
    for(let j=0;j<sub.ranges.length;j++){const p=sub.ranges[j];counts[j]=p.count;offsets[j]=h.ind?h.ind.off+p.first*stride:p.first;}
    if(h.ind)multi.multiDrawElementsInstancedWEBGL(h.mode,counts,0,h.ind.type,offsets,0,instances,0,sub.ranges.length);
    else multi.multiDrawArraysInstancedWEBGL(h.mode,offsets,0,counts,0,instances,0,sub.ranges.length);
   }else{for(const p of sub.ranges){if(h.ind)g.drawElementsInstanced(h.mode,p.count,h.ind.type,h.ind.off+p.first*stride,1);else g.drawArraysInstanced(h.mode,p.first,p.count,1);}}
   return sub.count/3;
  }
  if(h.ind)g.drawElementsInstanced(h.mode,h.count,h.ind.type,h.ind.off,rows.length);else g.drawArraysInstanced(h.mode,0,h.count,rows.length);return rows.length*h.tri;""")
 a=s.index(" function draw(vM,eye,clip,blend,mirror){");b=s.index(" g.frontFace(g.CCW);g.disable(g.CULL_FACE);g.disable(g.BLEND);g.depthMask(true);g.bindVertexArray(null);",a)
 s=s[:a]+""" function draw(vM,eye,clip,blend,mirror,cullM=vM){if(blend&&!hasBlend)return;
  let f=planes(cullM),ordered=[],frustum=0,rejected=0,packetRejected=0;
  if(!disableVis&&!blend)visibility.prepare(cullM,eye,clip,mirror);
  for(let b of batches){
   if((b.geom.mat.mode==='BLEND')!==blend)continue;
   let rows=b.rows.filter(r=>visible(r.box,f,clip));if(!rows.length)continue;
   frustum+=rows.length*b.geom.tri;
   if(!disableVis&&!blend){
    const n=rows.length;rows=rows.filter(r=>r.dynamic||!visibility.hidden(r.box));rejected+=(n-rows.length)*b.geom.tri;
   }
   if(!rows.length)continue;
   let sub=null;
   if(!disableVis&&!blend&&b.rows.length===1&&rows[0].packets.length&&!rows[0].dynamic){
    sub=spans(rows[0].packets,f,clip,visibility);
    if(!sub.count){packetRejected+=b.geom.tri;continue;}
    if(!multi&&sub.ranges.length>3&&sub.count>b.geom.count*.55)sub=null;
    if(sub)packetRejected+=b.geom.tri-sub.count/3;
   }
   ordered.push([b,rows,sub]);
  }
  if(!mirror&&!blend){lastTris=0;lastDraws=0;visStats={...visibility.stats(),frustum,rejected,packetRejected,packCalls:0};}
  if(!ordered.length)return;
  g.enable(g.DEPTH_TEST);g.depthMask(!blend);if(blend){g.enable(g.BLEND);g.blendFunc(g.SRC_ALPHA,g.ONE_MINUS_SRC_ALPHA);}else g.disable(g.BLEND);
  function use(pr,U){
   g.useProgram(pr);optics.bind(pr);dielectric.bind(pr);moving.bindShadow(pr);town.bind(U);bindShadow(pr);bind(2,g.TEXTURE_2D,sm);g.uniform1i(U('oldShadow'),2);g.uniformMatrix4fv(U('oldLM'),false,lm);
   bind(15,g.TEXTURE_2D_ARRAY,env);g.uniform1i(U('diffuseSH'),15);g.uniform3fv(U('sunDir'),SUN);g.uniform3fv(U('sunRGB'),WHITE);g.uniform3fv(U('eye'),eye);g.uniform4fv(U('clip'),clip);g.uniformMatrix4fv(U('vM'),false,vM);
  }
  if(blend){const list=[];for(let [b,rows]of ordered)for(let r of rows)list.push([b,[r],null,(r.center[0]-eye[0])**2+(r.center[1]-eye[1])**2+(r.center[2]-eye[2])**2]);ordered=list.sort((a,b)=>b[3]-a[3]);}
  let current=null,U=mainU,initialized=new Set(),lastMaterial=null,lastTangent=false;
  // Original primitive and instance order stays precisely as authored.
  for(let [b,rows,sub]of ordered){
   let pr=opaqueProgram!==meshProgram&&!mirror&&!blend&&b.geom.mat.mode==='OPAQUE'?opaqueProgram:meshProgram;
   if(pr!==current){current=pr;U=pr===opaqueProgram?opaqueU:mainU;lastMaterial=null;if(initialized.has(pr))g.useProgram(pr);else{initialized.add(pr);use(pr,U);}}
   let tangent=!!b.geom.attrs[5];if(b.geom.mat!==lastMaterial||tangent!==lastTangent){material(b.geom.mat,U,false,tangent);lastMaterial=b.geom.mat;lastTangent=tangent;}let n=issue(b,rows,mirror,sub);
   if(!mirror){lastTris+=n;lastDraws++;if(!blend&&sub)visStats.packCalls+=multi?1:sub.ranges.length;}
  }
"""+s[b:]
 s=replace(s,"drawCalls:lastDraws,shadowDraws,","drawCalls:lastDraws,visibility:{...visStats,enabled:!disableVis,opaqueFast:opaqueProgram!==meshProgram,shaderSpecialized:fragment===activeFragment&&active},shadowDraws,")
 s=replace(s,"draw,bindShadow,stats:()=>({models:","draw,bindShadow,occluded:box=>!disableVis&&!flags.has('noNativeOcclusion')&&visibility.hidden(box),stats:()=>({models:")
 return s
def planar(s):
 s=replace(s,"// Screen-prioritised","import {mirrorWindow} from './mirror-window.mjs';\n// Screen-prioritised")
 s=replace(s,"let fac=new Map(),v=new DataView(geo);","let fac=new Map(),glass=[],pixels=0,fullPixels=0,renderedPlanes=0,reusedPlanes=0,v=new DataView(geo);")
 s=replace(s,"if(Math.abs(n[major])<.98)continue;","""{let pts=[0,28,56].map(o=>[0,4,8].map(a=>v.getFloat32(off+o+a,true)));glass.push({major,points:pts,min:[0,1,2].map(j=>Math.min(...pts.map(p=>p[j]))),max:[0,1,2].map(j=>Math.max(...pts.map(p=>p[j])))});}
  if(Math.abs(n[major])<.98)continue;""")
 s=replace(s,"if(!changed)continue;slot.id=", "if(!changed){reusedPlanes++;continue;}slot.id=")
 s=replace(s,"g.viewport(0,0,ww,hh);g.clear(g.DEPTH_BUFFER_BIT);\n    draw({mvp:slot.m,P:mEye,f:reflect(f,n),rt:reflect(rt,n),up:reflect(up,n),clip:[...n.map(x=>x*sign),-d*sign-.012],w:ww,h:hh});", """const flags=new URL(location.href).searchParams,rect=flags.has('exactBaseline')||flags.has('noMirrorWindow')?{x:0,y:0,w:ww,h:hh,mvp:slot.m}:mirrorWindow(slot.m,pl,glass,ww,hh);
    g.viewport(0,0,ww,hh);g.enable(g.SCISSOR_TEST);g.scissor(rect.x,rect.y,rect.w,rect.h);
    pixels+=rect.w*rect.h;fullPixels+=ww*hh;renderedPlanes++;
    try{draw({mvp:slot.m,cullM:rect.mvp,P:mEye,f:reflect(f,n),rt:reflect(rt,n),up:reflect(up,n),clip:[...n.map(x=>x*sign),-d*sign-.012],w:ww,h:hh});}
    finally{g.disable(g.SCISSOR_TEST);}""")
 s=replace(s,"  bind(p){g.uniform1i(U(p,'yPlaneCount'),selected.length);","  stats:()=>({pixels,fullPixels,renderedPlanes,reusedPlanes,selected:selected.length}),bind(p){g.uniform1i(U(p,'yPlaneCount'),selected.length);")
 return s
def renderer(s):
 s="import {frameTiming} from './frame-timing.mjs';\n"+s
 s=replace(s,"let frameFence=null,waitedFrames=0,queuedDt=0;","let frameFence=null,waitedFrames=0,queuedDt=0;const timing=frameTiming(g,new URL(location.href).searchParams.has('engineProfile'));")
 s=replace(s,"g.deleteSync(frameFence);frameFence=null;","g.deleteSync(frameFence);frameFence=null;timing.completed();")
 s=replace(s,"dt+=queuedDt;queuedDt=0;","timing.frameBegin();dt+=queuedDt;queuedDt=0;")
 s=replace(s,"if(sfDirty){","timing.begin('shadow');if(sfDirty){")
 s=replace(s,"resident.shadow(c.neighbour);","resident.shadow(c.neighbour);timing.end('shadow');")
 s=replace(s,"mirrors.render(P,f,rt,up,mvp,","timing.begin('mirrors');mirrors.render(P,f,rt,up,mvp,")
 s=replace(s,"v.clip,v.w,v.h,true));","v.clip,v.w,v.h,true));timing.end('mirrors');timing.begin('main');")
 s=replace(s,"optics.meter(ct,dt,viewUV);","timing.end('main');timing.begin('post');optics.meter(ct,dt,viewUV);")
 s=replace(s,"frames++;frameFence=g.fenceSync(g.SYNC_GPU_COMMANDS_COMPLETE,0);g.flush();return true;","frames++;timing.end('post');frameFence=g.fenceSync(g.SYNC_GPU_COMMANDS_COMPLETE,0);g.flush();timing.submittedFrame();return true;")
 s=replace(s,"return {world:W,draw,readMeter:","return {world:W,draw,frameTiming:timing.stats,resetTiming:timing.reset,readMeter:")
 s=replace(s,"contextLost:g.isContextLost(),","frameTiming:timing.stats(),contextLost:g.isContextLost(),")
 s=replace(s,"createImportsRenderer(g,{program,probeGLSL","createImportsRenderer(g,{program,blockerField,probeGLSL")
 s=replace(s,"function drawView(vM,vP,vf,vrt,vup,clip,Wv,Hv,passMirror)","function drawView(vM,vP,vf,vrt,vup,clip,Wv,Hv,passMirror,cullM=vM)")
 s=replace(s,"imports.draw(vM,vP,clip,false,passMirror);","imports.draw(vM,vP,clip,false,passMirror,cullM);")
 s=replace(s,"const ct=groups.draw(0,vM,vP,!passMirror)","const ct=groups.draw(0,cullM,vP,!passMirror,imports.occluded)")
 s=replace(s,"v.clip,v.w,v.h,true));timing.end('mirrors');","v.clip,v.w,v.h,true,v.cullM));timing.end('mirrors');")
 s=replace(s,"spatialCells:groups.count,","spatialCells:groups.count,mirrors:mirrors.stats(),")
 s=replace(s,"drawn+=groups.draw(1,mvp,P);","drawn+=groups.draw(1,mvp,P,true,imports.occluded);")
 # All original programs and all subpasses use this same cached U lookup.
 s=replace(s,"const U=(p,n)=>g.getUniformLocation(p,n);","const locations=new WeakMap();const U=(p,n)=>{let m=locations.get(p);if(!m){m=new Map();locations.set(p,m);}if(!m.has(n))m.set(n,g.getUniformLocation(p,n));return m.get(n);};")
 return s
def chunks(s):
 s=replace(s,"idx:[],lo:[1e6","dynamic:false,idx:[],lo:[1e6")
 s=replace(s,"for(let j=0;j<3;j++){b.idx.push(i*3+j);","if(i>=204320&&i<204392)b.dynamic=true;for(let j=0;j<3;j++){b.idx.push(i*3+j);")
 s=replace(s,"function draw(layer,m,P,useOcc=true){let arr=[],rejected=0;","function draw(layer,m,P,useOcc=true,hidden=null){let arr=[],rejected=0,importRejected=0;")
 s=replace(s,"if(oc.hidden(b,cones)){rejected+=b.count/3;continue}arr.push(b);","if(oc.hidden(b,cones)){rejected+=b.count/3;continue}if(hidden&&!b.dynamic&&hidden([b.lo,b.hi])){importRejected+=b.count/3;continue}arr.push(b);")
 s=replace(s,"overdrawAvoided:rejected,visiblePackets:","overdrawAvoided:rejected,importOcclusionAvoided:importRejected,visiblePackets:")
 return s
def gameplay(s):
 # Existing RAF continues simulation independently of GPU fences. Use completed
 # render work as the resolution governor instead of the often-60Hz RAF clock.
 old="if(last&&t-last<1800){emaMs=emaMs*.94+(t-last)*.06;if(!qa&&playing&&t-adaptT>3500){let now=autoScale;if(emaMs>45)autoScale=Math.max(.62,autoScale-.12);else if(emaMs<20)autoScale=Math.min(1,autoScale+.06);if(now!==autoScale)adaptT=t;}}"
 new="""if(!qa&&playing&&!exactBaseline){const perf=rend.frameTiming();if(perf.samples>=3&&perf.samples!==adaptSample&&t-adaptT>1900){adaptSample=perf.samples;let now=autoScale;if(perf.ema>37)autoScale=Math.max(.62,autoScale-(perf.ema>78?.12:.06));else if(perf.ema<19&&t-adaptT>4500)autoScale=Math.min(1,autoScale+.06);if(now!==autoScale)adaptT=t;}}else if(last&&t-last<1800){emaMs=emaMs*.94+(t-last)*.06;if(!qa&&playing&&t-adaptT>3500){let now=autoScale;if(emaMs>45)autoScale=Math.max(.62,autoScale-.12);else if(emaMs<20)autoScale=Math.min(1,autoScale+.06);if(now!==autoScale)adaptT=t;}}"""
 s=replace(s,old,new)
 # Reset benchmark history across actual pauses/resumes. QA forced captures
 # retain the exact fixed render scale as before.
 if 'function start(' in s: pass
 s=replace(s,'function frame(t){if(!playing)return;','function frame(t){if(!playing)return;if(!last){rend.resetTiming();adaptSample=0;}')
 s=replace(s,'let autoScale=1,emaMs=24,adaptT=0;',"let autoScale=1,emaMs=24,adaptT=0,adaptSample=0,exactBaseline=new URL(location.href).searchParams.has('exactBaseline');")
 return s
update('imports-gltf.mjs',gltf);update('imports-render.mjs',imports);update('planars.mjs',planar);update('render.js',renderer);update('chunks.js',chunks);update('main.js',gameplay)
print('Installed conservative camera-specific spans, visibility, exact planar window and opaque shader specialization.')
