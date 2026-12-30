// Local-origin, exact-file offline packer. No provider, telemetry, or dependencies.
const text=new TextEncoder();
const crcTable=Uint32Array.from({length:256},(_,i)=>{let c=i;for(let k=0;k<8;k++)c=(c>>>1)^((c&1)?0xedb88320:0);return c>>>0});
function crc32(b){let c=0xffffffff;for(let i=0;i<b.length;i++)c=(c>>>8)^crcTable[(c^b[i])&255];return (c^0xffffffff)>>>0;}
function header(n){let a=new Uint8Array(n),d=new DataView(a.buffer);return [a,(o,v)=>d.setUint16(o,v,true),(o,v)=>d.setUint32(o,v>>>0,true)];}
export function zipStore(files){
 if(files.length>65535)throw Error('Слишком много файлов');let chunks=[],central=[],offset=0,centralBytes=0;
 for(const [name,b] of files){
  if(!name||name.startsWith('/')||name.includes('\\')||name.split('/').some(x=>x==='..'))throw Error('Недопустимый путь');
  const n=text.encode(name),size=b.byteLength,crc=crc32(b);if(size>0xffffffff||offset>0xffffffff)throw Error('Архив превышает допустимый размер');
  let [loc,w,l]=header(30);l(0,0x04034b50);w(4,20);w(6,0x800);w(8,0);w(10,0);w(12,0x5c21);l(14,crc);l(18,size);l(22,size);w(26,n.length);chunks.push(loc,n,b);
  let [cen,cw,cl]=header(46);cl(0,0x02014b50);cw(4,20);cw(6,20);cw(8,0x800);cw(10,0);cw(12,0);cw(14,0x5c21);cl(16,crc);cl(20,size);cl(24,size);cw(28,n.length);cl(42,offset);central.push(cen,n);centralBytes+=cen.length+n.length;offset+=loc.length+n.length+size;
 }
 if(offset+centralBytes>0xffffffff)throw Error('Архив превышает допустимый размер');
 let [end,w,l]=header(22);l(0,0x06054b50);w(8,files.length);w(10,files.length);l(12,centralBytes);l(16,offset);return new Blob([...chunks,...central,end],{type:'application/zip'});
}
async function verified(url,expected){const r=await fetch(url,{cache:'no-cache'});if(!r.ok)throw Error(`${r.status}: ${url}`);const a=new Uint8Array(await r.arrayBuffer());if(expected){if(a.byteLength!==expected.bytes)throw Error(`Неполный файл: ${url}`);const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a)),v=>v.toString(16).padStart(2,'0')).join('');if(digest!==expected.sha256)throw Error(`Изменилась сборка: ${url}`);}return a;}
export async function downloadPackage(progress=()=>{}){
 const mf=await verified('../manifest.sha256.json');const manifest=JSON.parse(new TextDecoder().decode(mf));const files=[['game/manifest.sha256.json',mf]],entries=Object.entries(manifest.files);let cursor=0,completed=0;
 await Promise.all(Array.from({length:4},async()=>{for(;;){const i=cursor++;if(i>=entries.length)return;const [name,hash]=entries[i];files.push(['game/'+name,await verified('../'+name,hash)]);progress(++completed,entries.length);}}));
 const launch=JSON.parse(new TextDecoder().decode(await verified('./launcher-manifest.json')));for(const [name,v] of Object.entries(launch.files))files.push([name,await verified('./portable-kit/'+name,v)]);files.sort((a,b)=>a[0].localeCompare(b[0],'en'));return zipStore(files);
}
if(typeof document!=='undefined'){
 const btn=document.getElementById('download'),status=document.getElementById('status'),bar=document.getElementById('progress');btn.onclick=async()=>{btn.disabled=true;bar.hidden=false;try{status.textContent='Проверяем игровые файлы…';const b=await downloadPackage((n,total)=>{bar.max=total;bar.value=n;status.textContent=`Проверено ${n} из ${total} файлов`});const url=URL.createObjectURL(b),a=document.createElement('a');a.href=url;a.download='Yomichi-2004-portable.zip';a.click();setTimeout(()=>URL.revokeObjectURL(url),120000);status.textContent='Архив подготовлен. Запускайте START.cmd после распаковки.';}catch(e){status.textContent='Не удалось подготовить архив: '+e.message+' Попробуйте ещё раз.';}finally{btn.disabled=false}};
}
