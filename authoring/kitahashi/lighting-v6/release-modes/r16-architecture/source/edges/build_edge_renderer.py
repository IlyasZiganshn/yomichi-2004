from pathlib import Path
import json,struct,gzip,numpy as np
src=Path("../r16-base/district-edge.mjs").read_text()
layout=json.load(open("edge-layout.json"))["r16"]
raw=gzip.open("edge-scene.bin.gz").read()
_,count,stride,solid=struct.unpack_from("<4sIII",raw)
a=np.frombuffer(raw,dtype='<f4',offset=16).reshape((-1,16))
s=layout["originalHouseRangeTriangles"][0]*3;g=solid
ranges=[]
for h in layout["reconstructedHouses"]:
 oc=h["opaqueTriangles"]*3;gc=h["glassTriangles"]*3
 box=np.concatenate((a[s:s+oc,:3],a[g:g+gc,:3]),axis=0);lo=box.min(0);hi=box.max(0)
 ranges.append([s,oc,g,gc,*(lo-.03).round(3).tolist(),*(hi+.03).round(3).tolist()]);s+=oc;g+=gc
assert s+(layout["retainedNonHouseTriangles"]-layout["originalHouseRangeTriangles"][0])*3==solid
assert g==count
prefix=layout["originalHouseRangeTriangles"][0]*3
suffix=s
src=src.replace('R14 visual edge infill','R16 individually reconstructed edge dwellings')
src=src.replace('out vec2 meta;','out vec2 meta;flat out int edgeKind;').replace('meta=aData.xy;','meta=aData.xy;edgeKind=int(round(aData.w));')
src=src.replace('in vec2 meta;','in vec2 meta;flat in int edgeKind;')
src=src.replace('vec4 texel=texture(edgeColor,vec3(uv,float(tile)));if((tile==8||tile==10||tile==23)&&texel.a<.50)discard;', 'if(tile==8||tile==10||tile==23){vec4 texel=texture(edgeColor,vec3(uv,float(tile)));if(texel.a<.50)discard;}')
src=src.replace('uniform highp sampler2D edgeShadow;', 'uniform highp sampler2D edgeShadow;uniform highp sampler2DArray archColor;uniform highp sampler2DArray archSurface;')
src=src.replace('vec4 texel=texture(edgeColor,vec3(uv,float(tile)));\n bool foliage=', '''vec2 gx=dFdx(uv),gy=dFdy(uv);vec4 texel=tile<24?textureGrad(edgeColor,vec3(uv,float(tile)),gx,gy):textureGrad(archColor,vec3(uv,float(tile-24)),gx,gy);
 bool foliage=''')
src=src.replace('vec3 matData=texture(edgeSurface,vec3(uv,float(tile))).rgb;', '''vec3 matData=(tile<24?textureGrad(edgeSurface,vec3(uv,float(tile)),gx,gy):textureGrad(archSurface,vec3(uv,float(tile-24)),gx,gy)).rgb;
 if(edgeKind==1){
  float F=.04258+.95742*pow(1.-max(dot(N,V),0.),5.),R=2.*F/(1.+F);
  vec3 rd=reflect(-V,N);vec3 env=textureLod(yAngularSky,vec2(fract(atan(rd.z,rd.x)*.1591549431+1.),clamp(rd.y,0.,1.)),1.).rgb;
  // Window is one sheet over individually modelled reveals/interior shades;
  // two-interface Fresnel reflection and neutral transmission. No opaque
  // fake-blue facade. Backing geometry is depth tested in the opaque pass.
  if(rd.y<0.)env=diffuseField(rd)*.36;
  float opacity=clamp(R+.035,.07,.98);
  outColor=vec4(max(vec3(0.),env*R/opacity*tint),opacity);return;
 }''')
src=src.replace('float rough=foliage?.82:clamp(matData.b,.38,.96);','float metal=edgeKind==3?.82:0.;float rough=foliage?.82:clamp(matData.b,metal>0.?.24:.38,.96);')
src=src.replace('vec3 F=vec3(.038)+(1.-.038)*pow(1.-vh,5.);','vec3 F0=mix(vec3(.038),C,metal);vec3 F=F0+(1.-F0)*pow(1.-vh,5.);')
src=src.replace('*(1.-.038);','*(1.-.038)*(1.-metal);')
src=src.replace(' const path=new URL', ''' // The 23 exact geometry ranges are independently frustum culled by AABB,
 // no distance LOD or replacement silhouette. Original non-house infill
 // remains a distinct unchanged draw. All static opaque objects cast depth.
 const lots='''+json.dumps(ranges,separators=(',',':'))+''';
 const prefix='''+str(prefix)+''',suffix='''+str(suffix)+''';
 const path=new URL''')
