#!/usr/bin/env python3
"""Separate night photographic-meter overlay (no source/native field/sky color edits).
World/camera exposure uses geometry mask vs sky; target actual midgray, protect broad
foreground highlights, natural sky display reference one decade below midgray. No local
screen color multiplier, tint, or fabricated emitters. Must visually A/B exact candidate.
"""
from pathlib import Path
import argparse,json,hashlib,math,re
D=Path(__file__).resolve().parent;SHA=lambda p:hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest();
def f(x):return f'{x:.12f}'
def run(stage,out):
 p=json.loads((stage/'lighting-profile.json').read_text());assert p['kind']=='night' and p['solarEoverPi']==[0,0,0];j=(stage/'lighting-profile.mjs').read_text();cfg=json.loads(re.search(r'export const PROFILE=Object.freeze\((\{.*\})\);',j)[1]);cam=cfg['camera'];assert cam['bins']==128;lo,hi=cam['histMin'],cam['histMax'];span=cam['maxEV']-cam['minEV'];N=cam['bins'];base=cam['baseEV'];EVmin=cam['minEV'];EVmax=cam['maxEV'];SKY_KEY=.018;GEOM_KEY=.18;Q90_KEY=.80;Q98_KEY=4.;ref=base+math.log2(SKY_KEY);old=(stage/'optical-module.js').read_text();r=(stage/'render.js').read_text();a='export const meterFS=`';b='`;\nexport async function loadOptics';assert old.count(a)==1 and old.count(b)==1;start=old.index(a)+len(a);end=old.index(b,start);meter=f'''// Night camera-only exposure: actual geometry coverage alpha, not a lighting tint.
// All material, Lambertian/GGX, lamp energy and astronomical sky remain scene-linear.
in vec2 uv;out vec4 outEV;uniform sampler2D scene;uniform sampler2D lastEV;uniform float dt;uniform int firstReading;uniform vec2 viewUV;
const float baseEV={f(base)},lo={f(lo)},hi={f(hi)},skyRefEV={f(ref)};const int NB={N};
void main(){{
 float hist[NB],mom[NB];for(int i=0;i<NB;i++){{hist[i]=0.;mom[i]=0.;}}
 float geomWeight=0.,skyWeight=0.,skyLogSum=0.;
 for(int y=0;y<11;y++)for(int x=0;x<15;x++){{
  vec2 q=(vec2(float(x),float(y))+.5)/vec2(15.,11.),d=(q-.5)*2.;float w=.14+.86*exp(-1.9*dot(d,d));
  vec4 c=texture(scene,q*viewUV);float l=log2(clamp(dot(max(vec3(0.),c.rgb),vec3(.2126,.7152,.0722)),exp2(lo),exp2(hi)));
  // MSAA or transparent surfaces contribute actual fractional coverage.
  // The sky itself is alpha=0 only in HDR atmosphere; final display alpha stays 1.
  float g=w*clamp(c.a,0.,1.),s=w-g;int k=int(clamp(floor((l-lo)*{f(N/(hi-lo))}),0.,{f(N-1)}));hist[k]+=g;mom[k]+=l*g;geomWeight+=g;skyWeight+=s;
  // Meter sky background, not the tiny astronomical point sources. Allow natural
  // airglow gradient and true background brightness; stars remain unchanged in output.
  skyLogSum+=s*min(l,-baseEV+1.5);
 }}
 float skyLog=skyWeight>.001?skyLogSum/skyWeight:-baseEV;
 float skyEV=clamp(min(log2({f(SKY_KEY)})-skyLog,skyRefEV+.5),{f(EVmin)},{f(EVmax)});
 float cum=0.,rw=0.,sum=0.,q90=hi,q98=hi;bool first90=true,first98=true;
 for(int k=0;k<NB;k++){{float a=cum;cum+=hist[k];float v=hist[k]>.000001?mom[k]/hist[k]:lo+(float(k)+.5)*{f((hi-lo)/N)};float w=max(0.,min(cum,geomWeight*.85)-max(a,geomWeight*.15));rw+=w;sum+=v*w;
  if(cum>=geomWeight*.90&&first90){{q90=v;first90=false;}}if(cum>=geomWeight*.98&&first98){{q98=v;first98=false;}}}}
 float meanLog=rw>.001?sum/rw:skyLog;
 // Photographic middle gray is 18%; don't bias toward an enormous fully-dark
 // sky gain when a substantial part of the view is an actually illuminated street.
 // 90th geometry percentile preserves broad material/road highlights, 98th leaves
 // headroom for local luminaires. Tiny bulbs may still legitimately approach white.
 float geomEV=geomWeight>.001?min(min(log2({f(GEOM_KEY)})-meanLog,log2({f(Q90_KEY)})-q90),log2({f(Q98_KEY)})-q98):skyEV;
 // No illuminated/exposure-free overlay: one global camera. Closed rooms remain
 // dark if their physical luminance falls below the fully dark-adapted sky reference.
 geomEV=min(geomEV,skyEV);float skyFraction=skyWeight/max(geomWeight+skyWeight,.001);float skyFocus=smoothstep(.55,.90,skyFraction);
 float target=clamp(mix(geomEV,skyEV,skyFocus),{f(EVmin)},{f(EVmax)});
 vec2 b=texture(lastEV,vec2(.5)).rg;float prev=(b.x+b.y/255.)*{f(span)}+({f(EVmin)});float delta=target-prev;
 // Physically inspired rapid light adaptation, slower dark adaptation. Actual
 // foreground exposure crosses gradually to the global sky exposure as the eye looks up.
 float tau=delta<0.?.22:2.0;float speed=1.-exp(-clamp(dt,0.,4.)/tau);float current=firstReading!=0?target:abs(delta)<.018?prev:prev+delta*speed;
 float t=clamp((current-({f(EVmin)}))/{f(span)},0.,1.);float top=floor(t*255.)/255.;outEV=vec4(top,(t-top)*255.,clamp((target-({f(EVmin)}))/{f(span)},0.,1.),clamp((mix(meanLog,skyLog,skyFocus)-lo)/(hi-lo),0.,1.));
}}
''';s=old[:start]+meter+old[end:]
 # The only scene alpha change labels sky for the physically metered foreground.
 # Opaque world draw receives alpha1, preexisting blending/linear HDR color unchanged.
 anchor='o=vec4(min(vec3(60000.),s),1.);}`;';assert r.count(anchor)==1;r2=r.replace(anchor,'o=vec4(min(vec3(60000.),s),0.);}`;',1)
 out.mkdir(exist_ok=False);(out/'optical-module.js').write_text(s);(out/'render.js').write_text(r2);rec={'status':'SOURCE_OVERLAY_READY','profileSHA256':SHA(stage/'lighting-profile.json'),'nativeInputDigest':json.loads((stage/'imports/irradiance.json').read_text())['inputDigest'],'oldRuntimeSHA256':{f:SHA(stage/f)for f in ['optical-module.js','render.js']},'overlaySHA256':{f:SHA(out/f)for f in ['optical-module.js','render.js']},'policy':{'geometryMidGray':GEOM_KEY,'skyReferenceKey':SKY_KEY,'skyKeyExplanation':'one decade below 18% midgray for actual moonless scotopic background; derived global exposure, not tinted sky','geometryHighlight90':Q90_KEY,'geometryHighlight98':Q98_KEY,'geometryMaxEV':'actual sky dark-adapted target','globalSkyAdaptationBlend':[.55,.90],'lightAdaptationTauS':.22,'darkAdaptationTauS':2.,'sourceReferenceSkyEV':ref,'sourceReferenceSkyGain':2**ref,'cameraExposureOnly':True,'sameNativePhysicalInputs':True,'noLocalColorMultiplier':True},'sources':['https://google.github.io/filament/main/filament.html','https://files.cie.co.at/842_CIE_TN_005-2016.pdf','https://cie.co.at/eilvterm/17-21-035'],'notes':'Sky alpha is metering-only coverage, final output alpha remains 1. Global camera exposure adapts to lit foreground or true open sky; no HDR energy change. Actual ordinary visual and performance gate required.'};(out/'overlay-receipt.json').write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps(rec,indent=2));sh=out.parent/'egl-meter';sh.mkdir(exist_ok=False);prefix='#version 300 es\nprecision highp float;precision highp int;\n';full=re.search(r'const full=II\+`(.*?)`;',r,re.S)[1];(sh/'meter.vert').write_text(prefix+full);(sh/'meter.frag').write_text(prefix+meter)
if __name__=='__main__':
 q=argparse.ArgumentParser();q.add_argument('stage',type=Path);q.add_argument('out',type=Path);a=q.parse_args();run(a.stage,a.out)
