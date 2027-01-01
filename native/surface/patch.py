"""Consume a frozen, compiled lighting atlas; install into ordinary staged render.js, after other patches. pass project src or pages dir."""
from pathlib import Path
import sys
P=Path(sys.argv[1])/'render.js';s=P.read_text()
def rep(o,n):
 global s
 assert s.count(o)==1,o
 s=s.replace(o,n)
rep('out vec3 p;out vec3 n;out vec2 uv;', 'out vec2 yBary;out vec3 p;out vec3 n;out vec2 uv;')
rep('tri=gl_VertexID/3;n=normalize','tri=gl_VertexID/3;int corner=gl_VertexID%3;yBary=vec2(corner==1?1.:0.,corner==2?1.:0.);n=normalize')
rep('const material= `in vec3 p;', 'const material= `in vec2 yBary;in vec3 p;')
rep('uniform vec3 eye;uniform mat4 lm;','uniform highp sampler2D ySurface;uniform vec3 eye;uniform mat4 lm;')
rep('float shadow=visibility(p,N);','''if(field.a<0.){int k=int(-field.a-1.);ivec2 atlas=textureSize(ySurface,0);vec2 coord=(vec2(k%64,k/64)*14.+.5+clamp(yBary,vec2(0.),vec2(1.))*13.)/vec2(atlas);field.rgb=texture(ySurface,coord).rgb;}float shadow=visibility(p,N);''')
rep('let rad=g.createTexture()', '''const sr=await bytes('surface-field.bin.gz'),si=new DataView(sr),sk=si.getUint32(8,true),ss=si.getUint32(12,true),sc=si.getUint32(16,true),sOff=20+4*sk,sw0=ss*sc,sh0=Math.ceil(sk/sc)*ss;
if(si.getUint32(0,true)!==0x32534659||si.getUint32(4,true)!==W.tris||ss!==14||sc!==64||sr.byteLength!==sOff+sw0*sh0*8)throw Error('Неверная карта рассеянного света квартала');
const ids=new Uint32Array(sr,20,sk),sTex=g.createTexture();g.bindTexture(g.TEXTURE_2D,sTex);g.texImage2D(g.TEXTURE_2D,0,g.RGBA16F,sw0,sh0,0,g.RGBA,g.HALF_FLOAT,new Uint16Array(sr,sOff));for(let [k,v]of [[g.TEXTURE_MIN_FILTER,g.LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D,k,v);
let rad=g.createTexture()''')
rep("pdata.set(new Float32Array(ir));","pdata.set(new Float32Array(ir));for(let i=0;i<ids.length;i++)pdata[4*ids[i]+3]=-i-1;")
rep('g.useProgram(main);optics.bind(main);',"g.useProgram(main);bindTex(14,g.TEXTURE_2D,sTex);g.uniform1i(U(main,'ySurface'),14);optics.bind(main);")
P.write_text(s)
