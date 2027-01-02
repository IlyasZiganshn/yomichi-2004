#!/usr/bin/env python3
"""Verified offline spatial/resource catalog for the next Yomichi renderer.

This is a new, independent format. It doesn't modify R64b fields or claim
that a model-only catalog is a fully renderable cell (lighting, material
pages, collision, shadow casters and HLOD must also be cooked).
"""
from __future__ import annotations
import argparse, collections, gzip, hashlib, itertools, json, math, re, struct
from pathlib import Path, PurePosixPath


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data): return hashlib.sha256(data).hexdigest()
def canonical(value): return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode()
def sha(value): return isinstance(value, str) and len(value) == 64 and all(c in '0123456789abcdef' for c in value)
def vec(value, n): return isinstance(value, list) and len(value) == n and all(isinstance(x, (int, float)) and math.isfinite(x) for x in value)
def safe_path(value):
    require(isinstance(value, str) and value and '\\' not in value and ':' not in value and '?' not in value and '#' not in value and '%' not in value, f'Unsafe URL: {value}')
    p = PurePosixPath(value)
    require(not p.is_absolute() and '..' not in p.parts and str(p) == value, f'Unsafe path: {value}')
    return p

IDENTITY = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]

def mul(a, b): return [sum(a[k*4+r]*b[c*4+k] for k in range(4)) for c in range(4) for r in range(4)]

