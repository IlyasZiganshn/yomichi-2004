#!/usr/bin/env python3
"""Runtime YFS3 variable native metric chart compatibility, same two samplers
(`irradiance`, `ySurface`) and same geometry. Also supports exact V5 YFS2 fallback.
Apply after existing native/mixed rendering patches; source anchors strict.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1])/'render.js';s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,f'Unexpected renderer anchor {a[:90]}';s=s.replace(a,b,1)
a="if(field.a<0.){int k=int(-field.a-1.);ivec2 atlas=textureSize(ySurface,0);vec2 coord=(vec2(k%64,k/64)*14.+.5+clamp(yBary,vec2(0.),vec2(1.))*13.)/vec2(atlas);field.rgb=texture(ySurface,coord).rgb;}"
b="if(field.a<0.){int k=int(-field.a-1.),j=2*triCount+k;ivec2 atlas=textureSize(ySurface,0);vec4 rect=texelFetch(irradiance,ivec2(j%wh.x,j/wh.x),0);vec2 coord=(rect.xy+.5+clamp(yBary,vec2(0.),vec2(1.))*(rect.z-1.))/vec2(atlas);field.rgb=texture(ySurface,coord).rgb;}"
rep(a,b)
a="""const sr=await bytes('surface-field.bin.gz'),si=new DataView(sr),sk=si.getUint32(8,true),ss=si.getUint32(12,true),sc=si.getUint32(16,true),sOff=20+4*sk,sw0=ss*sc,sh0=Math.ceil(sk/sc)*ss;
if(si.getUint32(0,true)!==0x32534659||si.getUint32(4,true)!==W.tris||ss!==14||sc!==64||sr.byteLength!==sOff+sw0*sh0*8)throw Error('Неверная карта рассеянного света квартала');
const ids=new Uint32Array(sr,20,sk),sTex=g.createTexture();"""
b="""const sr=await bytes('surface-field.bin.gz'),si=new DataView(sr),sMagic=si.getUint32(0,true),sk=si.getUint32(8,true),ss=si.getUint32(12,true),sc=si.getUint32(16,true),isFine=sMagic===0x33534659,sOff=20+(isFine?16:4)*sk,sw0=isFine?ss:ss*sc,sh0=isFine?sc:Math.ceil(sk/sc)*ss;
if((sMagic!==0x32534659&&!isFine)||si.getUint32(4,true)!==W.tris||(!isFine&&(ss!==14||sc!==64))||sk<1||sk>W.tris||sw0<1||sh0<1||sw0>g.getParameter(g.MAX_TEXTURE_SIZE)||sh0>g.getParameter(g.MAX_TEXTURE_SIZE)||sr.byteLength!==sOff+sw0*sh0*8)throw Error('Неверная карта рассеянного света квартала');
const ids=new Uint32Array(sk),sRects=new Float32Array(sk*4),seen=new Set();let fineCharts=0;
for(let i=0;i<sk;i++){let id,x,y,z;if(isFine){let off=20+i*16;id=si.getUint32(off,true);x=si.getUint32(off+4,true);y=si.getUint32(off+8,true);z=si.getUint32(off+12,true);}else{id=si.getUint32(20+i*4,true);x=i%sc*ss;y=Math.floor(i/sc)*ss;z=ss;}
 if(id>=W.tris||seen.has(id)||z<2||z>128||x+z>sw0||y+z>sh0)throw Error('Неверный адрес физической карты стены');seen.add(id);ids[i]=id;sRects.set([x,y,z,0],i*4);if(z>14)fineCharts++;}
const sTex=g.createTexture();"""
rep(a,b);rep('rh=Math.ceil(W.tris*2/rw)','rh=Math.ceil((W.tris*2+sk)/rw)');rep("g.texImage2D(g.TEXTURE_2D,0,g.RGBA32F,rw,rh,0,g.RGBA,g.FLOAT,pdata);","pdata.set(sRects,W.tris*8);g.texImage2D(g.TEXTURE_2D,0,g.RGBA32F,rw,rh,0,g.RGBA,g.FLOAT,pdata);")
rep('hdrSamples:samples,displayAllocations:allocs','hdrSamples:samples,nativeWallAtlas:{encoding:isFine?\'YFS3\':\'YFS2\',charts:sk,fineCharts,width:sw0,height:sh0},displayAllocations:allocs')
p.write_text(s)
