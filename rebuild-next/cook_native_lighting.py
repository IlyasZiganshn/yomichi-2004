#!/usr/bin/env python3
"""Lossless historical native light/receiver audit, never a fresh physical bake.

Each YLF1 packet uses YMC1's exact canonical triangle IDs and geometry hash.
It carries RGB E/pi + visibility float32, back RGBA16F, and exact RGBA16F
receiver tile bytes. Preserve original half/f32 bytes: no truncation, no
clamping, no new irradiance claims. The input mixed-scene fields of the
pinned R64b draft are stale; a renderer MUST reject these audit packets.

Fresh lighting will use a separately sealed bake receipt with the complete
geometry/material/sky input lock. A CLI flag cannot promote historical data.
"""
from __future__ import annotations
import argparse,gzip,json,struct
from pathlib import Path
import numpy as np
from compile_world import require,digest,canonical
from compile_native import read_source,cook_native,verify_native,HEADER as GEO_HEADER,MAGIC as GEO_MAGIC

HEADER=struct.Struct('<4sIiiII');CHART=struct.Struct('<IIII')
MAGIC=b'YLF1'; VERSION=1
SURFACE=struct.Struct('<4s4I'); RECT=struct.Struct('<4I')
FIELDS=('light.bin.gz','leaf-back.bin.gz','surface-field.bin.gz')

def source_file(root, manifest, mode, name):
    path=('' if mode=='day' else mode+'/')+name
    rec=manifest['files'].get(path);require(isinstance(rec,dict),'Missing manifest entry '+path)
    data=(root/path).read_bytes();require(len(data)==rec['bytes'] and digest(data)==rec['sha256'],'Source mismatch '+path)
    raw=gzip.decompress(data) if name.endswith('.gz') else data
    return raw,{'path':path,'packedSHA256':digest(data),'decodedSHA256':digest(raw),'packedBytes':len(data),'decodedBytes':len(raw)}

def fields(root,manifest,mode,geometry):
    data={};meta={}
    for name in ('world.json','scene.bin.gz','lighting-profile.json',*FIELDS):
        data[name],meta[name]=source_file(root,manifest,mode,name)
    world=json.loads(data['world.json']);profile=json.loads(data['lighting-profile.json'])
    require(data['scene.bin.gz']==geometry and profile['kind']==mode,'Wrong geometry or profile '+mode)
    n=world['tris'];require(len(geometry)==84*n and len(data[FIELDS[0]])==16*n and len(data[FIELDS[1]])==8*n,'Field size mismatch')
    front=np.frombuffer(data[FIELDS[0]],'<f4').reshape(n,4);back=np.frombuffer(data[FIELDS[1]],'<f2').reshape(n,4)
    require(np.isfinite(front).all() and np.isfinite(back).all() and (front>=0).all() and (back>=0).all() and (front[:,3]<=1).all() and (back[:,3]<=1).all(),'Invalid native face field')
    direct=None
    if mode=='day':
        raw,meta['native-static-solar.json']=source_file(root,manifest,mode,'native-static-solar.json');direct=json.loads(raw)
        require(direct['kind']==mode and direct['sourceGeometryDisplaySHA']==world['sourceSha'] and direct['staticSceneUncompressedSHA256']==digest(geometry) and direct['receiverFieldUncompressedSHA256']==digest(data[FIELDS[2]]) and direct['receiverFieldSHA256']==meta[FIELDS[2]]['packedSHA256'],'Direct solar proof mismatch')
    charts,audit=parse_surface(data[FIELDS[2]],n,direct)
    return data,meta,charts,audit

