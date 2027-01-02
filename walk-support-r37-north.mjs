// Physically supported R37 north pedestrian network; reachable pixels derived from exact source surfaces.
export async function loadNorthSupport(contract){
 if(!contract||contract.version!==1||contract.bytes!==3132024||contract.sha256!=='5eb1f96280d393d2c757e5d3e42a50e1567e480b09668e3a16121c2d7882cf4c')throw Error('Неверный контракт северных улиц');
 const r=await fetch(new URL('./walk-support-r38-north.bin?v=r38source',import.meta.url));if(!r.ok)throw Error('Не загружена северная улица');const b=await r.arrayBuffer(),v=new DataView(b);
 const sha=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('');
 if(sha!==contract.sha256||b.byteLength!==contract.bytes||v.getUint32(0,true)!==0x314e5759)throw Error('Неверная геометрия северной улицы');
 const w=v.getUint32(4,true),h=v.getUint32(8,true),p=v.getFloat32(12,true),ox=v.getFloat32(16,true),oz=v.getFloat32(20,true);
 if(w!==1160||h!==900||Math.abs(p-.1)>1e-6||ox!==-58||oz!==-147||24+w*h*3!==b.byteLength)throw Error('Неверная сетка северной улицы');
 const flags=new Uint8Array(b,24+2*w*h,w*h),hs=new Int16Array(b,24,w*h),idx=(x,z)=>{let i=Math.floor((z-oz)/p),j=Math.floor((x-ox)/p);return i>=0&&i<h&&j>=0&&j<w?i*w+j:-1};
 const reachable=(x,z)=>{const i=idx(x,z);return i>=0&&(flags[i]&1)!==0};
 function support(x,z){const i=idx(x,z);if(i<0||!(flags[i]&2)||hs[i]===-32768)return null;
  let fx=(x-ox)/p-.5,fz=(z-oz)/p-.5,j=Math.floor(fx),k=Math.floor(fz);if(j<0||j+1>=w||k<0||k+1>=h)return hs[i]/1000;
  const ids=[k*w+j,k*w+j+1,(k+1)*w+j,(k+1)*w+j+1],ys=ids.map(q=>hs[q]);if(ids.some(q=>!(flags[q]&2))||Math.max(...ys)-Math.min(...ys)>150)return hs[i]/1000;
  let u=fx-j,t=fz-k;return ((1-t)*((1-u)*ys[0]+u*ys[1])+t*((1-u)*ys[2]+u*ys[3]))/1000;}
 function canStep(x,z,oldX,oldZ,oldLegacy){if(!reachable(x,z))return false;const a=support(x,z),b=reachable(oldX,oldZ)?support(oldX,oldZ):oldLegacy?0:null;return a!==null&&b!==null&&Math.abs(a-b)<=.161;}
 return {reachable,support,canStep,surfaceAt:(x,z)=>{const i=idx(x,z);return i>=0&&(flags[i]&16)?'asphalt':'gravel'},sha256:sha};
}