src=src.replace('0x31444559','0x32444559')
src=src.replace(" const count=dv.getUint32(4,true);"," const count=dv.getUint32(4,true),opaqueCount=dv.getUint32(12,true);")
src=src.replace('raw.byteLength!==12+count*64||count>400000','raw.byteLength!==16+count*64||count>1500000||opaqueCount%3||opaqueCount!=='+str(solid)+'||count!=='+str(count))
src=src.replace('new Float32Array(raw,12)','new Float32Array(raw,16)')
src=src.replace(' const lit=program(g,VS,shader(skyGLSL))', ''' // The two texture arrays preserve independent sRGB colour and raw linear
 // normal/roughness channels. Sequential uploads bound decode memory.
 const materialNames=['plaster','white','agedWood','cedar','yakisugi','roof','paintedMetal','flatMetal'];
 async function loadArch(channel){
  const t=g.createTexture();g.activeTexture(g.TEXTURE4);g.bindTexture(g.TEXTURE_2D_ARRAY,t);
  g.texStorage3D(g.TEXTURE_2D_ARRAY,10,g.RGBA8,512,512,8);
  for(const [i,name] of materialNames.entries()){
   const url=new URL('./edge-materials/'+name+'-'+channel+'.webp',import.meta.url);
   const response=await fetch(url);if(!response.ok)throw Error('District facade material '+response.status+' '+name);
   const img=await createImageBitmap(await response.blob(),{colorSpaceConversion:'none',premultiplyAlpha:'none'});
   if(img.width!==512||img.height!==512){img.close();throw Error('District facade texture size '+name)}
   g.activeTexture(g.TEXTURE4);g.bindTexture(g.TEXTURE_2D_ARRAY,t);g.texSubImage3D(g.TEXTURE_2D_ARRAY,0,0,0,i,512,512,1,g.RGBA,g.UNSIGNED_BYTE,img);img.close();
  }
  g.generateMipmap(g.TEXTURE_2D_ARRAY);g.texParameteri(g.TEXTURE_2D_ARRAY,g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR);g.texParameteri(g.TEXTURE_2D_ARRAY,g.TEXTURE_MAG_FILTER,g.LINEAR);g.texParameteri(g.TEXTURE_2D_ARRAY,g.TEXTURE_WRAP_S,g.REPEAT);g.texParameteri(g.TEXTURE_2D_ARRAY,g.TEXTURE_WRAP_T,g.REPEAT);
  return t;
 }
 const archColor=await loadArch('base'),archSurface=await loadArch('packed');
 const lit=program(g,VS,shader(skyGLSL))''')
src=src.replace('g.drawArrays(g.TRIANGLES,0,count)}','g.drawArrays(g.TRIANGLES,0,opaqueCount)}')
src=src.replace(' return {\n   draw(vM,P,clip,time){',''' let visibleLots=0,visibleTriangles=0;
 function inFrustum(m,b){
  // Six homogeneous clip half-spaces; select the AABB support vertex of
  // each plane. A house that intersects the plane is always retained.
  for(let k=0;k<3;k++)for(const sign of [-1,1]){
   const x=m[3]+sign*m[k],y=m[7]+sign*m[k+4],z=m[11]+sign*m[k+8],w=m[15]+sign*m[k+12];
   if(x*(x<0?b[4]:b[7])+y*(y<0?b[5]:b[8])+z*(z<0?b[6]:b[9])+w<0)return false;
  }
  return true;
 }
 return {
   draw(vM,P,clip,time){''')
src=src.replace('bindArrays(lit);optics.bindSky(lit);','bindArrays(lit);optics.bindSky(lit);g.activeTexture(g.TEXTURE4);g.bindTexture(g.TEXTURE_2D_ARRAY,archColor);g.uniform1i(U("archColor"),4);g.activeTexture(g.TEXTURE5);g.bindTexture(g.TEXTURE_2D_ARRAY,archSurface);g.uniform1i(U("archSurface"),5);')
src=src.replace('g.drawArrays(g.TRIANGLES,0,count);g.bindVertexArray(null);','''g.drawArrays(g.TRIANGLES,0,prefix);g.drawArrays(g.TRIANGLES,suffix,opaqueCount-suffix);
    const visible=lots.filter(b=>inFrustum(vM,b));visibleLots=visible.length;visibleTriangles=(prefix+opaqueCount-suffix)/3;
    for(const b of visible){g.drawArrays(g.TRIANGLES,b[0],b[1]);visibleTriangles+=(b[1]+b[3])/3;}
    // All glass sheets are separate geometry and exactly depth-tested
    // against opaque backing. Sort per lot, no depth writes, restore state.
    if(visible.length){visible.sort((a,b)=>{
     const d=r=>(P[0]-(r[4]+r[7])*.5)**2+(P[1]-(r[5]+r[8])*.5)**2+(P[2]-(r[6]+r[9])*.5)**2;return d(b)-d(a)});
     g.enable(g.BLEND);g.blendFunc(g.SRC_ALPHA,g.ONE_MINUS_SRC_ALPHA);g.depthMask(false);for(const b of visible)g.drawArrays(g.TRIANGLES,b[2],b[3]);g.depthMask(true);g.disable(g.BLEND);}
    g.bindVertexArray(null);''')
src=src.replace('kind:profile.kind})','kind:profile.kind,visibleLots,visibleTriangles,lots:lots.length,vertexBytes:count*64,textureBytes:22369600})')
Path("district-edge.mjs").write_text(src)
