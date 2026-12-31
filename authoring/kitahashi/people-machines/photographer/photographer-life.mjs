// One physical person: feet stay on the photo-lab floor while his torso, head and wrists respond to the actual visitor and shop interaction.
export const PHOTO={x:6.17,y:.145,z:4.96,yaw:-Math.PI/2};
const clip=(v,lo,hi)=>Math.max(lo,Math.min(hi,v)), wrap=v=>Math.atan2(Math.sin(v),Math.cos(v));
const piv=[[0,0,0],[0,.83,-.046],[0,1.085,-.045],[0,1.375,-.048],[0,1.463,-.038],[-.226,1.075,-.021],[-.226,.869,.009],[.226,1.075,-.021],[.226,.869,.009]],parent=[-1,0,1,2,3,2,5,2,7];
export function photographerLife(){let time=0,gaze=-.14,lookDown=.14,notice=0,job='work',since=99,visits=0,ask=0,accepted=0;const state=()=>({...PHOTO,time,gaze,lookDown,notice,job,since,visits,ask,accepted});return {state,
 signal(k){if(!['pickup','receipt','conversation','contact-sheet','archive'].includes(k))return;job=k;since=0;if(k==='pickup'||k==='archive')visits++;if(k==='receipt')accepted++;if(k==='conversation')ask++;},
 blocks(x,z){return Math.hypot(x-PHOTO.x,z-PHOTO.z)<.385},
 step(dt,C){if(!(dt>0)||!Number.isFinite(dt))return state();dt=Math.min(.16,dt);time+=dt;since+=dt;if(since>4.2)job='work';let dx=C.x-PHOTO.x,dz=C.z-PHOTO.z,dist=Math.hypot(dx,dz),heading=wrap(Math.atan2(dx,dz)-PHOTO.yaw),attend=dist<3.9&&dx<.22&&Math.abs(heading)<1.48;let e=1-Math.exp(-dt*3.3);notice+=((attend?1:0)-notice)*e;
 let q=attend?clip(heading,-.72,.72):-.14+.12*Math.sin(time*.285)+.038*Math.sin(time*.84);gaze+=(q-gaze)*e;
 let dip=job==='receipt'||job==='archive'?.18*Math.sin(Math.PI*Math.min(since/1.4,1)):job==='contact-sheet'?.19*Math.sin(Math.PI*Math.min(since/2.05,1)):0;
 const pitch=attend?clip(Math.atan2(PHOTO.y+1.56-(C.y||1.60),Math.max(.9,dist)),-.13,.22):.155+.027*Math.sin(time*.62);lookDown+=(pitch+dip-lookDown)*e;return state();}
};}
function affine(ax,ay,az,p){const A=Math.cos(ax),a=Math.sin(ax),B=Math.cos(ay),b=Math.sin(ay),C=Math.cos(az),c=Math.sin(az);
 const d=[B*C,B*-c,b,0, C*a*b+A*c,-c*a*b+A*C,-a*B,0, -A*b*C+a*c,A*b*c+a*C,A*B,0];for(let i=0;i<3;i++)d[4*i+3]=p[i]-(d[4*i]*p[0]+d[4*i+1]*p[1]+d[4*i+2]*p[2]);return d;}
function mul(a,b){let d=[];for(let r=0;r<3;r++)for(let c=0;c<4;c++)d.push(a[r*4]*b[c]+a[r*4+1]*b[4+c]+a[r*4+2]*b[8+c]+(c===3?a[r*4+3]:0));return d;}
export function photoPalette(s,to=new Float32Array(108)){const t=s.time,breathe=.5+.5*Math.sin(t*1.41),ack=s.job==='pickup'||s.job==='receipt'||s.job==='archive'?Math.sin(Math.PI*Math.min(s.since/1.45,1)):0,clear=s.job==='contact-sheet'?Math.sin(Math.PI*Math.min(s.since/2.15,1)):0,explain=s.job==='conversation'?Math.sin(Math.PI*Math.min(s.since/3.8,1)):0,rest=1-s.notice;
 // Recognition produces an actual bow; while working he looks down, occasionally raises one wrist, and follows a visitor with his neck rather than swivelling both feet.
 const rot=[[0,0,0],[.019+.033*ack+.006*breathe,.055*s.gaze,0],[.018+.035*ack+.015*clear+.006*(1-breathe),.10*s.gaze,.008*Math.sin(t*.49)],[s.lookDown*.37+.035*ack,.32*s.gaze,0],[s.lookDown*.63+.035*ack+explain*.019*Math.sin(t*5),.52*s.gaze,.011*Math.sin(t*.48)],
 [-.022-.048*clear-.039*explain,0,-.004-.014*rest],[-.034-.076*clear-.056*explain,.018*explain,0],[-.022-.018*rest+.008*Math.sin(t*.71),0,.007+.008*rest],[-.037-.025*Math.sin(t*.71),.015,0]];
 let mat=[];for(let i=0;i<9;i++){let d=affine(...rot[i],piv[i]);if(parent[i]>=0)d=mul(mat[parent[i]],d);mat.push(d);to.set(d,i*12);}return to;}