def trs(t, q, s):
    require(vec(t, 3) and vec(q, 4) and vec(s, 3) and all(abs(x) > 1e-12 for x in s), 'Invalid TRS')
    require(abs(sum(x*x for x in q)-1) < 1e-4, 'Non-unit quaternion')
    x,y,z,w=q
    m=[1-2*(y*y+z*z),2*(x*y+z*w),2*(x*z-y*w),0,
       2*(x*y-z*w),1-2*(x*x+z*z),2*(y*z+x*w),0,
       2*(x*z+y*w),2*(y*z-x*w),1-2*(x*x+y*y),0,*t,1]
    return [v*s[i//4] if i<12 else v for i,v in enumerate(m)]

def matrix(node, placement=False):
    if 'matrix' in node:
        m=node['matrix']; require(vec(m,16) and all(abs(m[i])<1e-7 for i in (3,7,11)) and abs(m[15]-1)<1e-7,'Invalid affine matrix'); return m
    t=node.get('position' if placement else 'translation',[0,0,0]); s=node.get('scale',[1,1,1]);
    if isinstance(s,(int,float)): s=[s]*3
    if placement:
        y=node.get('yaw',0); q=node.get('quaternion',[0,math.sin(y/2),0,math.cos(y/2)])
    else: q=node.get('rotation',[0,0,0,1])
    return trs(t,q,s)

def transform(m, v): return [sum(m[k*4+i]*v[k] for k in range(3))+m[12+i] for i in range(3)]
def union(boxes):
    require(bool(boxes),'Empty bounds')
    return [[min(b[0][i] for b in boxes) for i in range(3)], [max(b[1][i] for b in boxes) for i in range(3)]]
def transform_bounds(b, m):
    corners=[transform(m,p) for p in itertools.product(*zip(*b))]
    return [[min(p[i] for p in corners) for i in range(3)], [max(p[i] for p in corners) for i in range(3)]]

def glb_document(data):
    require(len(data)>=20 and struct.unpack_from('<III',data)==(0x46546c67,2,len(data)),'Invalid GLB header')
    offset=12; doc=None
    while offset<len(data):
        require(offset+8<=len(data),'Truncated GLB chunk header'); size,tag=struct.unpack_from('<II',data,offset);offset+=8
        require(size%4==0 and offset+size<=len(data),'Invalid GLB chunk extent')
        if tag==0x4e4f534a:
            require(doc is None,'Duplicate GLB JSON'); doc=json.loads(data[offset:offset+size].rstrip(b'\0 '))
        offset+=size
    require(isinstance(doc,dict) and doc.get('asset',{}).get('version')=='2.0','Invalid glTF version')
    return doc

NORMAL={5120:127,5121:255,5122:32767,5123:65535,5125:4294967295}
def primitive_bounds(doc, p):
    require(not p.get('targets'),'Morph targets require conservative animated bounds')
    a=doc['accessors'][p['attributes']['POSITION']]; lo,hi=a.get('min'),a.get('max')
    require(a['type']=='VEC3' and vec(lo,3) and vec(hi,3) and all(x<=y for x,y in zip(lo,hi)), 'Missing/invalid POSITION bounds')
    if a.get('normalized'):
        scale=NORMAL.get(a['componentType']);require(scale is not None,'Unsupported normalized POSITION')
        lo,hi=[[max(-1,x/scale) for x in b] for b in (lo,hi)]
    return [lo,hi]

def model_geometry(doc):
    """Conservative primitive AABBs, transformed using exact scene hierarchy."""
    require(not doc.get('animations'),'Animated GLB must have a separate swept-bounds contract')
    parts=[]; dynamic=False; triangles=0
    def walk(i, parent, stack):
        nonlocal dynamic,triangles
        require(i not in stack,'Cyclic node hierarchy'); n=doc['nodes'][i]; m=mul(parent,matrix(n))
        require('skin' not in n,'Skinned GLB requires swept bounds')
        if 'mesh' in n:
            for p in doc['meshes'][n['mesh']]['primitives']:
                mat=doc.get('materials',[])[p['material']] if 'material' in p else {}
                if 'physical rotary grip' in mat.get('name',''): dynamic=True
                parts.append((primitive_bounds(doc,p),m))
                count=doc['accessors'][p.get('indices',p['attributes']['POSITION'])]['count'];mode=p.get('mode',4)
                require(isinstance(count,int) and count>=3 and mode in (4,5,6) and (mode!=4 or count%3==0),'Unsupported primitive topology')
                triangles+=count//3 if mode==4 else count-2
        for child in n.get('children',[]): walk(child,m,stack|{i})
    s=doc['scenes'][doc.get('scene',0)]
    for root in s.get('nodes',[]): walk(root,IDENTITY,set())
    require(parts,'GLB scene has no geometry')
    return parts,dynamic,triangles

def cell_keys(bounds, size, max_cells=256):
    x0,z0=math.floor(bounds[0][0]/size),math.floor(bounds[0][2]/size)
    x1,z1=math.floor(bounds[1][0]/size),math.floor(bounds[1][2]/size)
    if (x1-x0+1)*(z1-z0+1)>max_cells: return None
    return [f'{x}:{z}' for x in range(x0,x1+1) for z in range(z0,z1+1)]

def compile_catalog(root, manifest, placements, cell_size=24, metadata_only=False):
    require(isinstance(cell_size,(int,float)) and math.isfinite(cell_size) and 4<=cell_size<=128,'Cell size outside supported range')
    files=manifest['files']; groups={}; logical_bytes=0
    for path,row in sorted(files.items()):
        safe_path(path); h,b=row['sha256'],row['bytes'];require(sha(h) and isinstance(b,int) and b>=0,'Invalid manifest record: '+path)
        group=groups.setdefault(h,{'bytes':b,'paths':[]});require(group['bytes']==b,'Manifest digest/size collision');group['paths'].append(path);logical_bytes+=b
    models={}; geoms={}
    for row in placements['models']:
        mid=row['id']; require(isinstance(mid,str) and mid and mid not in models,'Duplicate/invalid model ID: '+str(mid))
        name,sep,query=row['url'].partition('?'); require(not sep or re.fullmatch(r'v=[A-Za-z0-9_.-]+',query), 'Unsupported model URL query: '+row['url']); path=str(PurePosixPath('imports')/safe_path(name)); require(path in files,'Unmanifested GLB: '+path)
        meta=files[path]; require(sha(row['sourceSha256']) and meta['bytes']==row['transferBytes'],'Model transfer metadata mismatch: '+mid)
        decoded=row['decodedBytes'];require(isinstance(decoded,int) and decoded>0,'Invalid decoded size: '+mid)
        out={'path':path,'legacyURL':row['url'],'transportSha256':meta['sha256'],'sourceSha256':row['sourceSha256'],'transferBytes':meta['bytes'],'decodedBytes':decoded}
        if not metadata_only:
            packed=(root/path).read_bytes();require(len(packed)==meta['bytes'] and digest(packed)==meta['sha256'],'Transport digest mismatch: '+mid)
            raw=gzip.decompress(packed) if packed.startswith(b'\x1f\x8b') else packed
            require(len(raw)==decoded and digest(raw)==row['sourceSha256'],'Decoded source mismatch: '+mid)
            geoms[mid],dynamic,triangles=model_geometry(glb_document(raw));out['dynamic']=dynamic;out['triangles']=triangles
            out['boundsModel']=union([transform_bounds(b,m) for b,m in geoms[mid]])
        models[mid]=out
    cells=collections.defaultdict(list); instances=[]; global_ids=[]; duplicate_ids=collections.Counter(); by_id={}
    for idx,row in enumerate(placements['instances']):
        mid=row['model']; require(mid in models,'Unknown model: '+mid); require(vec(row['position'],3),'Missing position: '+mid)
        base=digest(canonical(row)); occurrence=duplicate_ids[base];duplicate_ids[base]+=1
        ident=f'{base}:{occurrence}'  # retains original legacy ordinal independently
        box=None;keys=None
        if not metadata_only:
            placement=matrix(row,True);box=union([transform_bounds(b,mul(placement,m)) for b,m in geoms[mid]])
            # Float32 GPU transforms, foliage motion and coordinate-boundary guard.
            box=[[x-.08 for x in box[0]],[x+.08 for x in box[1]]]
            if not models[mid]['dynamic']: keys=cell_keys(box,cell_size)
        inst={'id':ident,'legacyInstanceIndex':idx,'model':mid,'position':row['position'],'bounds':box,'cells':keys}
        instances.append(inst);by_id[ident]=inst
        if keys is None: global_ids.append(ident)
        else:
            for k in keys: cells[k].append(ident)
    global_models=sorted({by_id[i]['model'] for i in global_ids})
    cell_rows={}
    for k, ids in sorted(cells.items()):
        mids=sorted({by_id[i]['model'] for i in ids}); cell_rows[k]={'instances':ids,'models':mids}
    unique_bytes=sum(g['bytes'] for g in groups.values())
    report={'manifestFiles':len(files),'uniqueTransportObjects':len(groups),'manifestBytes':logical_bytes,'uniqueTransportBytes':unique_bytes,'duplicateAliasBytes':logical_bytes-unique_bytes,'models':len(models),'instances':len(instances),'modelTransferBytes':sum(m['transferBytes'] for m in models.values()),'modelDecodedBytes':sum(m['decodedBytes'] for m in models.values()),'cellCount':len(cells),'globalInstances':len(global_ids),'importedTriangleInstances':None if metadata_only else sum(models[i['model']]['triangles'] for i in instances)}
    return {'schema':'yomichi/world-catalog/1','scope':'verified-static-imported-models-only' if not metadata_only else 'metadata-audit-only','streamingReady':False,'catalogDigestInputs':digest(canonical([manifest,placements,cell_size])), 'cellSizeM':cell_size,'models':models,'instances':instances,'cells':cell_rows,'globalInstances':global_ids,'globalModels':global_models,'resources':groups,'report':report}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--manifest',type=Path);p.add_argument('--placements',type=Path);p.add_argument('--cell-size',type=float,default=24);p.add_argument('--metadata-only',action='store_true');p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    manifest=json.loads((a.manifest or a.root/'manifest.sha256.json').read_text());placements=json.loads((a.placements or a.root/'imports/placements.json').read_text())
    catalog=compile_catalog(a.root,manifest,placements,a.cell_size,a.metadata_only);a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_bytes(canonical(catalog)+b'\n'); print(json.dumps(catalog['report'],indent=2))
if __name__=='__main__': main()
