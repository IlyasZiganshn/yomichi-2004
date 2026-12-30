#!/usr/bin/env python3
"""Single-sampler static two-cascade shadows, for v3 large horizon builds."""
from pathlib import Path
import shutil,sys
home=Path(__file__).resolve().parent;d=Path(sys.argv[1]).resolve()
if d.name in {'candidate-v2-play','v2stage','fixture'}:raise SystemExit('Frozen/matched fixture')
def ch(s,a,b):
 if s.count(a)!=1:raise ValueError('shadow ABI changed '+a[:100])
 return s.replace(a,b)
p=d/'imports-render.mjs';s=p.read_text()
a=s.index('export const importedShadowGLSL=');b=s.index('const vertex=',a)
s=s[:a]+'''import {cascadeShadowGLSL,shadowAtlasLayout,PLAYABLE_SHADOW_RECEIVERS} from './cascade-shadow.mjs';
export const importedShadowGLSL=cascadeShadowGLSL;
'''+s[b:]
s=ch(s,'function shadowProjection(bounds,sun){','function shadowProjection(bounds,sun,fit=bounds){')
s=ch(s,'const view=look(c.map((x,i)=>x+toSun[i]),sun.map(x=>-x));const [a,b]=corners(bounds,view);','const view=look(c.map((x,i)=>x+toSun[i]),sun.map(x=>-x));const [a,b]=corners(fit,view),[da,db]=corners(bounds,view);')
s=ch(s,'near=Math.max(.05,-b[2]-12),far=-a[2]+22;','near=Math.max(.05,-Math.max(b[2],db[2])-12),far=-Math.min(a[2],da[2])+22;')
s=ch(s,'const shadowSize=g.getParameter(g.MAX_TEXTURE_SIZE)>=2560?2048:1536,iLM=shadowProjection(bounds,SUN),is=g.createTexture(),sf=g.createFramebuffer();',
'''const atlas=shadowAtlasLayout(g.getParameter(g.MAX_TEXTURE_SIZE)),shadowSize=atlas.near[2],iLM=shadowProjection(bounds,SUN,PLAYABLE_SHADOW_RECEIVERS),iFarLM=shadowProjection(bounds,SUN),is=g.createTexture(),sf=g.createFramebuffer();
 let nearPlanes=planes(iLM),farPlanes=planes(iFarLM),shadowNearTriangles=0,shadowFarTriangles=0,shadowNearDraws=0,shadowFarDraws=0;
 const uvRect=r=>[r[0]/atlas.width,r[1]/atlas.height,r[2]/atlas.width,r[3]/atlas.height],nearRect=uvRect(atlas.near),farRect=uvRect(atlas.far),thinRects=atlas.thin.flatMap(uvRect);''')
s=ch(s,'g.texStorage2D(g.TEXTURE_2D,1,g.DEPTH_COMPONENT24,shadowSize,shadowSize*5/4);','g.texStorage2D(g.TEXTURE_2D,1,g.DEPTH_COMPONENT24,atlas.width,atlas.height);')
a=s.index(' g.viewport(0,0,shadowSize,shadowSize);g.clear(g.DEPTH_BUFFER_BIT);');b=s.index(' g.disable(g.POLYGON_OFFSET_FILL);',a)
s=s[:a]+''' g.viewport(0,0,atlas.width,atlas.height);g.disable(g.SCISSOR_TEST);g.depthMask(true);g.clear(g.DEPTH_BUFFER_BIT);g.enable(g.DEPTH_TEST);g.disable(g.BLEND);g.enable(g.POLYGON_OFFSET_FILL);g.polygonOffset(1.4,2.);g.useProgram(depthProgram);g.uniform1f(zU('thinLevel'),-1.);
 // Caster row clipped against the receiver's *sun* volume, not camera distance.
 // Any triangle which could cast onto a near receiver has overlapping projected
 // XY and is retained even when its actual building is far from the route.
 const cast=(tile,lm,plane,rows,threshold,near)=>{
  g.viewport(...tile);g.uniformMatrix4fv(zU('vM'),false,lm);g.uniform1f(zU('thinLevel'),threshold);
  for(const b of rows){let r=b.rows.filter(x=>visible(x.box,plane,null));if(!r.length)continue;material(b.geom.mat,zU,true,false);let n=issue(b,r,false);shadowDraws++;if(near){shadowNearTriangles+=n;shadowNearDraws++;}else{shadowFarTriangles+=n;shadowFarDraws++;}}
 };
 const solid=batches.filter(b=>b.geom.mat.mode!=='BLEND'),thin=batches.filter(b=>b.geom.mat.mode==='BLEND'&&b.geom.mat.base[3]>.01);
 cast(atlas.near,iLM,nearPlanes,solid,-1,true);cast(atlas.far,iFarLM,farPlanes,solid,-1,false);
 for(let i=0;i<4&&thin.length;i++)cast(atlas.thin[i],iLM,nearPlanes,thin,(i+.5)*.25,true);
'''+s[b:]
a=s.index(' function bindShadow(p){');b=s.index('\n const hasBlend=',a)
s=s[:a]+''' function bindShadow(p){let l=shadowUniform.get(p);if(!l){l=['iShadow','iLM','iFarLM','iNearRect','iFarRect','iThinRects[0]','iTexel','iHasThin'].map(n=>g.getUniformLocation(p,n));shadowUniform.set(p,l);}
  bind(5,g.TEXTURE_2D,is);g.uniform1i(l[0],5);g.uniformMatrix4fv(l[1],false,iLM);g.uniformMatrix4fv(l[2],false,iFarLM);
  g.uniform4fv(l[3],nearRect);g.uniform4fv(l[4],farRect);g.uniform4fv(l[5],thinRects);g.uniform2f(l[6],1/atlas.near[2],1/atlas.far[2]);g.uniform1i(l[7],thin.length>0?1:0);}
'''+s[b:]
s=ch(s,'shadowDraws,shadowSize,','shadowDraws,shadowSize,shadowFarSize:atlas.far[2],shadowAtlas:[atlas.width,atlas.height],shadowNearTriangles,shadowFarTriangles,shadowNearDraws,shadowFarDraws,')
if '--check-only' in sys.argv:print('dual-cascade source compatibility PASS');sys.exit(0)
shutil.copy2(home/'cascade-shadow.mjs',d/'cascade-shadow.mjs');p.write_text(s)
print('Installed static near/far cascades and separate near opal depth layers; one sampler.')
