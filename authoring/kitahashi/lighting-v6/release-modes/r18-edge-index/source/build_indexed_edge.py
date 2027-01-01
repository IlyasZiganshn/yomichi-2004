"""Lossless YED2 corner stream -> YEI1 indexed transport.

Every 64-byte record (including IEEE-754 bit patterns and flag values) is
deduplicated only if all bytes are identical. First occurrence storage order
improves locality without reordering any triangle or corner. The original
compressed source remains untouched for physical-GI provenance.
"""
import gzip,hashlib,json,struct,re,sys
from pathlib import Path
import numpy as np
base=Path(sys.argv[1] if len(sys.argv)>1 else '../r17-light').resolve()
src=base/'edge-scene.bin.gz'; old=src.read_bytes();raw=gzip.decompress(old)
h=lambda b:hashlib.sha256(b).hexdigest()
magic,count,stride,opaque=struct.unpack_from('<4sIII',raw)
assert (magic,stride)==(b'YED2',16) and 0<opaque<=count and count%3==0 and opaque%3==0
assert len(raw)==16+count*64
assert h(old)=='a70e8079cf9ddf1adab0c1e7b5cc63fe8053dd85911e957f6c9dd519fe9307da'
records=np.frombuffer(raw,dtype='V64',offset=16,count=count)
sortedUnique,first,inverse=np.unique(records,return_index=True,return_inverse=True)
perm=np.argsort(first,kind='stable')
vertices=sortedUnique[perm].copy();remap=np.empty(len(vertices),dtype='<u4');remap[perm]=np.arange(len(vertices),dtype='<u4')
indices=remap[inverse].copy()
assert indices.shape==(count,) and indices.dtype==np.dtype('<u4') and indices.max()==len(vertices)-1
expanded=vertices[indices].tobytes()
assert expanded==raw[16:]
header=struct.pack('<4sIIII',b'YEI1',count,16,opaque,len(vertices))
data=header+vertices.tobytes()+indices.tobytes()
gz=gzip.compress(data,compresslevel=9,mtime=0)
Path('edge-scene-indexed.bin.gz').write_bytes(gz)
# Round trip with independent parser and an exact reconstruction of old header
# and original complete raw blob (including all normal/UV/tint/meta bytes).
a=gzip.decompress(gz);magic2,n,st,o,v=struct.unpack_from('<4sIIII',a)
assert (magic2,n,st,o,v)==(b'YEI1',count,16,opaque,len(vertices))
assert len(a)==20+64*v+4*n
V=np.frombuffer(a,dtype='V64',offset=20,count=v)
I=np.frombuffer(a,dtype='<u4',offset=20+64*v,count=n)
reconstructed=struct.pack('<4sIII',b'YED2',n,st,o)+V[I].tobytes()
assert reconstructed==raw and h(reconstructed)==h(raw)
# Confirm every explicit draw range, and every lot box and glass order from
# the exact existing source. This is deliberately a range proof, not a visual
# claim or a new GI bake.
module=(base/'district-edge.mjs').read_text()
assert h(module.encode())=='b64616ff25c90d8df8c91b586768c78cff8902396cab162192008d6c8eb823e0'
lots=json.loads(re.search(r'const lots=(\[.*?\]);',module).group(1))
prefix,suffix=map(int,re.search(r'const prefix=(\d+),suffix=(\d+);',module).groups())
ranges=[('static-depth-opaque',0,opaque),('retained-prefix',0,prefix),('retained-suffix',suffix,opaque-suffix)]
ranges += [(f'lot{i:02d}-opaque',b[0],b[1]) for i,b in enumerate(lots)]
ranges += [(f'lot{i:02d}-glass',b[2],b[3]) for i,b in enumerate(lots)]
draws=[]
for label,start,length in ranges:
 assert start>=0 and start+length<=count and start%3==0 and length%3==0
 orig=records[start:start+length].tobytes()
 replay=V[I[start:start+length]].tobytes()
 assert replay==orig
 draws.append({'label':label,'startCorner':start,'countCorners':length,'indexByteOffset':4*start,'orderedTriangleCornersSHA256':h(orig),'exact':True})
