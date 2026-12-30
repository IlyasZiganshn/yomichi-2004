// Original skinned vertex rig from ddd, 66 joints. Quaternius motion is retargeted offline.
// 3x4 palettes, evaluated once per frame; WebGL2 vertex shader skins both visible mesh and sun silhouette.
import {loadGLTF} from './imports-gltf.mjs';
import {mul,ortho,look} from './math.js';
const HD='#version 300 es\nprecision highp float;precision highp int;\n';
const VS=HD+`
layout(location=0)in vec3 bp;layout(location=1)in vec3 bn;layout(location=2)in vec2 uv;
layout(location=3)in vec4 jt;layout(location=4)in vec4 wt;
uniform vec4 rsPose[198];uniform mat4 vp;uniform vec3 origin;uniform vec2 axis;
out vec3 wp,wn;out vec2 texUV;
void main(){vec4 a=vec4(0.),b=a,c=a;for(int k=0;k<4;k++){int bone=int(jt[k]+.25);float w=wt[k];
a+=w*rsPose[3*bone];b+=w*rsPose[3*bone+1];c+=w*rsPose[3*bone+2];}
vec4 v=vec4(bp,1.);vec3 p=vec3(dot(a,v),dot(b,v),dot(c,v)),n=vec3(dot(a.xyz,bn),dot(b.xyz,bn),dot(c.xyz,bn));
mat2 r=mat2(axis.x,-axis.y,axis.y,axis.x);p.xz=r*p.xz;n.xz=r*n.xz;wp=origin+p;wn=normalize(n);texUV=uv;gl_Position=vp*vec4(wp,1.);}`;
const DEPTH=HD+'void main(){}';
function fs(dyn,imp){return HD+dyn+imp+`
in vec3 wp,wn;in vec2 texUV;out vec4 outColour;
uniform sampler2D alb;uniform highp sampler2DShadow oldSM;uniform mat4 oldLM;uniform vec3 sunDir,sunRGB,eye;uniform vec4 clip;uniform vec3 rsSH[9];
void main(){if(dot(clip,vec4(wp,1.))<0.)discard;
vec3 col=texture(alb,texUV).rgb,N=normalize(wn);if(!gl_FrontFacing)N=-N;vec3 V=normalize(eye-wp),L=sunDir,H=normalize(L+V);
vec3 A=.28209479*rsSH[0]+.48860251*(N.y*rsSH[1]+N.z*rsSH[2]+N.x*rsSH[3])+1.09254843*(N.x*N.y*rsSH[4]+N.y*N.z*rsSH[5]+N.x*N.z*rsSH[7])+.31539157*(3.*N.z*N.z-1.)*rsSH[6]+.54627422*(N.x*N.x-N.y*N.y)*rsSH[8];
vec3 q=(oldLM*vec4(wp+N*.016,1.)).xyz*.5+.5;float os=1.;if(min(min(q.x,q.y),q.z)>.0&&max(max(q.x,q.y),q.z)<1.)os=texture(oldSM,vec3(q.xy,q.z-.00035));
float lit=os*crossingVisibility(wp,N)*importedVisibility(wp,N),nl=max(dot(N,L),0.),nv=max(.001,dot(N,V)),nh=max(dot(N,H),0.);
float r=.72,a4=r*r*r*r,d=nh*nh*(a4-1.)+1.,D=a4/max(.00001,3.14159*d*d),G=.5/max(.0001,nl*sqrt(nv*nv*(1.-a4)+a4)+nv*sqrt(nl*nl*(1.-a4)+a4));
vec3 F=vec3(.035)+.965*pow(1.-max(dot(H,V),0.),5.);outColour=vec4(max(vec3(.0),col*.965*max(A,vec3(.001))+sunRGB*nl*lit*(col*(1.-F)+3.14159*D*G*F)),1.);
}`;}
export async function createResidentRenderer(g,{program,bytes,SUN,WHITE,lm,sm,imports,moving,dyn,imp}){
 let [model,cfg,motion,irr]=await Promise.all([loadGLTF(g,new URL('./imports/residents/kana.glb',location.href).href),fetch('imports/residents/kana.motion.json').then(r=>r.json()),bytes('imports/residents/kana.motion.bin.gz'),fetch('imports/irradiance.json').then(r=>r.json())]);if(cfg.version!==1)throw Error('Resident motion version');
 let data=cfg.streams,bones=cfg.jointCount,binds=data.positions.elements[0],layers=new Float32Array(motion,data.palettes.byteOffset,data.palettes.byteLength/4),palette=new Float32Array(bones*12);
 const geom=model.nodes[0].geom,va=g.createVertexArray();g.bindVertexArray(va);
 function upload(i,size,type,norm,buffer,name){const a=data[name];if(a.elements[0]!==binds)throw Error('Resident attribute length');let b=g.createBuffer();g.bindBuffer(g.ARRAY_BUFFER,b);g.bufferData(g.ARRAY_BUFFER,new Uint8Array(buffer,a.byteOffset,a.byteLength),g.STATIC_DRAW);g.enableVertexAttribArray(i);g.vertexAttribPointer(i,size,type,norm,0,0);}
 upload(0,3,g.FLOAT,false,motion,'positions');upload(1,3,g.BYTE,true,motion,'normals');upload(3,4,g.UNSIGNED_BYTE,false,motion,'joints');upload(4,4,g.UNSIGNED_BYTE,true,motion,'weights');let a=geom.attrs[2];g.bindBuffer(g.ARRAY_BUFFER,a.buf);g.enableVertexAttribArray(2);g.vertexAttribPointer(2,a.size,a.type,a.norm,a.stride,a.off);
 g.bindBuffer(g.ELEMENT_ARRAY_BUFFER,geom.ind.buf);g.bindVertexArray(null);if(bones!==66||g.getParameter(g.MAX_VERTEX_UNIFORM_VECTORS)<212)throw Error('Resident palette limit');const poseStamp=new WeakMap();let serial=0;
 let pr=program(g,VS,fs(dyn,imp)),dp=program(g,VS,DEPTH);const uniform=new WeakMap(),U=(p,n)=>{if(!uniform.has(p))uniform.set(p,new Map());let m=uniform.get(p);if(!m.has(n))m.set(n,g.getUniformLocation(p,n));return m.get(n)};
 let state=null,pair=[0,0],sh=new Float32Array(27),shadowFrames=0,draws=0,lastKey='',ray=null;
 function frames(n,t){const c=cfg.clips[n],u=(t%c.duration)/c.duration*c.count,i=Math.floor(u);return [(c.first+i)*bones*12,(c.first+(i+1)%c.count)*bones*12,u-i];}
 function prepare(s){if(!s)return false;state=s;const key=[s.x,s.z,s.clock,s.blend,s.yaw,s.clip,s.prev].join('/');if(key===lastKey)return false;lastKey=key;
  let [i,j,f]=frames(s.clip,s.clock),[k,l,h]=frames(s.prev,s.prevClock),e=s.blend*s.blend*(3-2*s.blend);
  for(let v=0;v<palette.length;v++)palette[v]=(layers[k+v]*(1-h)+layers[l+v]*h)*(1-e)+(layers[i+v]*(1-f)+layers[j+v]*f)*e;
  let ids=irr.positions.map((q,i)=>[i,(q[0]-s.x)**2+(q[2]-s.z)**2+.5*(q[1]-(s.y+.95))**2]).sort((a,b)=>a[1]-b[1]).slice(0,4);pair=ids.map(x=>x[0]);let sum=0;sh.fill(0);for(let [id,ds]of ids){let w=1/Math.pow(1+ds,.90);sum+=w;for(let a=0;a<27;a++)sh[a]+=w*irr.sh9[id][a];}for(let a=0;a<27;a++)sh[a]/=sum;
  serial++;
  let target=[s.x,s.y+.81,s.z];ray=mul(ortho(1.35,1.45,.1,8),look(target.map((a,i)=>a+4*SUN[i]),SUN.map(x=>-x)));return true;
 }
 function issue(p,m){g.useProgram(p);g.bindVertexArray(va);if(poseStamp.get(p)!==serial){g.uniform4fv(U(p,'rsPose[0]'),palette);poseStamp.set(p,serial);}g.uniform3f(U(p,'origin'),state.x,state.y,state.z);g.uniform2f(U(p,'axis'),Math.cos(state.yaw),Math.sin(state.yaw));g.uniformMatrix4fv(U(p,'vp'),false,m);g.disable(g.CULL_FACE);g.disable(g.BLEND);g.depthMask(true);g.enable(g.DEPTH_TEST);g.drawElements(g.TRIANGLES,geom.count,geom.ind.type,geom.ind.off);g.bindVertexArray(null);}
 function shadow(s){if(!prepare(s))return;moving.residentShadow(ray,()=>issue(dp,ray));shadowFrames++;}
 function draw(m,P,clip){if(!state)return;let ctr=[state.x,state.y+.83,state.z,1],cp=[0,1,2,3].map(i=>m[i]*ctr[0]+m[4+i]*ctr[1]+m[8+i]*ctr[2]+m[12+i]);const grow=1.8*Math.max(1,Math.abs(m[0]),Math.abs(m[5]));
 if(cp[3]<-grow||Math.abs(cp[0])>cp[3]+grow||Math.abs(cp[1])>cp[3]+grow||Math.hypot(state.x-P[0],state.z-P[2])>110)return;
 g.useProgram(pr);moving.bindShadow(pr);imports.bindShadow(pr);g.activeTexture(g.TEXTURE0);g.bindTexture(g.TEXTURE_2D,geom.mat.maps[0].tex);g.uniform1i(U(pr,'alb'),0);g.activeTexture(g.TEXTURE2);g.bindTexture(g.TEXTURE_2D,sm);g.uniform1i(U(pr,'oldSM'),2);g.uniformMatrix4fv(U(pr,'oldLM'),false,lm);g.uniform3fv(U(pr,'sunDir'),SUN);g.uniform3fv(U(pr,'sunRGB'),WHITE);g.uniform3fv(U(pr,'eye'),P);g.uniform4fv(U(pr,'clip'),clip);g.uniform3fv(U(pr,'rsSH[0]'),sh);issue(pr,m);draws++;}
 return{shadow,draw,speed:cfg.walkSpeed,stats:()=>({draws,shadowFrames,triangles:geom.tri,joints:bones,vertexCount:binds,probes:pair,...state})};
}
