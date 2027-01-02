#!/usr/bin/env python3
"""P0 dependency cook for the replacement renderer (not a playable release).
Audit actual GLB material dependencies for two texture profiles, preserve
global fields and exact hashes, make transfer costs content-addressed.
Never claim render/streaming readiness: HLOD, per-cell collision, fresh
lighting and hardware validation remain separate gates.
"""
from __future__ import annotations
import argparse, collections, gzip, hashlib, json, posixpath, re, struct
from pathlib import Path
from compile_world import require, safe_path, digest, canonical, glb_document, compile_catalog

def local_path(parent, uri):
    # All source URIs are same-origin packaged paths. Parent traversal within
    # the release is necessary for shared maps; traversal beyond it is not.
    require(isinstance(uri,str) and uri and not re.search(r'[:\\%#]',uri), 'Unsupported resource URI '+str(uri))
    p,sep,q=uri.partition('?')
    require(not sep or re.fullmatch(r'v=[A-Za-z0-9_.-]+',q), 'Unsupported query '+uri)
    require(not p.startswith('/') and p, 'Absolute path '+uri)
    n=posixpath.normpath(posixpath.join(posixpath.dirname(parent),p))
    return str(safe_path(n))

class Verified:
    def __init__(self,root,manifest):
        self.root=Path(root); self.files=manifest['files']; self.by_hash={}; self.seen=set()
    def bytes(self,path):
        require(path in self.files,'Unmanifested resource '+path); p=self.root/path
        data=p.read_bytes(); r=self.files[path]
        require(len(data)==r['bytes'] and digest(data)==r['sha256'],'Source bytes mismatch '+path)
        self.seen.add(path);self.by_hash.setdefault(r['sha256'],{'bytes':len(data),'paths':[]})
        if path not in self.by_hash[r['sha256']]['paths']:self.by_hash[r['sha256']]['paths'].append(path)
        return data
    def id(self,path):
        self.bytes(path);return self.files[path]['sha256']
    def document(self,path):return json.loads(self.bytes(path))

def decode(data):return gzip.decompress(data) if data.startswith(b'\x1f\x8b') else data

