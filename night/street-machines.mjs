// Fictional mechanical souvenirs; no payment provider, random value, or online use.
// The story awards a single fixed keepsake and persists only within the player's browser.
const KEY='yomichi.kitahashi.machines.1',TAU=2*Math.PI;
export function createStreetMachines({play=()=>{},notify=()=>{}}={}){
 let stash={};try{stash=JSON.parse(localStorage.getItem(KEY)||'{}')||{}}catch{}
 let phase=stash.charm?'done':'coin',clicks=0,angle=0,target=0,elapsed=.6,start=0;
 const gasha={action:'gashapon',pos:[39.4,.43,25.69],placeId:'local-capsules',range:1.51,label:''},drink={action:'vend',pos:[43.12,1.02,22.19],placeId:'vending',range:1.45,label:'Выбрать напиток в красном автомате',text:'За стеклом холодный чай.'};
 function labels(){gasha.label=phase==='done'?'Осмотреть карточку с колокольчиком':phase==='coin'?'Опустить ¥100 в капсульный автомат':phase==='turn'?('Повернуть ручку'+(clicks?' · '+clicks+'/3':'')):phase==='rolling'?'Капсула катится к лотку…':'Открыть лоток и забрать капсулу';}
 labels();return{actions:[gasha,drink],get angle(){return angle},state:()=>({phase,clicks,angle,charm:!!stash.charm}),use(a){if(a!==gasha)return false;
 if(phase==='done'){notify('На карточке: «Летний ветер, Кита-хаси, 2004». Колокольчик уже в кармане.');return true;}
 if(phase==='coin'){phase='turn';play('interact',gasha.pos);notify('Монета упала в приёмник. На ручке три отметки.');}
 else if(phase==='turn'){if(elapsed<.48)return true;start=angle;target+=TAU/3;elapsed=0;clicks++;if(clicks===3)phase='rolling';play('interact',gasha.pos);}
 else if(phase==='prize'){phase='done';stash.charm=true;try{localStorage.setItem(KEY,JSON.stringify(stash))}catch{}window.dispatchEvent(new CustomEvent('yomichi:keepsake',{detail:{id:'wind-bell',label:'Брелок «Ветряной колокольчик»'}}));play('receipt',gasha.pos);notify('В капсуле латунный брелок в форме ветряного колокольчика. Ты убираешь его в карман.');}
 labels();return true;},step(dt){if(dt<=0)return;elapsed+=Math.min(.12,dt);let t=Math.min(1,elapsed/.48);angle=start+(target-start)*t*t*(3-2*t);if(phase==='rolling'&&elapsed>.72){phase='prize';play('vending-dispense',gasha.pos);notify('Изнутри донёсся стук. Капсула в нижнем лотке.');labels();}}};
}