def parse_surface(raw,n,direct=None):
    require(len(raw)>=SURFACE.size,'Truncated surface header')
    tag,count,k,w,h=SURFACE.unpack_from(raw);offset=SURFACE.size+k*RECT.size
    require(tag==b'YFS3' and count==n and 0<k<=n and 0<w<=16384 and 0<h<=16384 and len(raw)==offset+w*h*8,'Unexpected surface atlas ABI')
    # uint8 reshape retains exact original half-float patterns including -0.
    pixels=np.frombuffer(raw,np.uint8,offset=offset).reshape(h,w,8)
    floats=np.frombuffer(raw,'<f2',offset=offset).reshape(h,w,4)
    require(np.isfinite(floats).all(),'Nonfinite historical atlas')
    used=np.zeros((h,w),dtype=bool)
    direct_rows={r['id']:r for r in direct['charts']} if direct else {}
    if direct:require(len(direct_rows)==len(direct['charts']) and direct['version']==2,'Invalid direct receiver chart proof')
    charts={};outside=0;within=0;edge_neg=0;edge_count=0;tile_count=0
    def tile(x,y,s):
        require(isinstance(s,int) and s>=2 and x>=0 and y>=0 and x+s<=w and y+s<=h,'Receiver rectangle overflow')
        require(not used[y:y+s,x:x+s].any(),'Receiver rectangle overlap')
        used[y:y+s,x:x+s]=True
        return pixels[y:y+s,x:x+s].tobytes(),floats[y:y+s,x:x+s]
    for i in range(k):
        tid,x,y,s=RECT.unpack_from(raw,SURFACE.size+i*RECT.size)
        require(tid<n and tid not in charts and 2<=s<=128,'Invalid receiver triangle ID or size')
        payload,q=tile(x,y,s);q=q.astype(np.float32)
        jj,ii=np.indices((s,s));mask=ii+jj<s
        within+=int(np.count_nonzero(np.any(q[mask,:3]<0,axis=-1)))
        outside+=int(np.count_nonzero(np.any(q[~mask,:3]<0,axis=-1)))
        # At the hypotenuse midpoint, GL_LINEAR samples one extrapolation texel
        # outside x+y<=1. Audit it without claiming all subpixel values.
        ix=np.arange(s-1);iy=s-2-ix
        edge=(q[iy,ix,:3]+q[iy,ix+1,:3]+q[iy+1,ix,:3]+q[iy+1,ix+1,:3])*.25
        edge_neg+=int(np.count_nonzero(np.any(edge<0,axis=-1)));edge_count+=len(edge)
        solar=b'';ss=0
        if tid in direct_rows:
            d=direct_rows.pop(tid);require((d['x'],d['y'],d['size'])==(x,y,s),'Direct chart not attached to exact diffuse chart')
            ss=d['solarSize'];solar,sq=tile(d['solarX'],d['solarY'],ss)
            require((sq[:,:,3]>=0).all() and (sq[:,:,3]<=1).all(),'Invalid finite solar coverage')
        charts[tid]=(s,ss,payload,solar);tile_count+=s*s+ss*ss
    require(not direct_rows,'Direct proof references missing receiver IDs')
    return charts,{'charts':k,'directCharts':sum(1 for x in charts.values()if x[1]),'pixelCount':tile_count,
                   'negativeInsideReceiverCentres':within,'negativeExtrapolationTexelsOutsideTriangle':outside,
                   'negativeHypotenuseMidpoints':edge_neg,'hypotenuseMidpointsChecked':edge_count}

def geometry_ids(path, row, key):
    b=path.read_bytes();require(len(b)==row['bytes'] and digest(b)==row['sha256'],'Geometry packet identity mismatch')
    tag,ver,x,z,n=GEO_HEADER.unpack_from(b);require(tag==GEO_MAGIC and ver==1 and f'{x}:{z}'==key and n==row['triangleCount'] and len(b)==GEO_HEADER.size+88*n,'Geometry packet ABI mismatch')
    return x,z,np.frombuffer(b,'<u4',offset=GEO_HEADER.size,count=n)

