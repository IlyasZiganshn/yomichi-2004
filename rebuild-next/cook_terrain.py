#!/usr/bin/env python3
"""Exact indexed cell cook of the two oversized static terrain source GLBs.

The output is a new renderer ABI, not a rendering or HLOD acceptance.
Partition by triangle centroid, retain the primitive/material IDs, original
triangle ordinals and source vertex indices. All original P/N/UV/T attributes
and triangle winding survive byte-for-byte. Cull by the verified geometric
bounds, never by the centroid cell alone. The dynamic capsule machine is
deliberately not split, and cannot receive baked terrain data.
"""
from __future__ import annotations
import argparse,collections,gzip,json,math,struct
from pathlib import Path,PurePosixPath
import numpy as np
from compile_world import require,digest,canonical,glb_document,matrix,IDENTITY,safe_path

MODEL_IDS=('r23-dem-transport-near','r24-native-soil-replacement')
ATTRS=(('POSITION',3),('NORMAL',3),('TEXCOORD_0',2),('TANGENT',4))
HEADER=struct.Struct('<4sIiiI'); GROUP=struct.Struct('<IIII')
MAGIC=b'YGT1'; VERSION=1; STRIDE=48

def accessor(doc,blob,idx,ctype,dim):
    a=doc['accessors'][idx];require(a['componentType']==ctype and a['type']==dim and not a.get('normalized') and 'sparse' not in a,'Unsupported exact terrain accessor')
    v=doc['bufferViews'][a['bufferView']];require(v['buffer']==0 and 'extensions' not in v,'Unmapped buffer view')
    size={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[dim]*4;start=v.get('byteOffset',0)+a.get('byteOffset',0);stride=v.get('byteStride',size);n=a['count']
    require(isinstance(n,int) and n>0 and stride>=size and start>=0 and start+(n-1)*stride+size<=v.get('byteOffset',0)+v['byteLength']<=len(blob),'Invalid terrain accessor extent')
    return np.ndarray((n,size),dtype=np.uint8,buffer=blob,offset=start,strides=(stride,1)).copy()

def source_model_path(url):
    return str(PurePosixPath('imports')/safe_path(url.split('?')[0]))

def read_model(root,manifest,row,instance):
    p=source_model_path(row['url'])
    require(p in manifest['files'],'Unmanifested source terrain')
    packed=(root/p).read_bytes();rec=manifest['files'][p]
    require(len(packed)==row['transferBytes']==rec['bytes'] and digest(packed)==rec['sha256'],'Source terrain transfer mismatch')
    raw=gzip.decompress(packed) if packed[:2]==b'\x1f\x8b' else packed
    require(len(raw)==row['decodedBytes'] and digest(raw)==row['sourceSha256'],'Source terrain decoded mismatch')
    d=glb_document(raw);require(matrix(instance,True)==IDENTITY and len(d['nodes'])==len(d['meshes'])==1 and d['nodes'][0].get('mesh')==0 and matrix(d['nodes'][0])==IDENTITY and not d.get('animations') and not d['nodes'][0].get('children'),'Terrain transform is not identity/static')
    require(d['scenes'][d.get('scene',0)]['nodes']==[0] and all('uri' in im for im in d.get('images',[])),'Unsupported embedded image or scene hierarchy')
    js_len=struct.unpack_from('<I',raw,12)[0];bn,tag=struct.unpack_from('<II',raw,20+js_len)
    require(tag==0x004e4942 and len(d['buffers'])==1 and not d['buffers'][0].get('uri') and d['buffers'][0]['byteLength']<=bn,'Unexpected terrain GLB binary')
    blob=raw[28+js_len:28+js_len+bn];groups=[]
    for p0 in d['meshes'][0]['primitives']:
        require(p0.get('mode',4)==4 and 'targets' not in p0 and 'extensions' not in p0 and set(p0['attributes'])=={k for k,_ in ATTRS},'Unsupported terrain primitive')
        mat=p0['material'];require(0<=mat<len(d['materials']),'Missing terrain material')
        columns=[accessor(d,blob,p0['attributes'][k],5126,'VEC'+str(n))for k,n in ATTRS]
        vc=len(columns[0]);require(all(len(c)==vc for c in columns),'Attribute counts differ')
        vb=np.concatenate(columns,axis=1);fp=vb.view('<f4').reshape(vc,12)
        require(np.isfinite(fp).all(),'Nonfinite source terrain attribute')
        idx=accessor(d,blob,p0['indices'],5125,'SCALAR').view('<u4').reshape(-1)
        require(len(idx)%3==0 and (idx<vc).all(),'Invalid source terrain index')
        groups.append((mat,vb,idx.reshape(-1,3).copy()))
    material={'sourceModelPath':p,'sourceSHA256':digest(raw),'sourcePackedSHA256':digest(packed),'materials':d['materials'],'textures':d.get('textures',[]),'images':d.get('images',[]),'samplers':d.get('samplers',[]),'extensionsRequired':d.get('extensionsRequired',[]),'extensionsUsed':d.get('extensionsUsed',[])}
    return groups,material

def cook(groups,size,out):
    require(4<=size<=128 and math.isfinite(size),'Invalid cell size')
    cells=collections.defaultdict(list);ntri=sum(len(g[2])for g in groups);out.mkdir(parents=True,exist_ok=True)
    for pi,(mat,vb,idx) in enumerate(groups):
        pos=vb[:,:12].copy().view('<f4').reshape(-1,3).astype(np.float64)
        center=pos[idx].mean(axis=1);xz=np.floor(center[:,[0,2]]/size).astype(np.int64)
        require(((xz>=-2**31)&(xz<2**31)).all(),'Cell coordinate overflow')
        ids=np.arange(len(idx),dtype=np.uint32);order=np.lexsort((ids,xz[:,1],xz[:,0]));sortedxz=xz[order]
        cuts=np.r_[0,np.where(np.any(sortedxz[1:]!=sortedxz[:-1],axis=1))[0]+1,len(order)]
        for a,b in zip(cuts[:-1],cuts[1:]):
            subset=order[a:b].astype('<u4');key=tuple(map(int,sortedxz[a]));cells[key].append((pi,mat,subset))
    result={}
    for (x,z),rows in sorted(cells.items()):
        parts=[HEADER.pack(MAGIC,VERSION,x,z,len(rows))];bounds=[];total=0
        for pi,mat,faces in rows:
            _,vb,idx=groups[pi];old=idx[faces];unique,inv=np.unique(old.reshape(-1),return_inverse=True);local=inv.astype('<u4').reshape(-1,3);unique=unique.astype('<u4')
            verts=vb[unique];xyz=verts[:,:12].copy().view('<f4').reshape(-1,3);bounds.append([xyz.min(axis=0),xyz.max(axis=0)])
            parts.extend([GROUP.pack(pi,mat,len(faces),len(unique)),faces.tobytes(),unique.tobytes(),local.tobytes(),verts.tobytes()]);total+=len(faces)
        raw=b''.join(parts);packed=gzip.compress(raw,compresslevel=6,mtime=0);name=f'terrain-{x}_{z}.bin.gz';(out/name).write_bytes(packed)
        bb=np.asarray(bounds,np.float64);lo=(bb[:,0].min(axis=0)-.08).tolist();hi=(bb[:,1].max(axis=0)+.08).tolist()
        result[f'{x}:{z}']={'path':name,'sha256':digest(packed),'decodedSHA256':digest(raw),'bytes':len(packed),'decodedBytes':len(raw),'triangles':total,'groups':len(rows),'bounds':[lo,hi]}
    return {'schema':'yomichi/imported-terrain-cells/1','cellSizeM':size,'triangleCount':ntri,'vertexStride':STRIDE,'vertexAttributes':['POSITION f32x3','NORMAL f32x3','TEXCOORD_0 f32x2','TANGENT f32x4'],'cells':result,'streamingReady':False}

def verify(groups,cat,out):
    seen=[np.zeros(len(idx),dtype=bool)for _,_,idx in groups];total=0
    for key,row in cat['cells'].items():
        packed=(out/row['path']).read_bytes();require(len(packed)==row['bytes'] and digest(packed)==row['sha256'],'Cell transfer identity mismatch');raw=gzip.decompress(packed);require(len(raw)==row['decodedBytes'] and digest(raw)==row['decodedSHA256'],'Cell decoded identity mismatch')
        tag,ver,x,z,k=HEADER.unpack_from(raw);require(tag==MAGIC and ver==VERSION and f'{x}:{z}'==key and k==row['groups'],'Cell header mismatch')
        off=HEADER.size;ncell=0
        for i in range(k):
            pi,mat,n,v=GROUP.unpack_from(raw,off);off+=GROUP.size
            require(pi<len(groups) and n>0 and v>0,'Invalid terrain group');oldmat,vb,idx=groups[pi]
            require(mat==oldmat and off+4*n+4*v+12*n+STRIDE*v<=len(raw),'Material or packet extent mismatch')
            f=np.frombuffer(raw,'<u4',offset=off,count=n);off+=4*n
            vi=np.frombuffer(raw,'<u4',offset=off,count=v);off+=4*v
            local=np.frombuffer(raw,'<u4',offset=off,count=n*3).reshape(n,3);off+=12*n
            verts=np.frombuffer(raw,np.uint8,offset=off,count=v*STRIDE).reshape(v,STRIDE);off+=v*STRIDE
            require((f<len(idx)).all()and len(np.unique(f))==n and not seen[pi][f].any(),'Triangle ID duplicated or out of bounds')
            require((vi<len(vb)).all()and len(np.unique(vi))==v and (local<v).all(),'Vertex ID mismatch')
            require(np.array_equal(vi[local],idx[f]) and np.array_equal(verts,vb[vi]),'Original index winding or attribute bytes differ')
            pos=verts[:,:12].copy().view('<f4').reshape(-1,3);lo,hi=row['bounds'];require(np.all(pos>=lo) and np.all(pos<=hi),'Nonconservative cell bounds')
            seen[pi][f]=True;ncell+=n
        require(off==len(raw) and ncell==row['triangles'],'Incomplete terrain packet');total+=ncell
    require(all(s.all() for s in seen) and total==cat['triangleCount'],'Terrain source faces lost')
    return True

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--cell-size',type=float,default=24);p.add_argument('--dem-cell-size',type=float,default=96);a=p.parse_args()
    manifest=json.loads((a.root/'manifest.sha256.json').read_bytes());placement=json.loads((a.root/'imports/placements.json').read_bytes());rec=manifest['files']['imports/placements.json']
    require(digest((a.root/'imports/placements.json').read_bytes())==rec['sha256'],'Placement source changed')
    receipt={}
    for model in MODEL_IDS:
        row=next(x for x in placement['models']if x['id']==model);inst=[(i,x)for i,x in enumerate(placement['instances'])if x['model']==model];require(len(inst)==1,'Duplicate source terrain placement')
        ordinal,instance=inst[0];groups,material=read_model(a.root,manifest,row,instance);out=a.out/model;cat=cook(groups,a.dem_cell_size if model==MODEL_IDS[0] else a.cell_size,out);verify(groups,cat,out)
        cat.update(modelID=model,legacyInstanceOrdinal=ordinal,sourceModel=material,sourceManifestSHA256=digest((a.root/'manifest.sha256.json').read_bytes()),materialIdentitySHA256=digest(canonical(material)),allSourceFaceAndVertexBytesPreserved=True)
        (out/'terrain-catalog.json').write_bytes(canonical(cat)+b'\n')
        receipt[model]={'sourceSHA256':material['sourceSHA256'],'primitives':len(groups),'triangles':cat['triangleCount'],'cells':len(cat['cells']),'cellSizeM':cat['cellSizeM'],'packedBytes':sum(q['bytes']for q in cat['cells'].values()),'decodedBytes':sum(q['decodedBytes']for q in cat['cells'].values()),'exactFacesIndicesAttributes':True,'rendered':False}
    print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
