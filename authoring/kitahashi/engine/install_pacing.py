"""Bound unsignalled GPU work to one frame, without ever freezing player input."""
from pathlib import Path
import sys
d=Path(sys.argv[1]);p=d/'render.js';s=p.read_text()
if 'frameFence='not in s:
 a='function draw(c,time,dt=1/60){';assert s.count(a)==1
 s=s.replace(a,'''let frameFence=null,waitedFrames=0,queuedDt=0;
function draw(c,time,dt=1/60,immediate=false){
 if(g.isContextLost())return false;
 if(frameFence){
  if(immediate||time===0)g.finish();
  const check=g.clientWaitSync(frameFence,0,0);
  if(check===g.TIMEOUT_EXPIRED&&!immediate&&time!==0){waitedFrames++;queuedDt+=dt;return false;}
  g.deleteSync(frameFence);frameFence=null;
 }
 dt+=queuedDt;queuedDt=0;''')
 a='g.drawArrays(g.TRIANGLES,0,3);frames++;}';assert s.count(a)==1
 s=s.replace(a,"g.drawArrays(g.TRIANGLES,0,3);frames++;frameFence=g.fenceSync(g.SYNC_GPU_COMMANDS_COMPLETE,0);g.flush();return true;}")
 s=s.replace('diagnostics:()=>({frames,hdr,','diagnostics:()=>({frames,waitedFrames,hdr,')
 p.write_text(s)
p=d/'main.js';s=p.read_text()
if 'rendered=rend.draw('not in s:
 a='rend.draw(C,t/1000,ocularDt);if(pendingShot)';assert s.count(a)==1
 s=s.replace(a,'const rendered=rend.draw(C,t/1000,ocularDt);if(pendingShot&&rendered)')
 p.write_text(s)
print('Bound frame queue. P capture waits for actual completed draw.')