def cook_mode(root,manifest,mode,geom_dir,geo,geometry,out):
    data,meta,charts,audit=fields(root,manifest,mode,geometry)
    out.mkdir(parents=True,exist_ok=True);front=np.frombuffer(data[FIELDS[0]],np.uint8).reshape(-1,16);back=np.frombuffer(data[FIELDS[1]],np.uint8).reshape(-1,8)
    n=geo['triangleCount'];seen=np.zeros(n,dtype=bool);seen_charts=set();cells={}
    for key,row in geo['cells'].items():
        x,z,ids=geometry_ids(geom_dir/row['path'],row,key)
        require(np.all(ids<n) and len(np.unique(ids))==len(ids) and not seen[ids].any(),'Invalid geometry ID membership')
        seen[ids]=True;ordered=[int(t) for t in ids if int(t) in charts]
        parts=[HEADER.pack(MAGIC,VERSION,x,z,len(ids),len(ordered)),ids.tobytes(),front[ids].tobytes(),back[ids].tobytes()]
        for t in ordered:
            s,ss,q,sq=charts[t];parts.extend((CHART.pack(t,s,ss,len(q)+len(sq)),q,sq));seen_charts.add(t)
        body=b''.join(parts);name=f'native-light-{x}_{z}.cell';(out/name).write_bytes(body)
        cells[key]={'path':name,'bytes':len(body),'sha256':digest(body),'geometryPacketSHA256':row['sha256'],'triangles':len(ids),'charts':len(ordered)}
    require(seen.all() and seen_charts==set(charts),'Lost triangle or receiver')
    result={'schema':'yomichi/historical-native-light-cells/1','mode':mode,'runtimeAllowed':False,
        'classification':'HISTORICAL_SOURCE_AUDIT_ONLY_NOT_FRESH_BAKE','sourceManifestSHA256':digest((root/'manifest.sha256.json').read_bytes()),
        'nativeGeometrySHA256':digest(geometry),'sourceFiles':meta,'cellSizeM':geo['cellSizeM'],'triangleCount':n,'atlasAudit':audit,'cells':cells,
        'units':'historical E/pi RGBA32F + E/pi RGBA16F leaf back and surface charts; unmodified bytes, not new scene-linear irradiance ABI'}
    (out/'light-catalog.json').write_bytes(canonical(result)+b'\n')
    verify_mode(result,geo,geom_dir,out,data,charts)
    return result

def verify_mode(catalog,geo,geom_dir,out,data,charts):
    require(catalog['runtimeAllowed'] is False and catalog['nativeGeometrySHA256']==geo['sourceGeometrySHA256'],'Wrong historical scope')
    f=np.frombuffer(data[FIELDS[0]],np.uint8).reshape(-1,16);b=np.frombuffer(data[FIELDS[1]],np.uint8).reshape(-1,8)
    seen=np.zeros(geo['triangleCount'],dtype=bool);seen_charts=set()
    require(set(catalog['cells'])==set(geo['cells']),'Lost cell')
    for key,row in catalog['cells'].items():
        p=(out/row['path']).read_bytes();require(digest(p)==row['sha256'] and len(p)==row['bytes'],'Light packet content mismatch')
        require(row['geometryPacketSHA256']==geo['cells'][key]['sha256'],'Light packet bound to different geometry')
        gx,gz,ids=geometry_ids(geom_dir/geo['cells'][key]['path'],geo['cells'][key],key)
        tag,ver,x,z,n,k=HEADER.unpack_from(p);require(tag==MAGIC and ver==VERSION and (x,z)==(gx,gz) and n==len(ids)==row['triangles'] and k==row['charts'],'Light packet header mismatch')
        off=HEADER.size;ids2=np.frombuffer(p,'<u4',count=n,offset=off);off+=4*n
        require(np.array_equal(ids,ids2) and not seen[ids].any(),'Light rows no longer match geometry order');seen[ids]=True
        require(p[off:off+16*n]==f[ids].tobytes(),'Front source bytes changed');off+=16*n
        require(p[off:off+8*n]==b[ids].tobytes(),'Back source bytes changed');off+=8*n
        allowed=set(int(t) for t in ids)
        for j in range(k):
            t,s,ss,size=CHART.unpack_from(p,off);off+=CHART.size
            require(t in allowed and t not in seen_charts and t in charts,'Wrong or duplicate receiver triangle')
            os,oss,q,sq=charts[t];require((s,ss)==(os,oss) and size==len(q)+len(sq) and p[off:off+size]==q+sq,'Changed source receiver bytes')
            off+=size;seen_charts.add(t)
        require(off==len(p),'Trailing or missing receiver bytes')
    require(seen.all() and seen_charts==set(charts),'Missing triangle or receiver in reconstructed fields')
    return True

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('root',type=Path);a.add_argument('--out',type=Path,required=True);a.add_argument('--cell-size',type=float,default=24);p=a.parse_args()
    manifest=json.loads((p.root/'manifest.sha256.json').read_bytes())
    _,raw=read_source(p.root);geom=p.out/'geometry';geo=cook_native(raw,p.cell_size,geom);verify_native(raw,geo,geom)
    report={}
    for mode in ['day','evening','night']:
        q=cook_mode(p.root,manifest,mode,geom,geo,raw,p.out/mode)
        report[mode]={'triangles':q['triangleCount'],'cells':len(q['cells']),'packetBytes':sum(x['bytes'] for x in q['cells'].values()),'atlasAudit':q['atlasAudit'],'exactOriginalRowsAndReceiverTiles':True,'runtimeAllowed':False}
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
