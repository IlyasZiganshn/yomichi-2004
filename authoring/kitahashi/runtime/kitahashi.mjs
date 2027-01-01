// Locally persistent, optional neighbourhood story. No network or external telephone calls.
const KEY='yomichi.kitahashi.postcard.1';const load=()=>{try {return JSON.parse(localStorage.getItem(KEY)||'{}')||{}}catch{return{}}};
export function mountKitahashi(root,{inventory=()=>({}),afterClose=()=>{},audioEnabled=()=>true,onAction=()=>{}}={}){
 const D=document,el=(p,k,c,t)=>{const v=D.createElement(k);if(c)v.className=c;if(t!=null)v.textContent=t;p.append(v);return v},dlg=el(root,'dialog','kh-paper');dlg.setAttribute('aria-labelledby','kh-ttl');
 let state=load(),mode='',step='',digits='',coin=false,AC,prev=null,active=false;
 const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(state))}catch{}};
 const head=el(dlg,'div','kh-edition'),headJ=el(head,'span','', '北橋商店街'),headT=el(head,'span','','八月・平成十六年');
 const section=el(dlg,'section','kh-body'),shop=el(section,'small',''),title=el(section,'h2','');title.id='kh-ttl';const story=el(section,'p','');story.setAttribute('aria-live','polite');const details=el(section,'div','kh-supplement'),controls=el(section,'div','kh-buttons');let closeButton;
 function button(label,fn,primary=false,holder=controls){let b=el(holder,'button',primary?'kh-primary':'',label);b.type='button';b.onclick=fn;return b;}
 function text(location,object,body){shop.textContent=location;title.textContent=object;story.textContent=body;details.replaceChildren();controls.replaceChildren();}
 function close(){if(!active)return false;active=false;mode='';if(dlg.open)dlg.close();if(prev?.isConnected)prev.focus({preventScroll:true});afterClose();return true;}
 function done(){closeButton=button('Вернуться на улицу',close);(controls.firstElementChild||closeButton)?.focus({preventScroll:true});}
 function tone(key){if(!audioEnabled())return;try{const ctx=AC??=new (window.AudioContext||window.webkitAudioContext)();void ctx.resume(); const q='123456789*0#'.indexOf(key);if(q<0)return;const t=ctx.currentTime;for(const hz of [[697,770,852,941][q/3|0],[1209,1336,1477][q%3]]){let s=ctx.createOscillator(),v=ctx.createGain();s.type='sine';s.frequency.value=hz;v.gain.setValueAtTime(.00001,t);v.gain.exponentialRampToValueAtTime(.018,t+.006);v.gain.exponentialRampToValueAtTime(.00001,t+.11);s.connect(v);v.connect(ctx.destination);s.start(t);s.stop(t+.12);}}catch{}}
 function draw(){
  if(mode==='kitahashi-journal'){
   const inv=inventory(), doneStory=!!state.completed;
   text('Дневник прогулки · 12 августа 2004','На память о лете',doneStory?'История конверта закончена. Впереди ещё целый день в Аки и Кита-хаси. Загляни в цветочный двор за торговой улицей.':state.delivered?'Вернись в фотоателье Хосино за подписанным отпечатком.':inv.photo?'Покажи конверт хозяйке старой лавки на улице Кита-хаси.':'Загляни в фотоателье Хосино на старой улице Аки. Там ждёт конверт № 18.');
   let keeps={};try{keeps=JSON.parse(localStorage.getItem('yomichi.kitahashi.machines.1')||'{}')||{}}catch{}
   const list=el(details,'ul','kh-journal');for(const [label,ok] of [['Позвонить в фотоателье (необязательно)',state.called],['Получить конверт № 18',inv.photo],['Передать второй отпечаток',state.delivered],['Получить фото на память',state.completed],['Банка холодного чая',inv.vending],['Брелок «Ветряной колокольчик»',keeps.charm]])el(list,'li',ok?'kh-checked':'',`${ok?'✓':'○'}  ${label}`);
   button('Карта квартала',()=>{mode='kitahashi-map';draw()},false);done();return;
  }
  if(mode==='kitahashi-map'){
   text('У входа в торговый переулок','Карта квартала','От ворот Кита-хаси сверни на старую улицу, чтобы найти фотоателье Хосино. Если пройти его и железнодорожный переезд, попадёшь к фруктовой лавке и веломастерской. Зелёная петля на карте ведёт в цветочный двор и обратно на торговую улицу.');
   const img=el(details,'img','kh-map');img.src='imports/infra/map-art.jpg';img.alt='Схема двух улиц: фотоателье, торговый переулок Кита-хаси и фруктовая лавка за переездом';done();return;
  }
  if(mode==='kitahashi-shop'){
   if(state.delivered){
    text('Старая лавка Сэки','Второй экземпляр','Хозяйка поставила копию под стекло рядом с кассой. На твоём конверте остался фиолетовый оттиск «北橋». У Хосино теперь можно получить ещё один отпечаток для себя.');
   }else if(step==='compare'){
    text('Конверт № 18','Выцветший край прилавка','Ты прикладываешь снимок к стеклу. Вот выщербленный край доски. Вот ладонь у занавески. Хозяйка кивает: «Это мой отец, ещё до того, как заменили раму».');
    button('Оставить хозяйке дубликат',()=>{state.delivered=true;state.stamp=Date.now();save();step='';onAction('receipt');draw()},true);
   }else if(inventory().photo){
    text('Старая лавка Сэки','Тот самый прилавок','На контактном листе из фотоателье знакомая линия резного карниза. Из конверта выступает второй отпечаток. Хозяйка откладывает книгу счетов.');button('Сверить снимок с витриной',()=>{step='compare';onAction('photo-turn');draw()},true);
   }else{
    text('Старая лавка Сэки','Место под фотографию','У кассы остался прямоугольный след от рамки. «Хосино проявлял ту плёнку. Если идёшь к его фотоателье на старой улице, спроси про конверт № 18».');
   }
   done();return;
  }
  if(mode==='kitahashi-call'){
    if(step==='answered'){text('Книга у зелёного телефона','Фотоателье Хосино','После короткого гудка слышно, как на другом конце откладывают ножницы. «Да, конверт восемнадцать у нас. Старая улица, зелёная вывеска у поворота. Сегодня открыто».');done();return;}
    if(!coin){text('Зелёный уличный телефон','Записная книжка','Рядом с аппаратом открыта страница с местными номерами. «Фотоателье Хосино: 12-0418». В кармане есть монета в десять иен.');button('Снять трубку и опустить ¥10',()=>{coin=true;digits='';draw()},true);done();return;}
    text('Хосино · 12-0418','Набрать местный номер',step==='busy'?'Никто не отвечает. Проверь местный номер на карточке.':'В трубке ровный гудок. На карточке карандашом: 12-0418.');
    const read=el(details,'output','kh-digits',digits.replace(/^(\d{2})(\d)/,'$1-$2')||'—— —— ——');read.setAttribute('aria-label','Набранные цифры');const keypad=el(details,'div','kh-keypad');
    for(let key of '123456789*0#')button(key,()=>{if(digits.length>=6)digits='';if('*#'.includes(key)){digits='';step='';draw();return;}digits+=key;tone(key);if(digits.length===6){if(digits==='120418'){step='answered';state.called=true;save();}else{step='busy';}}draw()},false,keypad);
    done();return;
  }
  if(mode==='kitahashi-archive'){
    text('Фотоателье Хосино','Отпечаток на память',state.completed?'На обороте подписано: «Кита-хаси, август 2004». Отпечаток и оттиск Сэки остаются с тобой, можно гулять дальше.':'Хосино замечает фиолетовый штамп. Он достаёт из сушилки ещё один отпечаток и ставит на обороте сегодняшнюю дату.');
    if(!state.completed)button('Убрать подписанный отпечаток в конверт',()=>{state.completed=true;save();onAction('receipt');draw()},true);done();return;
  }
 }
 function interact(id){if(!['kitahashi-map','kitahashi-shop','kitahashi-call','kitahashi-archive','kitahashi-journal'].includes(id))return false;if(!dlg.open)prev=D.activeElement;mode=id;active=true;step='';coin=false;digits='';draw();if(!dlg.open)dlg.showModal();controls.firstElementChild?.focus({preventScroll:true});return true;}
 dlg.addEventListener('cancel',e=>{e.preventDefault();close()});dlg.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();close()}});
 dlg.addEventListener('click',e=>{if(e.target===dlg){let r=dlg.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)close();}});
 return {interact,close,get isOpen(){return active},get state(){return {...state}},get canArchive(){return !!state.delivered}};
}