# All position/normal/UV/tint/flags are kept. Renderer has derivative-generated
# tangent space, so there is no separate stored tangent; exact positions/normals
# and UV corner order preserve that derivative basis.
elements=len(vertices);oldBytes=count*64;newBytes=elements*64+count*4
receipt={
 'schema':1,'format':'YEI1','sourceFormat':'YED2','sourceFile':'edge-scene.bin.gz','runtimeFile':'edge-scene-indexed.bin.gz',
 'sourceGzipSHA256':h(old),'sourceRawSHA256':h(raw),'sourceOrderedCornerSHA256':h(raw[16:]),
 'indexedGzipSHA256':h(gz),'indexedRawSHA256':h(a),'expandedOrderedCornerSHA256':h(V[I].tobytes()),'reconstructedSourceRawSHA256':h(reconstructed),
 'sourceRemainsUnchanged':True,'completeOriginalRawByteExact':True,
 'attributeStrideFloat32':16,'attributeStrideBytes':64,'cornerCount':count,'opaqueCornerCount':opaque,'transparentCornerCount':count-opaque,'triangles':count//3,
 'uniqueVertexCount':elements,'maximumIndex':int(I.max()),'triangleOrderPreserved':True,'drawRangesExact':draws,
 'sourceVertexBytes':oldBytes,'runtimeVertexBytes':elements*64,'runtimeIndexBytes':count*4,'runtimeGeometryBytes':newBytes,
 'runtimeMemorySavedBytes':oldBytes-newBytes,'runtimeMemorySavedFraction':(oldBytes-newBytes)/oldBytes,
 'sourceGzipBytes':len(old),'indexedGzipBytes':len(gz),'sourceRawBytes':len(raw),'indexedRawBytes':len(a),
 'sourceModuleSHA256':h(module.encode()),'physicalGIAuthoringSource':'The original edge-scene.bin.gz file remains unchanged and is the source of all existing mixed-ground exact physical provenance. The indexed stream expands bit-identically, including all opacity/material flags and order; no physical re-bake or geometry change. Keep the old asset in the repository, but runtime fetches only indexed payload.',
 'sourceMixedGroundReportSHA256':h((base/'imports/mixed-ground-report.json').read_bytes()) if (base/'imports/mixed-ground-report.json').exists() else None,
 'research':['https://registry.khronos.org/webgl/specs/latest/2.0/','https://wikis.khronos.org/opengl/Vertex_Array_Objects','https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices','https://developer.mozilla.org/en-US/docs/Web/API/WebGLRenderingContext/drawElements'],
}
Path('edge-index-receipt.json').write_text(json.dumps(receipt,indent=2))
# Patch exact frontend only. Source shaders, matrices, culling function,
# sorting, blend state and read/write depth behavior aren't edited.
s=module.replace("const path=new URL('./edge-scene.bin.gz',import.meta.url).href;","const path=new URL('./edge-scene-indexed.bin.gz',import.meta.url).href;")
oldBlock=""" if(dv.getUint32(0,true)!==0x32444559||dv.getUint32(8,true)!==16)throw Error('Invalid district infill data');
 const count=dv.getUint32(4,true),opaqueCount=dv.getUint32(12,true);
 if(count===0||count%3||raw.byteLength!==16+count*64||count>1500000||opaqueCount%3||opaqueCount!==979593||count!==982953)throw Error('Invalid district infill mesh length');
 const data=new Float32Array(raw,16),vao=g.createVertexArray(),buf=g.createBuffer();
 g.bindVertexArray(vao);g.bindBuffer(g.ARRAY_BUFFER,buf);g.bufferData(g.ARRAY_BUFFER,data,g.STATIC_DRAW);"""
newBlock=f""" // YEI1 stores only exact unique interleaved 64-byte vertex tuples, followed
 // by the original ordered triangle corner stream as little-endian uint32.
 // Original YED2 remains the unchanged physical-GI authoring source.
 if(raw.byteLength<20||dv.getUint32(0,true)!==0x31494559||dv.getUint32(8,true)!==16)throw Error('Invalid indexed district infill data');
 const count=dv.getUint32(4,true),opaqueCount=dv.getUint32(12,true),storedVertices=dv.getUint32(16,true);
 if(count!=={count}||opaqueCount!=={opaque}||storedVertices!=={elements}||count%3||opaqueCount%3||raw.byteLength!==20+storedVertices*64+count*4)throw Error('Invalid indexed district mesh length');
 if(storedVertices-1>g.getParameter(g.MAX_ELEMENT_INDEX))throw Error('Unsupported indexed district vertex range');
 const data=new Float32Array(raw,20,storedVertices*16),indices=new Uint32Array(raw,20+storedVertices*64,count),vao=g.createVertexArray(),buf=g.createBuffer(),indexBuf=g.createBuffer();
 // WebGL2 stores ELEMENT_ARRAY_BUFFER binding in the VAO; never reassign
 // vertex and index data to the same WebGLBuffer.
 g.bindVertexArray(vao);g.bindBuffer(g.ARRAY_BUFFER,buf);g.bufferData(g.ARRAY_BUFFER,data,g.STATIC_DRAW);
 for(let i=0;i<indices.length;i++)if(indices[i]>=storedVertices)throw Error('Invalid indexed district corner index');
 g.bindBuffer(g.ELEMENT_ARRAY_BUFFER,indexBuf);g.bufferData(g.ELEMENT_ARRAY_BUFFER,indices,g.STATIC_DRAW);
 const drawRange=(start,n)=>g.drawElements(g.TRIANGLES,n,g.UNSIGNED_INT,start*4);"""
assert s.count(oldBlock)==1;s=s.replace(oldBlock,newBlock)
for oldCall,newCall in [
 ('g.drawArrays(g.TRIANGLES,0,opaqueCount)','drawRange(0,opaqueCount)'),
 ('g.drawArrays(g.TRIANGLES,0,prefix)','drawRange(0,prefix)'),
 ('g.drawArrays(g.TRIANGLES,suffix,opaqueCount-suffix)','drawRange(suffix,opaqueCount-suffix)'),
 ('g.drawArrays(g.TRIANGLES,b[0],b[1])','drawRange(b[0],b[1])'),
 ('g.drawArrays(g.TRIANGLES,b[2],b[3])','drawRange(b[2],b[3])')]:
 assert s.count(oldCall)==1;s=s.replace(oldCall,newCall)
assert 'g.drawArrays' not in s
s=s.replace('vertexBytes:count*64,textureBytes:22369600','vertexBytes:storedVertices*64,indexBytes:count*4,geometryBytes:storedVertices*64+count*4,storedVertices,expandedVertexBytes:count*64,indexed:true,textureBytes:22369600')
Path('district-edge.mjs').write_text(s)
receipt['runtimeModuleSHA256']=h(s.encode());Path('edge-index-receipt.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps({k:v for k,v in receipt.items() if k not in ('drawRangesExact','research')},indent=2))
