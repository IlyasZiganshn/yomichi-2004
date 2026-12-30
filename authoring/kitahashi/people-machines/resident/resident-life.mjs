// Kana follows the public shopping street. All distances in metres, yaw about Y (+Z forward).
// The authored walk's contact speed is measured from the standing foot, not guessed.
const route=[[17.85,24.80,2.8],[26.50,24.85,0],[33.55,25.15,3.2],[41.0,25.05,0],[49.2,24.38,0],[56.15,23.32,2.1],[56.0,22.78,0],[46.85,22.82,0],[41.80,22.83,1.4],[32.35,23.37,0],[27.35,23.12,0],[20.65,23.0,0],[17.06,23.02,2.3]];
const tau=2*Math.PI,wrap=x=>Math.atan2(Math.sin(x),Math.cos(x)),clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function grade(x,z){let v=.012+.025*(1-Math.pow(Math.min(1,Math.abs((z-23.95)/(2.13+.14*Math.sin(x*.17)+.050*Math.sin(x*.48)))),1.6));for(let [a,b,c,d]of [[22.7,25.17,23.16,23.76],[43.4,47.32,24.71,25.15],[56.42,57.07,23.42,24.62]])if(x>=a&&x<=b&&z>=c&&z<=d)v=Math.max(v,.0385);return v;}
export function residentLife(){let idx=0,x=16.05,z=24.72,yaw=1.52,velocity=0,wait=1.6,talk=0,t=0,distance=0,turn=0,spoken=0,halted=0,blocked=0;
 let clip='idle',clock=.4,prev='idle',prevClock=.4,blend=1;
 const setClip=n=>{if(n===clip)return;prev=clip;prevClock=clock;clip=n;clock=n==='walk'?.01:0;blend=0;};
 const action={action:'talk-to-kana',label:'Поговорить с Каной',text:'',range:1.85,pos:[x,1.35,z]};
 const state=()=>({x,z,y:grade(x,z)+.001,yaw,velocity,clip,clock,prev,prevClock,blend,routeIndex:idx,totalDistance:distance,talking:talk>0,spoken,wait,halted,blocked});
 return{state,action,blocks(px,pz){return Math.hypot(px-x,pz-z)<.43;},speak(player,story={}){talk=3.85;spoken++;yaw=wrap(yaw);let lines=story.completed?['Кана: «Хосино всё ещё ставит дату от руки. У меня дома целый ящик таких конвертов».']:story.delivered?['Кана: «Фиолетовая печать Сэки! Теперь покажи её Хосино, он оставит отпечаток и тебе».']:['Кана: «За зелёным телефоном лавка Сэки. Узнаешь по старому деревянному прилавку».','Кана: «Хосино? Его фотоателье на старой улице, перед переездом. Конверты лежат у окна».'];return lines[(spoken-1)%lines.length];},
 step(dt,player,world,speed=.94114493){if(!(dt>0)||!Number.isFinite(dt))return state();let remain=Math.min(dt,.16);while(remain>.000001){let h=Math.min(.025,remain);remain-=h;t+=h;
  let [tx,tz,pause]=route[idx],dx=tx-x,dz=tz-z,dist=Math.hypot(dx,dz),near=Math.hypot(player.x-x,player.z-z),heading=Math.atan2(dx,dz);
  let greeted=near<1.68&&Number.isFinite(player.yaw)&&((x-player.x)*Math.sin(player.yaw)-(z-player.z)*Math.cos(player.yaw))/(near||1)>.76;let bodyBlocked=greeted||near<.85||(near<1.17&&((player.x-x)*dx+(player.z-z)*dz)/(dist||1)>.22);
  if(talk>0){talk=Math.max(0,talk-h);heading=Math.atan2(player.x-x,player.z-z);}else if(wait>0){wait=Math.max(0,wait-h);heading=yaw;}else if(bodyBlocked&&(greeted||near<1.15))heading=Math.atan2(player.x-x,player.z-z);
  let target=(talk>0||wait>0||bodyBlocked)?0:speed;let diff=wrap(heading-yaw);let sv=clamp(diff,-h*3.35,h*3.35);yaw=wrap(yaw+sv);
  target*=clamp((1.18-Math.abs(diff))/.76,0,1);velocity+=clamp(target-velocity,-h*3.1,h*1.9);if(velocity<.001)velocity=0;
  let advance=Math.min(dist,velocity*h),nx=x+dx/(dist||1)*advance,nz=z+dz/(dist||1)*advance;
  let obstruction=(world.solids||[]).some(q=>q[5]<1.58&&q[4]>.24&&Math.abs(nx-q[0])<q[2]/2+.25&&Math.abs(nz-q[1])<q[3]/2+.25);
  if(obstruction||Math.hypot(nx-player.x,nz-player.z)<.49){advance=0;nx=x;nz=z;velocity=0;if(obstruction)blocked++;else halted++;}
  x=nx;z=nz;distance+=advance;if(dist<.035){wait=pause;idx=(idx+1)%route.length;}
  setClip(talk>0?'speak':velocity>.06?'walk':'idle');clock+=h*(clip==='walk'?velocity/speed:1);prevClock+=h*(prev==='walk'?Math.max(.35,velocity/speed):1);blend=Math.min(1,blend+h*4.8);
 }action.pos=[x,grade(x,z)+1.28,z];return state();}
 };
}
