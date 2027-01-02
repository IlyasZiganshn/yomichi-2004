#!/usr/bin/env python3
"""Partition existing native Yomichi geometry without changing a single source vertex.

Each packet owns whole triangles (centroid assignment), stores original IDs, and
has the *actual padded bounds*; callers must cull using bounds, not the cell key.
No triangles are deleted, no LOD, no streaming of lighting fields yet.
"""
from __future__ import annotations
import argparse, gzip, json, math, struct, hashlib
from pathlib import Path
import numpy as np
from compile_world import require, canonical, digest

STRIDE=28; TRI_BYTES=84; MAGIC=b'YMC1'; HEADER=struct.Struct('<4sIiiI')

def read_source(root):
    manifest=json.loads((root/'manifest.sha256.json').read_text())
    def verified(name):
        raw=(root/name).read_bytes();rec=manifest['files'][name]
        require(len(raw)==rec['bytes'] and digest(raw)==rec['sha256'],'Manifest mismatch '+name);return raw
    world=json.loads(verified('world.json'));raw=gzip.decompress(verified('scene.bin.gz'))
    require(len(raw)==world['vertexBytes']==world['tris']*TRI_BYTES and world['stride']==STRIDE,'Unexpected native scene ABI')
    require(world['tris']>0,'Empty native scene')
    return world,raw

def cook_native(raw,cell_size,output):
    require(4<=cell_size<=128 and math.isfinite(cell_size) and len(raw)>0 and len(raw)%TRI_BYTES==0,'Invalid native geometry/size')
    count=len(raw)//TRI_BYTES
    require(count<=0xffffffff,'Triangle identity overflow')
    vertices=np.frombuffer(raw,dtype=np.uint8).reshape(count,TRI_BYTES)
    positions=np.ndarray((count,3,3),dtype='<f4',buffer=raw,strides=(TRI_BYTES,STRIDE,4)).astype('float64')
    require(np.isfinite(positions).all(),'Non-finite native vertex')
    center=positions.mean(axis=1);grid=np.floor(center[:,[0,2]]/cell_size).astype(np.int64)
    require(((grid>=-2**31)&(grid<2**31)).all(),'Cell coordinate overflow')
    ids=np.arange(count,dtype=np.uint32);order=np.lexsort((ids,grid[:,1],grid[:,0]))
    ordered=grid[order];split=np.r_[0,np.where(np.any(ordered[1:]!=ordered[:-1],axis=1))[0]+1,count]
    output.mkdir(parents=True,exist_ok=True); cells={}
    for start,end in zip(split[:-1],split[1:]):
        group=order[start:end];x,z=map(int,ordered[start]);name=f'native-{x}_{z}.cell'
        tri_ids=group.astype('<u4');body=HEADER.pack(MAGIC,1,x,z,len(group))+tri_ids.tobytes()+vertices[group].tobytes()
        (output/name).write_bytes(body)
        points=positions[group];lo=(points.min(axis=(0,1))-.08).tolist();hi=(points.max(axis=(0,1))+.08).tolist()
        cells[f'{x}:{z}']={'path':name,'triangleCount':len(group),'sha256':digest(body),'bytes':len(body),'bounds':[lo,hi]}
    catalog={'schema':'yomichi/native-cells/1','cellSizeM':cell_size,'sourceGeometrySHA256':digest(raw),'triangleCount':count,'vertexStrideBytes':STRIDE,'packetEncoding':'YMC1 header, LE uint32 original triangle IDs, intact 84-byte triangles','cells':cells,'streamingReady':False}
    (output/'native-catalog.json').write_bytes(canonical(catalog)+b'\n')
    return catalog

def verify_native(raw,catalog,output):
    n=len(raw)//TRI_BYTES
    require(catalog['sourceGeometrySHA256']==digest(raw) and catalog['triangleCount']==n,'Wrong original geometry')
    original=np.frombuffer(raw,dtype=np.uint8).reshape(n,TRI_BYTES);seen=np.zeros(n,dtype=bool)
    for key,row in catalog['cells'].items():
        packed=(output/row['path']).read_bytes();require(len(packed)==row['bytes'] and digest(packed)==row['sha256'],'Packet digest failure '+key)
        tag,version,x,z,t=HEADER.unpack_from(packed);require(tag==MAGIC and version==1 and key==f'{x}:{z}' and t==row['triangleCount'] and len(packed)==HEADER.size+t*(4+TRI_BYTES),'Packet header failure '+key)
        ids=np.frombuffer(packed,dtype='<u4',count=t,offset=HEADER.size)
        require(np.all(ids<n) and len(np.unique(ids))==t and not np.any(seen[ids]),'Duplicate or invalid canonical triangle identity '+key)
        seen[ids]=True;actual=np.frombuffer(packed,dtype=np.uint8,offset=HEADER.size+t*4).reshape(t,TRI_BYTES)
        require(np.array_equal(actual,original[ids]),'Changed canonical vertex bytes '+key)
        positions=np.ndarray((t,3,3),dtype='<f4',buffer=packed,offset=HEADER.size+t*4,strides=(TRI_BYTES,STRIDE,4))
        lo,hi=row['bounds'];require(np.all(positions>=np.array(lo)) and np.all(positions<=np.array(hi)),'Non-conservative bounds '+key)
    require(seen.all(),'Lost canonical triangles')
    return {'triangleCount':n,'cells':len(catalog['cells']),'packetBytes':sum(row['bytes'] for row in catalog['cells'].values()),'originalBytes':len(raw),'sourceGeometrySHA256':digest(raw),'exactTriangleIdentity':True}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--cell-size',default=24,type=float);a=p.parse_args()
    _,raw=read_source(a.root);catalog=cook_native(raw,a.cell_size,a.out);print(json.dumps(verify_native(raw,catalog,a.out),indent=2))
if __name__=='__main__':main()
