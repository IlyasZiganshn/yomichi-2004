// Real-weathered road material for existing authored pavement only. Both
// albedo and normal/roughness use the scan's physical footprint. No tint on
// buildings, no screen-space overlay, glued grass, reflection or baked shade.
export const roadGLSL=`
uniform highp sampler2DArray dayRoadColor;
uniform highp sampler2DArray dayRoadSurface;
void measurePavement(vec3 p,vec3 geom,vec3 measuredOverall,vec3 oldC,vec3 oldN,inout vec3 C,inout vec3 N,inout vec3 scalar){
 vec2 road=vec2(p.x,-p.z),fieldUV=(p.xz-vec2(-23.,-76.))/vec2(46.,112.);
 // Authoring mask Y is geographic +Z, raw image rows are uploaded without vertical flip.
 vec3 age=texture(dayRoadSurface,vec3(clamp(fieldUV,vec2(.0005),vec2(.9995)),2.)).rgb;
 vec2 u4=road*.25+vec2(.17,.56),u3=vec2(road.x*.986-road.y*.167,road.x*.167+road.y*.986)/3.+vec2(.23,.33);
 vec3 c4=texture(dayRoadColor,vec3(u4,0.)).rgb,c3=texture(dayRoadColor,vec3(u3,1.)).rgb;
 vec3 n4=texture(dayRoadSurface,vec3(u4,0.)).rgb,n3=texture(dayRoadSurface,vec3(u3,1.)).rgb;
 float distanceEdge=(age.r-.5)*1.5;
 float fx=max(.012,fwidth(distanceEdge)*.72),cut=1.-smoothstep(-fx,fx,distanceEdge);
 // Convention: normal_GL Y is increasing map V; world +V points to -Z.
 vec2 a=(n4.rg*2.-1.),b=(n3.rg*2.-1.);
 b=vec2(.986*b.x+.167*b.y,-.167*b.x+.986*b.y);
 vec2 micro=mix(a,b,age.g)*.88;vec3 dry=mix(c4*.72,c3*.95,age.g);
 // Only authentic coarse tonal variation (separate measured spatial frequencies).
 dry*=mix(.90,1.10,age.b);
 float rough=mix(n4.b,n3.b,age.g);
 vec3 ng=normalize(geom);if(ng.y<0.)ng=-ng;vec3 tangent=normalize(vec3(1.,0.,0.)-ng*ng.x),bitangent=normalize(cross(ng,tangent));
 vec3 asphaltN=normalize(tangent*micro.x+bitangent*micro.y+ng*sqrt(max(.12,1.-dot(micro,micro))));
 // Utility reinstatement is actual scanned aggregate, not a flat legacy
 // color layer. Independent translated metre-scale samples preserve the local
 // pair's measured colour, normal/roughness and weathering; the fresh trench
 // has only a physically modest 12% lower diffuse response. Bitumen is narrow.
 float seal=1.-smoothstep(.008,.018+fx,abs(distanceEdge));
 vec2 u4p=u4+vec2(.439,.237),u3p=u3+vec2(.271,.613);
 vec3 pc4=texture(dayRoadColor,vec3(u4p,0.)).rgb,pc3=texture(dayRoadColor,vec3(u3p,1.)).rgb;
 vec3 pn4=texture(dayRoadSurface,vec3(u4p,0.)).rgb,pn3=texture(dayRoadSurface,vec3(u3p,1.)).rgb;
 vec2 pa=pn4.rg*2.-1.,pb=pn3.rg*2.-1.;pb=vec2(.986*pb.x+.167*pb.y,-.167*pb.x+.986*pb.y);vec2 pm=mix(pa,pb,age.g)*.88;
 vec3 patchN=normalize(tangent*pm.x+bitangent*pm.y+ng*sqrt(max(.12,1.-dot(pm,pm))));
 vec3 patchDry=mix(pc4*.72,pc3*.95,age.g)*mix(.90,1.10,age.b)*.88;float patchRough=mix(pn4.b,pn3.b,age.g);
 dry=mix(dry,patchDry,cut);dry=mix(dry,dry*.72,seal*.60);
 C=dry;N=normalize(mix(asphaltN,patchN,cut));scalar.b=mix(mix(rough,patchRough,cut),.53,seal);
}`;
export async function createDayRoad(g){
 const root=new URL('./materials/road/',location.href);
 let ents=[['surface0-color.webp','surface1-color.webp'],['surface0-nrough.webp','surface1-nrough.webp','civil-field.webp']];
 const aniso=g.getExtension('EXT_texture_filter_anisotropic');
 const tex=await Promise.all(ents.map(async(list,j)=>{let images=await Promise.all(list.map(async n=>{let resp=await fetch(new URL(n,root));if(!resp.ok)throw Error('Материал дорожного покрытия недоступен: '+n);return createImageBitmap(await resp.blob(),{colorSpaceConversion:'none',premultiplyAlpha:'none',imageOrientation:'none'});}));
 let t=g.createTexture();g.bindTexture(g.TEXTURE_2D_ARRAY,t);g.texStorage3D(g.TEXTURE_2D_ARRAY,11,j===0?g.SRGB8_ALPHA8:g.RGBA8,1024,1024,list.length);
 images.forEach((im,i)=>{if(im.width!==1024||im.height!==1024)throw Error('Invalid metric road map');g.texSubImage3D(g.TEXTURE_2D_ARRAY,0,0,0,i,1024,1024,1,g.RGBA,g.UNSIGNED_BYTE,im);im.close();});
 g.generateMipmap(g.TEXTURE_2D_ARRAY);g.texParameteri(g.TEXTURE_2D_ARRAY,g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR);g.texParameteri(g.TEXTURE_2D_ARRAY,g.TEXTURE_MAG_FILTER,g.LINEAR);if(aniso)g.texParameterf(g.TEXTURE_2D_ARRAY,aniso.TEXTURE_MAX_ANISOTROPY_EXT,Math.min(8,g.getParameter(aniso.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));return t;}));
 const locations=new Map();return {bind(p){let l=locations.get(p);if(!l){l=['dayRoadColor','dayRoadSurface'].map(n=>g.getUniformLocation(p,n));locations.set(p,l);}for(let i=0;i<2;i++){let s=i===0?4:15;g.activeTexture(g.TEXTURE0+s);g.bindTexture(g.TEXTURE_2D_ARRAY,tex[i]);g.uniform1i(l[i],s);}}};
}
