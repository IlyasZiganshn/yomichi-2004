"""Install reversible static visibility improvements on a copy of a known tested web build.
Conservative solid rectangles only, retained canonical vertex IDs, unchanged shader matrices. Supports no-extension fallback.
"""
from pathlib import Path
import json,sys,subprocess,shutil
S=Path(__file__).parent;B,D=map(Path,sys.argv[1:3]);assert not D.exists();shutil.copytree(B,D);(D/'manifest.sha256.json').unlink(missing_ok=True);shutil.copyfile(S/'occluders.mjs',D/'occluders.mjs')
subprocess.run([sys.executable,str(S/'prepare_occlusion.py'),str(D),str(D/'opaque-rects.json')],check=True)
p=D/'render.js';s=p.read_text();old='const groups=packets(g,geo,W.tris,va);';assert s.count(old)==1
s=s.replace(old,"const blockerField=await fetch('opaque-rects.json').then(r=>r.json());if(blockerField.source!==W.sourceSha)throw Error('Culling field mismatch');const groups=packets(g,geo,W.tris,va,blockerField);")
s=s.replace('groups.draw(0,vM,vP)','groups.draw(0,vM,vP,!passMirror)');s=s.replace('spatialCells:groups.count,','spatialCells:groups.count,staticCulling:groups.stats(),');p.write_text(s)
p=D/'chunks.js';s=p.read_text();s="import{makeOccluders}from'./occluders.mjs';\n"+s
s=s.replace('packets(g,buf,triCount,vao){','packets(g,buf,triCount,vao,field){const oc=makeOccluders(field),multi=g.getExtension("WEBGL_multi_draw");let previous={};')
s=s.replace('let key=layer+', '''let my=(dv.getFloat32(base+4,true)+dv.getFloat32(base+32,true)+dv.getFloat32(base+60,true))/3,wide=false;for(let k=0;k<3;k++){let a=dv.getFloat32(base+4*k,true),b=dv.getFloat32(base+28+4*k,true),c=dv.getFloat32(base+56+4*k,true);if(Math.max(a,b,c)-Math.min(a,b,c)>9){wide=true;break}}
let key=(wide?'L':'s')+Math.floor(my/3)+':'+layer+''').replace('x/14.25','x/9.6').replace('z/14.25','z/9.6')
s=s.replace("let b=buckets.get(key);","if(layer===1)key='t:'+Math.floor(x/14.25)+':'+Math.floor(z/14.25);let b=buckets.get(key);");s=s.replace('P){let arr=[];','P,useOcc=true){let arr=[],rejected=0;const cones=useOcc?oc.prep(m,P):[];')
s=s.replace('if(!outside)arr.push(b);','if(!outside){if(oc.hidden(b,cones)){rejected+=b.count/3;continue}arr.push(b);}')
a=s.index('let tris=0;for(let b of arr)');b=s.index('return tris;',a)
s=s[:a]+'''let tris=0,calls=0;for(const b of arr)tris+=b.count/3;
 if(multi&&arr.length>0){const n=arr.length;if(n>cnt.length){cnt=new Int32Array(n);ptr=new Int32Array(n)}for(let i=0;i<n;i++){cnt[i]=arr[i].count;ptr[i]=arr[i].first*4}multi.multiDrawElementsWEBGL(g.TRIANGLES,cnt,0,g.UNSIGNED_INT,ptr,0,n);calls=1}
 else{for(const b of arr){g.drawElements(g.TRIANGLES,b.count,g.UNSIGNED_INT,b.first*4);calls++}}
 if(P&&layer===0)previous={submitted:tris,overdrawAvoided:rejected,visiblePackets:arr.length,jsDrawCalls:calls,solidCones:cones.length,multi:!!multi};'''+s[b:]
# Preserve canonical packet and triangle order for opaque coplanar panels (no re-bucketing).
if '--exact-order' in sys.argv:
 a=s.index('let my=');b=s.index('let b=buckets.get(key);',a);s=s[:a]+"let key=layer+':'+Math.floor(x/14.25)+':'+Math.floor(z/14.25);"+s[b:]
s=s.replace(' function draw(layer',' let cnt=new Int32Array(set.length),ptr=new Int32Array(set.length);\n function draw(layer').replace('return{draw,count:set.length}', 'return{draw,count:set.length,stats:()=>({...previous})}');p.write_text(s)
