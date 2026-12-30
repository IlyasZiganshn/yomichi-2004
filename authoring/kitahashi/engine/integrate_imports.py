#!/usr/bin/env python3
"""Add the licensed glTF scene to an assembled Yomichi Aki public directory.
Keeps the native HDR/camera/physics untouched. Recompute SH from the build's
own environment maps. No graphics middleware, CDN, or network at runtime.
"""
import argparse, gzip, json, math, shutil, struct
from pathlib import Path
from legacy_shadow_cache import prepare as prepare_shadow

def convolve(folder):
    info=json.loads((folder/'probe.json').read_text())
    w,h=info['width'],info['height']
    raw=gzip.decompress((folder/'probe.bin.gz').read_bytes())
    if len(raw)!=len(info['positions'])*w*h*8: raise ValueError('probe data grid mismatch')
    # Real SH9, Cartesian axes are native world axes (Y up). yLatlong:
    # u = atan(z,x)/(2*pi)+.5, v = asin(y)/pi+.5.
    basis=[]
    for iy in range(h):
        lat=((iy+.5)/h-.5)*math.pi
        omega=(2*math.pi/w)*(math.sin(((iy+1)/h-.5)*math.pi)-math.sin((iy/h-.5)*math.pi))
        for ix in range(w):
            phi=((ix+.5)/w-.5)*2*math.pi
            x,y,z=math.cos(lat)*math.cos(phi),math.sin(lat),math.cos(lat)*math.sin(phi)
            b=(.28209479,.48860251*y,.48860251*z,.48860251*x,1.09254843*x*y,1.09254843*y*z,.31539157*(3*z*z-1),1.09254843*x*z,.54627422*(x*x-y*y))
            basis.append(tuple(q*omega*(1 if j==0 else 2/3 if j<4 else 1/4) for j,q in enumerate(b)))
    coeff=[]
    for i in range(len(info['positions'])):
        acc=[[0.,0.,0.] for _ in range(9)]
        for j,b in enumerate(basis):
            rgb=struct.unpack_from('<3e',raw,8*(i*w*h+j))
            for k,weight in enumerate(b):
                for c in range(3): acc[k][c]+=rgb[c]*weight
        coeff.append([round(v,6) for a in acc for v in a])
    # Cosine convolution divided by pi; multiplying sRGB-decoded albedo
    # yields diffuse outgoing radiance in the same units as the day pass.
    out={'version':1,'positions':info['positions'],'sh9':coeff}
    (folder/'imports'/'irradiance.json').write_text(json.dumps(out,separators=(',',':'))+'\n')

def replace(src,old,new):
    if src.count(old)!=1: raise ValueError(f'Expected one final-stage Aki hook ({src.count(old)}): {old[:100]}')
    return src.replace(old,new)

def main():
    a=argparse.ArgumentParser();a.add_argument('dist',type=Path);a.add_argument('--replace',action='store_true',help='reserved; idempotent install by default');a=a.parse_args()
    d=a.dist.resolve();base=Path(__file__).resolve().parent
    (d/'imports').mkdir(exist_ok=True)
    placements=d/'imports'/'placements.json'
    if not placements.exists(): raise ValueError('First populate imports/placements.json (refuse silent empty content)')
    doc=json.loads(placements.read_text()); ids={x['id'] for x in doc['models']}
    if not doc['instances'] or len(ids)!=len(doc['models']) or any(x['model'] not in ids for x in doc['instances']):raise ValueError('Empty or inconsistent placements')
    for m in doc['models']:
        dst=(placements.parent/m['url']).resolve()
        if not dst.is_relative_to(d) or not dst.is_file():raise ValueError('Missing local model or unsafe path: '+str(dst))
    ground,invalidated=prepare_shadow(d,doc); print('Invalidated',invalidated,'obsolete cached ground visibility samples')
    convolve(d)
    for name in ('imports-render.mjs','imports-gltf.mjs','town-field.mjs','gpu-surfaces.mjs'):
        shutil.copy2(base/name,d/name)
    path=d/'render.js'; s=path.read_text()
    if 'createImportsRenderer' not in s:
        s="import {createImportsRenderer, importedShadowGLSL} from './imports-render.mjs';\n"+s
        s=replace(s,'+planarGLSL+dynamicShadowGLSL+', '+planarGLSL+dynamicShadowGLSL+importedShadowGLSL+')
        s=replace(s,'return field.r*crossingVisibility(P,N);','return field.r*crossingVisibility(P,N)*importedVisibility(P,N);')
        s=replace(s,'return sum/9.*crossingVisibility(P,N);','return sum/9.*crossingVisibility(P,N)*importedVisibility(P,N);')
        s=replace(s,'let sfDirty=true,lastRepairShadow=0;',"""const imports=await createImportsRenderer(g,{program,probeGLSL,skyGLSL,roughGLSL,dynamicShadowGLSL,optics,dielectric,moving,SUN,WHITE,lm,sm:sh,sRes:Nres});
let sfDirty=true,lastRepairShadow=0;""")
        s=replace(s,"g.enable(g.DEPTH_TEST);g.bindVertexArray(va);g.useProgram(main);bindTex(14,", """g.enable(g.DEPTH_TEST);imports.draw(vM,vP,clip,false,passMirror);
g.bindVertexArray(va);g.useProgram(main);imports.bindShadow(main);bindTex(14,""")
        s=replace(s,'optics.meter(ct,dt);',"""imports.draw(mvp,P,[0,0,0,0],true,false);
optics.meter(ct,dt);""")
        s=replace(s,'crossing:moving.diagnostics(),','crossing:moving.diagnostics(),imports:imports.stats(),')
        path.write_text(s)
    # Always update invalidation route, even when rerunning a previously installed build.
    s=path.read_text().replace("bytes('imports/ground-receivers.bin.gz')","bytes('ground-sun.bin.gz')")
    path.write_text(replace(s,"bytes('ground-sun.bin.gz')","bytes('"+ground+"')"))
    print(f'Integrated {len(ids)} licensed source models, {len(doc["instances"])} placements. SHA-256 release manifest must be regenerated after modifications.')
if __name__=='__main__':main()
