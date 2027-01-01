// Exact LEQUAL bilinear comparison of a single-level DEPTH_COMPONENT24 atlas.
// Never call hardware comparison sampling inside a divergent pixel loop:
// on D3D11 it can become implicit SampleCmp and FXC forces loop unrolling.
// Direct integer fetches are derivative-free on all WebGL2 backends.
export const shadowCompareGLSL=`
#ifndef YOMI_DEPTH_COMPARE
#define YOMI_DEPTH_COMPARE
struct YDepthQuad { highp vec4 z; highp vec4 w; };
YDepthQuad yDepthQuad(highp sampler2D depthMap, highp vec2 uv){
 ivec2 size=textureSize(depthMap,0),edge=size-ivec2(1);
 vec2 p=uv*vec2(size)-.5, f=fract(p);
 ivec2 q=ivec2(floor(p)),a=clamp(q,ivec2(0),edge),b=clamp(q+ivec2(1),ivec2(0),edge);
 YDepthQuad r;
 r.z=vec4(texelFetch(depthMap,a,0).r,texelFetch(depthMap,ivec2(b.x,a.y),0).r,
          texelFetch(depthMap,ivec2(a.x,b.y),0).r,texelFetch(depthMap,b,0).r);
 r.w=vec4((1.-f.x)*(1.-f.y),f.x*(1.-f.y),(1.-f.x)*f.y,f.x*f.y);
 return r;
}
float yCompareQuad(YDepthQuad q, highp float z){
 return dot(step(vec4(clamp(z,0.,1.)),q.z),q.w);
}
float yDepthCompare(highp sampler2D depthMap, highp vec3 p){
 return yCompareQuad(yDepthQuad(depthMap,p.xy),p.z);
}
#endif
`;
