from pathlib import Path
import sys
D=Path(sys.argv[1])
for mode in ('','evening','night'):
 p=D/mode
 for name in ('index.html','main.js','render.js','imports-render.mjs'):
  f=p/name;s=f.read_text()
  s=s.replace('main.js?v=r16b','main.js?v=r17').replace('render.js?v=r16b','render.js?v=r17').replace('imports-render.mjs?v=r16','imports-render.mjs?v=r17')
  s=s.replace('placements.json?v=r16','placements.json?v=r17')
  s=s.replace("new URL('./irradiance.json',base)","new URL('./irradiance.json?v=r17',base)")
  s=s.replace("from './contact-atlas.mjs';","from './contact-atlas.mjs?v=r17';").replace("town-field.mjs?v=r13","town-field.mjs?v=r17")
  f.write_text(s)
 f=p/'contact-atlas.mjs';s=f.read_text()
 a="const r=await fetch(new URL(ref.url,base));";assert a in s;s=s.replace(a,"const r=await fetch(new URL(ref.url+'?v=r17',base));",1)
 a="const br=await fetch(new URL(j.bin,base));";assert a in s;s=s.replace(a,"const br=await fetch(new URL(j.bin+'?v=r17',base));",1);f.write_text(s)
 f=p/'town-field.mjs';s=f.read_text()
 a="const u=new URL(d.bin,base);assert(u.origin===location.origin,'expected local radiance data');const r=await fetch(u);assert(r.ok,'capture unavailable');let a=await r.arrayBuffer();\n  if(new Uint8Array(a)[0]===31)a=await new Response(new Blob([a]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();"
 assert a in s
 s=s.replace(a,"""const u=new URL(d.bin,base);u.searchParams.set('v','r17');assert(u.origin===location.origin,'expected local radiance data');const r=await fetch(u);assert(r.ok,'capture unavailable');let a=await r.arrayBuffer();
  const hash=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),v=>v.toString(16).padStart(2,'0')).join('');
  if(new Uint8Array(a)[0]===31){assert(await hash(a)===d.sha256,'radiance compressed SHA mismatch');a=await new Response(new Blob([a]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();}
  if(d.rawHash)assert(await hash(a)===d.rawHash,'radiance decoded SHA mismatch');
  else throw Error('District light: missing decoded radiance identity');""",1)
 f.write_text(s)
