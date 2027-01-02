from pathlib import Path
import json,hashlib,gzip,sys,re
R=Path(sys.argv[1]);D=Path('perimeter-r39/lighting');g=json.load(open(D/'R39-town-grid-proof.json'));plan=json.load(open(D/'R39-probe-plan.json'))
def write(p,s):
 if isinstance(s,str):s=s.encode()
 p.unlink();p.write_bytes(s)
def sha(b):return hashlib.sha256(b).hexdigest()
a=(R/'imports/town-field-grid-r39.bin.gz').read_bytes();assert sha(a)==g['sha256']and sha(gzip.decompress(a))==g['rawSHA256']
for mode in ['day','evening','night']:
 p=R/(''if mode=='day'else mode);f=p/'imports/irradiance.json';j=json.loads(f.read_bytes());assert j['positions']==plan['positions'] and len(j['positions'])==252
 j['grid']={'version':1,'url':'town-field-grid-r39.bin.gz'if mode=='day'else '../../imports/town-field-grid-r39.bin.gz','sha256':g['sha256'],'rawSHA256':g['rawSHA256'],'positionsSHA256':g['positionsSHA256'],'inputDigest':j['inputDigest'],'blocks':g['blocks'],'dims':g['dims'],'maxCandidates':g['maxCandidates'],'rawBytes':g['rawBytes'],'probeCount':252};write(f,json.dumps(j,separators=(',',':'),ensure_ascii=False)+'\n')
 f=p/'town-field.mjs';s=f.read_text();a=s.index(' // Bound nearest five');b=s.index(' g.bindTexture(g.TEXTURE_3D,grid);',a)
 s=s[:a]+""" // Actual source-bound offline continuous nearest-five grid. Exact old runtime algorithm verified across every cell.
 const pre=irr.grid;
 assert(active&&pre&&pre.version===1&&pre.probeCount===np&&np===252&&pre.inputDigest===irr.inputDigest,'missing verified district candidate grid');
 assert(JSON.stringify(pre.dims)===JSON.stringify([67,10,105])&&pre.blocks>=1&&pre.blocks<=6&&pre.maxCandidates<=24,'invalid grid dimensions');
 const hash=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),v=>v.toString(16).padStart(2,'0')).join('');
 const pb=new ArrayBuffer(np*3*8),pv=new DataView(pb);for(let i=0;i<np;i++)for(let j=0;j<3;j++)pv.setFloat64((i*3+j)*8,p[i][j],true);
 assert(await hash(pb)===pre.positionsSHA256,'stale district probe layout');
 const u=new URL(pre.url,base);assert(u.origin===location.origin&&['town-field-grid-r39.bin.gz','../../imports/town-field-grid-r39.bin.gz'].includes(pre.url),'invalid grid path');u.searchParams.set('v','r39physical');const rr=await fetch(u);assert(rr.ok,'candidate grid missing');let a=await rr.arrayBuffer();if(new Uint8Array(a)[0]===31){assert(await hash(a)===pre.sha256,'candidate grid packed identity');a=await new Response(new Blob([a]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();}
 assert(a.byteLength===pre.rawBytes&&await hash(a)===pre.rawSHA256,'candidate grid raw identity');
 const v=new DataView(a);assert(v.getUint32(0,true)===0x39334759,'candidate grid ABI');dims=[v.getUint32(4,true),v.getUint32(8,true),v.getUint32(12,true)];let blocks=v.getUint32(16,true),maxCandidates=v.getUint32(24,true);
 assert(JSON.stringify(dims)===JSON.stringify(pre.dims)&&blocks===pre.blocks&&v.getUint32(20,true)===np&&maxCandidates===pre.maxCandidates&&v.getUint32(28,true)===dims[0]*dims[1]*dims[2]&&a.byteLength===56+dims[0]*dims[1]*dims[2]*blocks*4,'candidate grid header mismatch');
 gridLo=[v.getFloat32(32,true),v.getFloat32(36,true),v.getFloat32(40,true)];cell=[v.getFloat32(44,true),v.getFloat32(48,true),v.getFloat32(52,true)];assert(JSON.stringify(gridLo)===JSON.stringify([-60,-2,-148])&&JSON.stringify(cell)===JSON.stringify([2,2,2]),'candidate grid bounds mismatch');
 const raw=new Uint8Array(a,56);for(let i=0;i<dims[0]*dims[1]*dims[2];i++){let count=0,ended=false;for(let k=0;k<blocks*4;k++){const t=raw[i*blocks*4+k];if(t===255){ended=true;continue;}assert(!ended&&t<np,'candidate grid id');count++;}assert(count>=5&&count<=maxCandidates,'candidate grid count');}
""" +s[b:]
 s=s.replace("u.searchParams.set('v','r28phys')","u.searchParams.set('v','r39physical')").replace("u.searchParams.set('v','r34physical')","u.searchParams.set('v','r39physical')");write(f,s)
 f=p/'mixed-sun.mjs';s=f.read_text();s=s.replace('||P.y>.80||geom.y<.79','||geom.y<.79');ATLAS=chr(36)+'{atlas}'
 needle=' vec2 wh=vec2(textureSize('+ATLAS+',0).xy);';assert s.count(needle)==1
 insert=""" if(textureSize(ATLAS,0).z>=8&&(P.y>.80||min(u.x,u.y)<=0.||max(u.x,u.y)>=1.)){vec2 north=(P.xz+vec2(58.,147.))/vec2(116.,90.);if(min(north.x,north.y)>0.&&max(north.x,north.y)<1.){u=north;dx=gx/vec2(116.,90.);dy=gy/vec2(116.,90.);layer=7;}}
 if((layer!=7&&P.y>.80)||(layer==7&&P.y>9.70))return vec2(1.,0.);
 float heightScale=layer==7?10.:1.10;vec2 validHeight=layer==7?vec2(.026,.075):vec2(.013,.040);vec2 stableHeight=layer==7?vec2(.020,.052):vec2(.008,.024);
""".replace('ATLAS',ATLAS)
 s=s.replace(needle,insert+needle).replace('1.10*(tap.g*255.-1.)','heightScale*(tap.g*255.-1.)').replace('smoothstep(.013,.040,abs(h-P.y))','smoothstep(validHeight.x,validHeight.y,abs(h-P.y))').replace('1.10*(low.g*255.-1.)','heightScale*(low.g*255.-1.)').replace('smoothstep(.008,.024,abs(h-P.y))','smoothstep(stableHeight.x,stableHeight.y,abs(h-P.y))');write(f,s)
 f=p/'render.js';s=f.read_text().replace('glayers=gm===0x374e5553?7:','glayers=gm===0x384e5553?8:gm===0x374e5553?7:').replace('gm!==0x374e5553)||','gm!==0x374e5553&&gm!==0x384e5553)||').replace('gm===0x374e5553?-21','gm===0x374e5553||gm===0x384e5553?-21').replace('mixed-sun.mjs?v=r22south','mixed-sun.mjs?v=r39physical')
 for n in ['ground-receivers.bin.gz','imports-render.mjs']:s=re.sub(re.escape(n)+r'\?v=[\w-]+',n+'?v=r39physical',s)
 write(f,s)
 f=p/'imports-render.mjs';s=f.read_text()
 for n in ['irradiance.json','placements.json','town-field.mjs','contact-atlas.mjs','mixed-sun.mjs']:s=re.sub(re.escape(n)+r'\?v=[\w-]+',n+'?v=r39physical',s)
 write(f,s)
 f=p/'main.js';s=f.read_text();s=re.sub(r'render\.js\?v=[\w-]+','render.js?v=r39physical',s);write(f,s)
 f=p/'index.html';s=f.read_text();s=re.sub(r'main\.js\?v=[\w-]+','main.js?v=r39physical',s);write(f,s)
 print(mode,'verified expanded candidate grid wired, SUN8 allowed')
