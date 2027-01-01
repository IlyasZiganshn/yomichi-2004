// A mode is a separately sealed complete page, never a sky-only toggle.
const IDS=['day','evening','night'],LABELS={day:'День',evening:'Закат',night:'Ночь'},HREFS={day:'./',evening:'evening/',night:'night/'};
const SHA=/^[0-9a-f]{64}$/i;
const months=['января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря'];
const shortMonths=['янв.','фев.','мар.','апр.','мая','июн.','июл.','авг.','сен.','окт.','ноя.','дек.'];
const days=['日曜日','月曜日','火曜日','水曜日','木曜日','金曜日','土曜日'];
export function parseLightingTime(value){
 const m=String(value||'').match(/^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})\+09:00$/);
 if(!m)return null;
 const [year,month,day,hour,minute,second]=m.slice(1).map(Number),date=new Date(Date.UTC(year,month-1,day,hour,minute,second));
 if(date.getUTCFullYear()!==year||date.getUTCMonth()!==month-1||date.getUTCDate()!==day||hour>23||minute>59||second>59)return null;
 const clock=m[4]+':'+m[5];
 return{iso:value,dateLabel:day+' '+months[month-1]+' '+year,shortDate:day+' '+shortMonths[month-1],clock,year:String(year),weekday:days[date.getUTCDay()],photoName:'Yomichi-'+m[1]+'-'+m[2]+'-'+m[3]+'-'+m[4]+m[5]+'.png'};
}
export function validateAvailableProfiles(config,current){
 if(!config||config.version!==1||config.default!=='day'||!Array.isArray(config.profiles)||!IDS.includes(current?.kind)||!parseLightingTime(current?.localTime))return [];
 const rows=config.profiles,seen=new Set();
 for(const r of rows){
  if(!r||!IDS.includes(r.id)||seen.has(r.id)||r.status!=='PASS'||r.href!==HREFS[r.id]||!parseLightingTime(r.localTime)||![r.profileSHA256,r.nativeReceiptSHA256,r.opticalManifestSHA256,r.qaReportSHA256].every(x=>typeof x==='string'&&SHA.test(x)))return [];
  seen.add(r.id);
 }
 const row=rows.find(r=>r.id===current.kind);
 if(!seen.has('day')||!row||row.localTime!==current.localTime)return [];
 return IDS.filter(id=>seen.has(id)).map(id=>rows.find(r=>r.id===id));
}
export function modeDestination(currentHref,siteRoot,row){
 if(!row||!IDS.includes(row.id)||row.href!==HREFS[row.id]||!['./','../'].includes(siteRoot))return null;
 try{
  const loc=new URL(currentHref),root=new URL(siteRoot,loc),dest=new URL(row.href,root);
  if(dest.origin!==loc.origin||root.origin!==loc.origin||!dest.pathname.startsWith(root.pathname)||!['http:','https:'].includes(dest.protocol))return null;
  if(loc.searchParams.get('gpu')==='compat')dest.searchParams.set('gpu','compat');return dest.href;
 }catch{return null}
}
export function mountLightingSelector({profile,doc=document,nav=href=>doc.defaultView.location.assign(href)}={}){
 const $=id=>doc.getElementById(id),parsed=parseLightingTime(profile?.localTime);
 if(!parsed||!IDS.includes(profile.kind))return null;
 const time=$('walk-time');time.dateTime=parsed.iso;time.replaceChildren(doc.createTextNode(parsed.dateLabel+' '));const h=doc.createElement('span');h.textContent=parsed.clock;time.append(h);
 $('walk-weekday').textContent=parsed.weekday;$('plate-date').textContent=parsed.shortDate;$('plate-clock').textContent=parsed.year+' · '+parsed.clock;
 // Immutable local availability was installed only after native/QA receipts;
 // no request to discover unverified mode folders, no default sky override.
 const configTag=$('lighting-availability');let config=null;
 try{config=JSON.parse(configTag?.textContent||'null')}catch{}
 const rows=validateAvailableProfiles(config,profile),panel=$('lighting-setting'),select=$('lighting-mode'),apply=$('lighting-apply'),notice=$('lighting-note');
 if(rows.length>=2){
  for(const row of rows){const o=doc.createElement('option');o.value=row.id;o.textContent=LABELS[row.id]+' · '+parseLightingTime(row.localTime).clock;select.append(o)}
  select.value=profile.kind;panel.hidden=false;
  const update=()=>{apply.disabled=select.value===profile.kind;notice.textContent=apply.disabled?'Текущее освещение рассчитано для '+parsed.clock+'.':'Откроется новая прогулка. Локальный плейлист после перехода будет пуст.'};
  select.addEventListener('change',update);apply.addEventListener('click',()=>{if(apply.disabled)return;const row=rows.find(r=>r.id===select.value),dest=modeDestination(doc.defaultView.location.href,config.siteRoot,row);if(dest)nav(dest)});update();
 }
 return{...parsed,kind:profile.kind,available:rows.map(r=>r.id)};
}
