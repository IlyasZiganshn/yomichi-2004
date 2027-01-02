// R16 precise old wall-face replacement; vertex IDs and all physical native atlas arrays remain intact.
// This affects both camera and static shadow packets, not the verified source mesh bytes.
export async function loadKosenMask(geo,W,relative,expected){
 const digest=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('');
 const read=async url=>{const r=await fetch(url);if(!r.ok)throw Error('Недоступен реестр геометрии Кōсэн');return r.arrayBuffer()};
 const [b,ob]=await Promise.all([read(new URL(relative,location.href)),read(new URL('./opaque-rects.json',location.href))]);
 const mask=JSON.parse(new TextDecoder().decode(b)),field=JSON.parse(new TextDecoder().decode(ob));
 if(await digest(b)!==expected||mask.version!==1||mask.sourceSha!==W.sourceSha||mask.sourceSha!==field.source||await digest(ob)!==mask.occluderFieldSHA256||await digest(geo)!==mask.sceneUncompressedSHA256)throw Error('Несовпадение проверенных поверхностей Кōсэн');
 const ids=new Set(mask.ids),rects=new Set(mask.occluderIds),dv=new DataView(geo);
 if(ids.size!==mask.ids.length||rects.size!==mask.occluderIds.length||ids.size!==5013||mask.nativeSoilIds?.length!==3989||new Set(mask.nativeSoilIds).size!==3989||mask.nativeSoilIds.some(i=>!ids.has(i)||dv.getUint8(i*84+27)!==6)||rects.size!==28||[...ids].some(i=>!Number.isInteger(i)||i<0||i>=W.tris||dv.getInt8(i*84+15)<0)||[...rects].some(i=>!Number.isInteger(i)||i<0||i>=field.rectangles.length))throw Error('Некорректный состав удаляемых граней Кōсэн');
 field.rectangles=field.rectangles.filter((_,i)=>!rects.has(i));field.count=field.rectangles.length;
 return {field,ids};
}
