#version 300 es
precision highp float;precision highp int;

uniform highp samplerCube yNightSkyCube;
vec3 yNightSky(vec3 d){return texture(yNightSkyCube,normalize(d)).rgb;}
in vec2 uv;out vec4 o;uniform vec3 fw,rt,up,sunDir;uniform float aspect,tanF;void main(){vec2 k=uv*2.-1.;vec3 d=normalize(fw+rt*k.x*tanF*aspect+up*k.y*tanF);float g=max(dot(d,sunDir),0.);
float antialias=max(.0000004,fwidth(g));float disk=smoothstep(.99998922-antialias,.99998922+antialias,g);
vec3 s=yNightSky(d)+disk*vec3(0.000000000000,0.000000000000,0.000000000000);
o=vec4(min(vec3(60000.),s),1.);}