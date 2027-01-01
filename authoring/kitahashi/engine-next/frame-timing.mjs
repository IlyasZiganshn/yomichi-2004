// Optional nonblocking timer queries. Fallback measures actual completed frame
// latency rather than requestAnimationFrame cadence. Profiling only on request.
export function frameTiming(g,profile=false){
 const ext=profile?g.getExtension('EXT_disjoint_timer_query_webgl2'):null;
 let submitted=0,pollAt=0,active=null,pending=[],rows={},phaseCpu={},phaseAt=0,lastCpu={},samples=0,ema=0,latest=0,ignore=true;
 function frameBegin(){submitted=pollAt=performance.now();phaseCpu={};}
 function begin(name){phaseAt=performance.now();if(ext&&pending.length<24){let q=g.createQuery();if(q){g.beginQuery(ext.TIME_ELAPSED_EXT,q);active={q,name};}}}
 function end(name){phaseCpu[name]=(performance.now()-phaseAt);if(active){g.endQuery(ext.TIME_ELAPSED_EXT);pending.push(active);active=null;}}
 function submittedFrame(){lastCpu=phaseCpu;pollAt=performance.now();}
 function completed(){
  const now=performance.now(),ms=now-submitted;
  if(!ignore&&ms>0&&ms<10000){latest=ms;ema=samples?ema*.73+ms*.27:ms;samples++;}
  ignore=false;pollAt=now;
  if(ext){
   if(g.getParameter(ext.GPU_DISJOINT_EXT)){for(const p of pending)g.deleteQuery(p.q);pending=[];rows={};}
   else{let keep=[];for(const p of pending){if(g.getQueryParameter(p.q,g.QUERY_RESULT_AVAILABLE)){let value=g.getQueryParameter(p.q,g.QUERY_RESULT)/1e6;rows[p.name]=value;g.deleteQuery(p.q);}else keep.push(p);}pending=keep;}
  }
 }
 function reset(){ignore=true;ema=0;samples=0;latest=0;}
 return{frameBegin,begin,end,submittedFrame,completed,reset,stats:()=>({samples,ema,latest,cpuMs:lastCpu,gpuMs:ext?rows:null,querySupport:!!ext})};
}
