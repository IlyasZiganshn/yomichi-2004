"""Optional post-integration patch to physical ground penumbrae; requires matching ground-sun.bin.gz."""
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
def one(a,b):
 global s
 if s.count(a)!=1:raise RuntimeError(a[:60])
 s=s.replace(a,b,1)
one('uniform highp sampler2DShadow sm;','uniform highp sampler2DShadow sm;uniform highp sampler2DArray yGroundSun;uniform vec2 yGroundZ;uniform float yGroundWest;')
one('float visibility(vec3 P,vec3 N){vec4 v=', '''float visibility(vec3 P,vec3 N){
 float x0=-6.,xl=12.,z0=yGroundZ.x,zl=yGroundZ.y;float gy=(P.z-z0)/zl,sl=floor(gy);
 if(textureSize(yGroundSun,0).z==4&&P.z< -37.&&P.z>= -72.&&P.x>=yGroundWest&&P.x<14.&&(P.z< -52.||P.x< -6.||P.x>=6.)){sl=P.x< -2.?2.:3.;x0=sl<3.?yGroundWest:-2.;xl=sl<3.?-2.-yGroundWest:16.;z0=-72.;zl=35.;gy=(P.z-z0)/zl;}else{gy-=sl;if(sl>=2.)sl=-1.;}vec2 guv=vec2((P.x-x0)/xl,gy);
 if((tile==1||tile==6||tile==7)&&n.y>.82&&guv.x>.001&&guv.x<.999&&sl>=0.&&sl<float(textureSize(yGroundSun,0).z)){
  vec2 field=textureGrad(yGroundSun,vec3(guv,sl),vec2(dFdx(P.x)/xl,dFdx(P.z)/zl),vec2(dFdy(P.x)/xl,dFdy(P.z)/zl)).rg;float h=-.16+.62*(field.g*255.-1.)/254.;
  if(field.g>.003 && abs(h-P.y)<.022)return field.r;
 }
 vec4 v=''')
one('const W=await fetch(\'world.json\')', '''const gsBytes=await bytes('ground-sun.bin.gz'),hSun=new DataView(gsBytes);const sw=hSun.getUint32(4,true),shh=hSun.getUint32(8,true);
const gm=hSun.getUint32(0,true),glayers=(gm===0x344e5553||gm===0x354e5553)?4:gm===0x324e5553?2:1;
if((gm!==0x314e5553&&gm!==0x324e5553&&gm!==0x344e5553&&gm!==0x354e5553)||gsBytes.byteLength!==12+sw*shh*2*glayers)throw Error('Неверная карта солнечного диска');
const gsTex=g.createTexture();g.bindTexture(g.TEXTURE_2D_ARRAY,gsTex);g.texImage3D(g.TEXTURE_2D_ARRAY,0,g.RG8,sw,shh,glayers,0,g.RG,g.UNSIGNED_BYTE,new Uint8Array(gsBytes,12));g.generateMipmap(g.TEXTURE_2D_ARRAY);
for(let [k,x] of [[g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE]])g.texParameteri(g.TEXTURE_2D_ARRAY,k,x);
const W=await fetch('world.json')''')
one('g.useProgram(main);optics.bind(main);','g.useProgram(main);optics.bind(main);bindTex(10,g.TEXTURE_2D_ARRAY,gsTex);g.uniform1f(U(main,"yGroundWest"),gm===0x354e5553?-21:-18);g.uniform2f(U(main,"yGroundZ"),glayers>=2?-52:-26,glayers>=2?34:42);g.uniform1i(U(main,"yGroundSun"),10);')
Path(sys.argv[2]).write_text(s)
