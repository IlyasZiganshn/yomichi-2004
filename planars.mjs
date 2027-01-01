import {mirrorWindow} from './mirror-window.mjs';
// Screen-prioritised world-geometry mirror captures. Existing irradiance, calibrated sky and
// actual ray-probe fallback; no recursive glass. The two dominant planes get a true reflected camera.
export const planarGLSL=`
uniform vec4 yClip;uniform int yPlaneCount;
uniform sampler2D yMirrorA;uniform sampler2D yMirrorB;
uniform mat4 yMirrorM[2];uniform vec4 yPlanes[2];
vec3 yMirroredGlass(vec3 P,vec3 V,vec3 N,float r){
 for(int i=0;i<2;i++){if(i>=yPlaneCount)break;vec4 pl=yPlanes[i];
  if(abs(dot(pl.xyz,P)+pl.w)>.055||abs(dot(pl.xyz,N))<.97)continue;
  vec4 v=yMirrorM[i]*vec4(P,1.);if(v.w<=0.)continue;vec2 u=v.xy/v.w*.5+.5;
  float edge=min(min(u.x,u.y),min(1.-u.x,1.-u.y));if(edge<.002)continue;
  vec3 c=i==0?textureLod(yMirrorA,u,0.).rgb:textureLod(yMirrorB,u,0.).rgb;
  if(edge>=.02)return c;
  return mix(yWindowReflection(P,V,N,r),c,smoothstep(.002,.02,edge));}
 return yWindowReflection(P,V,N,r);}
`;
function dot(a,b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]}
function reflect(v,n){let k=2*dot(n,v);return v.map((x,i)=>x-n[i]*k)}
function coord(m,p){return [0,1,2,3].map(i=>m[i]*p[0]+m[i+4]*p[1]+m[i+8]*p[2]+m[i+12])}
function mirror(n,d){let s=new Float32Array(16);for(let j=0;j<3;j++)for(let i=0;i<3;i++)s[4*j+i]=(i===j?1:0)-2*n[i]*n[j];for(let i=0;i<3;i++)s[12+i]=2*d*n[i];s[15]=1;return s}
export function makePlanars(g,geo,mul,U){
 let fac=new Map(),glass=[],pixels=0,fullPixels=0,renderedPlanes=0,reusedPlanes=0,v=new DataView(geo);for(let off=0;off<geo.byteLength;off+=84){
  if(v.getInt8(off+15)!==1)continue;let n=[0,1,2].map(j=>v.getInt8(off+12+j)/127);let major=n.map(Math.abs).indexOf(Math.max(...n.map(Math.abs)));{let pts=[0,28,56].map(o=>[0,4,8].map(a=>v.getFloat32(off+o+a,true)));glass.push({major,points:pts,min:[0,1,2].map(j=>Math.min(...pts.map(p=>p[j]))),max:[0,1,2].map(j=>Math.max(...pts.map(p=>p[j])))});}
  if(Math.abs(n[major])<.98)continue;
  n=[0,0,0];n[major]=1;let pts=[0,28,56].map(o=>[0,4,8].map(a=>v.getFloat32(off+o+a,true)));let d=dot(n,pts[0]);let id=major+':'+Math.round(d*24);
  if(!fac.has(id))fac.set(id,{id,n,d,points:[]});fac.get(id).points.push(...pts);}
 let slots=[],selected=[],size=[0,0],frame=0;const target=g.createFramebuffer(),dep=g.createRenderbuffer();
 for(let i=0;i<2;i++){let t=g.createTexture();g.bindTexture(g.TEXTURE_2D,t);g.texImage2D(g.TEXTURE_2D,0,g.RGBA16F,1,1,0,g.RGBA,g.HALF_FLOAT,null);
 for(let [k,val]of [[g.TEXTURE_MIN_FILTER,g.LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D,k,val);slots.push({t,m:new Float32Array(16),p:[0,0,0,0]})}
 const bind=(s,t)=>{g.activeTexture(g.TEXTURE0+s);g.bindTexture(g.TEXTURE_2D,t)};
 const dummy=g.createTexture();g.bindTexture(g.TEXTURE_2D,dummy);g.texImage2D(g.TEXTURE_2D,0,g.RGBA8,1,1,0,g.RGBA,g.UNSIGNED_BYTE,new Uint8Array([0,0,0,255]));g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,g.NEAREST);
 return{render(P,f,rt,up,mvp,w,h,hdr,draw){
   const ww=Math.min(444,Math.max(128,Math.round(w*.55))),hh=Math.max(72,Math.round(ww*h/w));
   let dirty=ww!==size[0]||hh!==size[1];if(dirty){size=[ww,hh];for(let s of slots){bind(8,s.t);g.texImage2D(g.TEXTURE_2D,0,hdr?g.RGBA16F:g.RGBA8,ww,hh,0,g.RGBA,hdr?g.HALF_FLOAT:g.UNSIGNED_BYTE,null);}
    g.bindRenderbuffer(g.RENDERBUFFER,dep);g.renderbufferStorage(g.RENDERBUFFER,g.DEPTH_COMPONENT24,ww,hh);}
   selected=[];for(let pl of fac.values()){if(Math.abs(dot(P,pl.n)-pl.d)<.05)continue;let xmin=9,ymin=9,xmax=-9,ymax=-9;
    for(let p of pl.points){let c=coord(mvp,p);if(c[3]<.06)continue;let x=c[0]/c[3],y=c[1]/c[3];xmin=Math.min(x,xmin);xmax=Math.max(x,xmax);ymin=Math.min(y,ymin);ymax=Math.max(y,ymax);}
    let s=Math.max(0,Math.min(1,xmax)-Math.max(-1,xmin))*Math.max(0,Math.min(1,ymax)-Math.max(-1,ymin));
    if(s>.002)selected.push({pl,s});}
   selected.sort((a,b)=>b.s-a.s);selected=selected.slice(0,2);frame++;
   for(let i=0;i<selected.length;i++){const {pl}=selected[i],slot=slots[i],n=pl.n,d=pl.d;
    let changed=dirty||slot.id!==pl.id||!slot.eye||Math.hypot(...P.map((x,j)=>x-slot.eye[j]))>.045||dot(f,slot.f)<.9996;
    if(!changed){reusedPlanes++;continue;}slot.id=pl.id;slot.eye=P.slice();slot.f=f.slice();
    let sign=dot(P,n)>d?1:-1;slot.p=[...n,-d];slot.m=mul(mvp,mirror(n,d));let mEye=P.map((x,j)=>x-2*n[j]*(dot(P,n)-d));
    bind(8,null);bind(9,null);g.bindFramebuffer(g.FRAMEBUFFER,target);g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,slot.t,0);g.framebufferRenderbuffer(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.RENDERBUFFER,dep);
    if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)throw Error('Неполный буфер отражений');
    const flags=new URL(location.href).searchParams,rect=flags.has('exactBaseline')||flags.has('noMirrorWindow')?{x:0,y:0,w:ww,h:hh,mvp:slot.m}:mirrorWindow(slot.m,pl,glass,ww,hh);
    g.viewport(0,0,ww,hh);g.enable(g.SCISSOR_TEST);g.scissor(rect.x,rect.y,rect.w,rect.h);
    pixels+=rect.w*rect.h;fullPixels+=ww*hh;renderedPlanes++;
    try{draw({mvp:slot.m,cullM:rect.mvp,P:mEye,f:reflect(f,n),rt:reflect(rt,n),up:reflect(up,n),clip:[...n.map(x=>x*sign),-d*sign-.012],w:ww,h:hh});}
    finally{g.disable(g.SCISSOR_TEST);}
   }},
  stats:()=>({pixels,fullPixels,renderedPlanes,reusedPlanes,selected:selected.length}),bind(p){g.uniform1i(U(p,'yPlaneCount'),selected.length);let m=new Float32Array(32),pl=new Float32Array(8);
    for(let i=0;i<2;i++){m.set(slots[i].m,i*16);pl.set(slots[i].p,i*4);bind(8+i,slots[i].t);}
    g.uniformMatrix4fv(U(p,'yMirrorM[0]'),false,m);g.uniform4fv(U(p,'yPlanes[0]'),pl);g.uniform1i(U(p,'yMirrorA'),8);g.uniform1i(U(p,'yMirrorB'),9);},
  disable(p){bind(8,dummy);bind(9,dummy);g.uniform1i(U(p,'yPlaneCount'),0);g.uniform1i(U(p,'yMirrorA'),8);g.uniform1i(U(p,'yMirrorB'),9);}};
}