def page_record(record,pages,cap):
    levels=record['levels'];mode=record['mode'];require(mode in {'rgb','rgba','r','rg'} and levels,'Invalid compressed texture')
    first=next((i for i,(w,h,n) in enumerate(levels) if max(w,h)<=max(cap,record.get('baseEdge',0))),len(levels)-1)
    covered=[];base=set();full=set()
    for i,(w,h,n) in enumerate(levels):
        require(isinstance(w,int) and isinstance(h,int) and isinstance(n,int) and w>0 and h>0,'Invalid mip dimensions')
        require(n==((w+3)//4)*((h+3)//4)*(8 if mode in {'r','rgb'} else 16),'Invalid compressed byte size')
        if i:require((w,h)==(max(1,levels[i-1][0]//2),max(1,levels[i-1][1]//2)),'Discontinuous mip dimensions')
    require(levels[-1][:2]==[1,1],'Mip tail missing')
    segments=record.get('segments') or [[record['page'],record['offset'],0,len(levels)]]
    for pg,off,a,b in segments:
        require(all(isinstance(x,int) for x in (pg,off,a,b)) and 0<=pg<len(pages) and 0<=a<b<=len(levels) and off>=0,'Invalid texture segment')
        require(off+sum(x[2] for x in levels[a:b])<=pages[pg]['decodedBytes'],'Segment exceeds page')
        covered.extend(range(a,b));full.add(pg)
        if b>first:base.add(pg)
    require(sorted(covered)==list(range(len(levels))),'Missing/duplicate compressed mip')
    return base,full,sum(x[2] for x in levels[first:]),sum(x[2] for x in levels)

def refs(doc):
    """The existing loader constructs all declared materials, not just a
    visually selected primitive. Preserve that conservative closure."""
    for m in doc.get('materials',[]):
        p=m.get('pbrMetallicRoughness',{})
        for info,role in [(p.get('baseColorTexture'),'s'),(p.get('metallicRoughnessTexture'),'m'),(m.get('normalTexture'),'n'),(m.get('occlusionTexture'),'a'),(m.get('emissiveTexture'),'s')]:
            if info is not None:
                t=doc['textures'][info['index']]
                idx=t.get('extensions',{}).get('EXT_texture_webp',{}).get('source',t.get('source'))
                require(isinstance(idx,int) and 0<=idx<len(doc.get('images',[])),'Missing image dependency')
                yield info['index'],role,idx
        # Current scoped specular extension uses packed MR alpha; do not
        # silently allow an independent unsupported specular texture.
        spec=m.get('extensions',{}).get('KHR_materials_specular',{}).get('specularTexture')
        require(spec is None or spec.get('index')==p.get('metallicRoughnessTexture',{}).get('index'),'Unmapped specular texture')

GLOBAL_PATHS=[
 'world.json','scene.bin.gz','light.bin.gz','leaf-back.bin.gz','surface-field.bin.gz','native-static-solar.json',
 'imports/irradiance.json','imports/district-specular.bin.gz','imports/contact-atlas.json','imports/contact-atlas.bin.gz',
 'imports/ground-receivers.bin.gz','imports/mixed-ground-report.json','imports/glass-registry.json',
 'imports/visibility-index-r16.json.gz','imports/town-field-grid-r39.bin.gz','imports/placements.json',
 'imports/texture-pages/index.json','imports/texture-fallback/index.json','kosen-static-mask.json','opaque-rects.json',
 'walk-support-r22.bin','walk-support-r38-north.bin','fence-collision-r22.json','edge-layout.json','edge-scene-indexed.bin.gz',
 'edge-index-receipt.json','terrain-far.bin','terrain-far-day-sun.bin','sky-angular.bin.gz','sky-display.bin.gz',
 'sky-display.json','sky-radiance.json','lighting-profile.json','probe.bin.gz','probe.json','rough-ibl.bin.gz','dc-ggx.bin.gz','ground-sun.bin.gz',
 'materials/road/MATERIAL-SOURCES.json','materials/road/NATIVE-CONTRACT.json']

def compile_dependencies(root,cap=384):
    root=Path(root); manifest=json.loads((root/'manifest.sha256.json').read_bytes());v=Verified(root,manifest)
    placements=v.document('imports/placements.json');catalog=compile_catalog(root,manifest,placements)
    meta_path=local_path('imports/placements.json',placements['textureStorage']);meta=v.document(meta_path)
    fall_path=local_path('imports/placements.json',placements['textureFallback']['url']);fb=v.document(fall_path)
    require(digest((root/fall_path).read_bytes())==placements['textureFallback']['sha256'],'Fallback index hash mismatch')
    records=meta['records'];pages=meta['pages'];page_ids=[];page_decoded=[]
    for q in pages:
        p=local_path(meta_path,q['url']);raw=v.bytes(p);dec=decode(raw)
        require(len(raw)==q['transferBytes'] and len(dec)==q['decodedBytes'],'Texture page size mismatch')
        require(digest(raw)==q['sha256'],'Texture page digest mismatch')
        page_ids.append(digest(raw));page_decoded.append(len(dec))
    recs={k:page_record(row,pages,cap) for k,row in records.items()}
    # Groups are validated once, then each referenced image slice verified
    # against the GLB and index independently. No synthetic textures.
    groups={}
    def fallback(im,path):
        q=im.get('extras',{}).get('yomichiFallback');uri=im.get('uri')
        if not uri:
            require('bufferView' in im,'Unresolved embedded image')
            return None
        resolved=local_path(path,uri)
        if not q:
            h=v.id(resolved);r=im.get('extras',{}).get('yomichiRaster',{}).get('id')
            if '/r24-ground-maps/' in resolved or '/facade-model-maps/' in resolved:require(r==h,'Shared raster source digest mismatch')
            return h
        group=q['groupSha256'];require(group==Path(resolved).stem,'Fallback group filename mismatch')
        require(local_path(fall_path,q['groupURL'])==resolved,'Fallback path mismatch')
        if group not in groups:
            data=v.bytes(resolved);require(digest(data)==group and len(data)==q['groupBytes'],'Fallback group identity mismatch');groups[group]=data
        data=groups[group];off,n=q['offset'],q['bytes'];require(isinstance(off,int) and isinstance(n,int) and 0<=off<off+n<=len(data),'Fallback slice outside group')
        require(digest(data[off:off+n])==q['sha256'],'Fallback slice hash mismatch')
        # Older index is provenance, not an authority for new source images.
        indexed=fb['images'].get(q['sha256'])
        if indexed:require(all(indexed[k]==q[k] for k in ['bytes','groupSha256','groupBytes','offset','groupURL','mimeType']),'Fallback index disagrees with source image')
        return group
    models={}
    for mid,model in catalog['models'].items():
        path=model['path'];raw=v.bytes(path);doc=glb_document(decode(raw));geom=digest(raw)
        fallback_ids={geom};etc_ids={geom};detail=set();all_records=set();embedded=set();images={}
        for b in doc.get('buffers',[]):
            if b.get('uri'):
                rid=v.id(local_path(path,b['uri']));fallback_ids.add(rid);etc_ids.add(rid)
        for ti,role,idx in refs(doc):
            im=doc['images'][idx]
            if idx not in images:images[idx]=fallback(im,path)
            rid=images[idx]
            if rid is not None:fallback_ids.add(rid)
            else:embedded.add(idx)
            record=im.get('extras',{}).get('yomichiRaster',{}).get('refs',{}).get(str(ti),{}).get(role)
            if record:
                require(record in recs,'Missing texture record '+record)
                base,full,base_gpu,full_gpu=recs[record];etc_ids.update(page_ids[p]for p in base);detail.update(page_ids[p]for p in full-base);all_records.add(record)
            elif rid:etc_ids.add(rid)
        models[mid]={'geometry':geom,'fallback':sorted(fallback_ids),'etcBase':sorted(etc_ids),'etcDetail':sorted(detail-etc_ids),'etcRecords':sorted(all_records),'embeddedImages':len(embedded)}
    require(all(p in manifest['files'] for p in GLOBAL_PATHS),'Missing declared global dependency');global_paths=list(GLOBAL_PATHS)
    # Include the actual packed legacy-native map families and known edge/road
    # fields, globally, until a correct per-cell replacement is available.
    global_paths+=sorted(p for p in manifest['files'] if p.startswith(('maps/','edge-materials/','materials/road/','rolling/','imports/facade-surfaces/')) and not p.startswith('evening/'))
    global_ids=sorted({v.id(p) for p in global_paths})
    def union(mids,profile):
        return set(global_ids)|{h for m in mids for h in models[m][profile]}
    def total(hashes):return sum(v.by_hash[h]['bytes'] for h in hashes)
    cells={}
    for cell,q in catalog['cells'].items():
        mids=set(q['models'])|set(catalog['globalModels'])
        cells[cell]={'models':sorted(mids),'fallbackBytes':total(union(mids,'fallback')),'etcBaseBytes':total(union(mids,'etcBase'))}
    allm=set(models);used_records={k for m in models.values()for k in m['etcRecords']}
    report={'models':len(models),'cells':len(cells),'verifiedSourcePaths':len(v.seen),'uniqueVerifiedResources':len(v.by_hash),
        'compressedTextureRecordsUsed':len(used_records),'compressedPageCount':len(pages),'fallbackGroupsUsed':len(groups),
        'globalBytes':total(global_ids),'allFallbackBytes':total(union(allm,'fallback')),'allETCBaseBytes':total(union(allm,'etcBase')),
        'allETCBaseGPUTextureBytes':sum(recs[k][2] for k in used_records),'allETCFullGPUTextureBytes':sum(recs[k][3] for k in used_records)}
    return {'schema':'yomichi/material-dependency-catalog/1','scope':'day exact imported geometry and texture dependencies; global legacy resource estimates',
        'sourceManifestSHA256':digest((root/'manifest.sha256.json').read_bytes()),'sourceCatalogDigest':catalog['catalogDigestInputs'],'streamingReady':False,
        'blockedGates':['hardware shader compilation','fresh source lighting field','native cell/light identity binding','cell collision and shadow closure','HLOD and world visibility','actual playable renderer'],
        'cap':cap,'models':models,'cells':cells,'globalResources':global_ids,'resources':{k:{**x,'paths':sorted(x['paths'])}for k,x in v.by_hash.items()},
        'report':report}

def main():
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--cap',type=int,default=384);a=p.parse_args()
    require(64<=a.cap<=2048,'Invalid base texture cap')
    d=compile_dependencies(a.root,a.cap);a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_bytes(canonical(d)+b'\n');print(json.dumps(d['report'],indent=2))
if __name__=='__main__':main()
