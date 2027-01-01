"""Independent, scene-wide camera update; pass unpacked source/assets containing main.js/render.js/optical-module.js OR source src tree. No changes to geometry, material, skylight, HUD, or manual/reference exposure."""
from pathlib import Path
import re,sys
d=Path(sys.argv[1]);P=Path(__file__).resolve().parent
def rep(s,old,new):
 assert s.count(old)==1,old
 return s.replace(old,new)
p=d/'optical-module.js';m=p.read_text();a=m.index('export const meterFS');b=m.index('export async function loadOptics',a);m=m[:a]+'export const meterFS=`'+(P/'meter.glsl').read_text()+'`;\n'+m[b:]
m=rep(m,'idx=0,rt=[];','idx=0,rt=[],firstReading=true,eyeSeconds=0,eyeFrames=0,eyeLast=0;')
m=rep(m,'let e=(Math.log2(.24694190)+4)/7','let e=(Math.log2(.24694190)+5)/11')
m=rep(m,"g.uniform1f(g.getUniformLocation(m,'dt'),dt);","eyeLast=Math.min(4,Math.max(0,dt));eyeSeconds+=eyeLast;eyeFrames++;g.uniform1f(g.getUniformLocation(m,'dt'),dt);g.uniform1i(g.getUniformLocation(m,'firstReading'),firstReading?1:0);firstReading=false;")
m=rep(m,'bindMeter(p){','''// Explicit diagnostics only: never block a regular frame or download HDR pixels.
 readMeter(){let prev=g.getParameter(g.FRAMEBUFFER_BINDING),v=new Uint8Array(4);g.bindFramebuffer(g.FRAMEBUFFER,ft);g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,rt[idx],0);g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,v);g.bindFramebuffer(g.FRAMEBUFFER,prev);let ev=(v[0]/255+v[1]/65025)*11-5;return {eyeSeconds,eyeFrames,eyeLast,ev,relativeEV:ev-Math.log2(.24694190344),targetEV:v[2]/255*11-5,sceneMeanY:Math.pow(2,v[3]/255*17-12),absoluteGain:Math.pow(2,ev)};},
 bindMeter(p){''');p.write_text(m)
p=d/'render.js';s=p.read_text();s=rep(s,'(m.x+m.y/255.)*7.-4.','(m.x+m.y/255.)*11.-5.');s=rep(s,'return {world:W,draw,diagnostics:', 'return {world:W,draw,readMeter:()=>optics.readMeter(),diagnostics:');p.write_text(s)
p=d/'main.js';s=p.read_text();s=rep(s,'const dt=Math.min(.12,last?(t-last)/1000:0);','const ocularDt=last?Math.max(0,(t-last)/1000):0,dt=Math.min(.12,ocularDt);')
s=rep(s,'rend.draw(C,t/1000,dt);','rend.draw(C,t/1000,ocularDt);')
s=rep(s,'pose:(x,z,yaw,pitch)=>','''eye:()=>rend.readMeter(),naturalPose:(x,z,yaw,pitch)=>{Object.assign(C,{x,z,yaw,pitch});delete C.lockExposure;rend.draw(C,0,0);},pose:(x,z,yaw,pitch)=>''');p.write_text(s)
