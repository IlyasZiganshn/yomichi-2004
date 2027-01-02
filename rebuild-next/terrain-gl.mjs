// Real WebGL2 indexed geometry uploader for the source-preserving YGT1 ABI.
// Renderer owns shader/material bindings. GPU allocation failures fail closed.
export function uploadTerrainCell(gl,cell){
 const groups=[];let disposed=false;
 const cleanup=()=>{for(const q of groups){gl.deleteVertexArray(q.vao);gl.deleteBuffer(q.vertex);gl.deleteBuffer(q.index)}groups.length=0};
 try{
  for(const g of cell.groups){
   const q={vao:gl.createVertexArray(),vertex:gl.createBuffer(),index:gl.createBuffer(),material:g.material,count:g.indices.length,primitive:g.primitive};
   groups.push(q);
   if(!q.vao||!q.vertex||!q.index)throw Error('Terrain GPU allocation failed');
   gl.bindVertexArray(q.vao);gl.bindBuffer(gl.ARRAY_BUFFER,q.vertex);gl.bufferData(gl.ARRAY_BUFFER,g.interleaved,gl.STATIC_DRAW);
   for(const [slot,n,offset]of [[0,3,0],[1,3,12],[2,2,24],[3,4,32]]){gl.enableVertexAttribArray(slot);gl.vertexAttribPointer(slot,n,gl.FLOAT,false,48,offset);}
   gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,q.index);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,g.indices,gl.STATIC_DRAW);
   if(gl.getError()!==gl.NO_ERROR||gl.isContextLost())throw Error('Terrain GPU buffer upload failed');
  }
  gl.bindVertexArray(null);
 }catch(e){gl.bindVertexArray(null);cleanup();throw e}
 return {draw(bindMaterial){
  if(disposed||gl.isContextLost())throw Error('Terrain GPU cell unavailable');
  for(const q of groups){bindMaterial(q.material,q.primitive);gl.bindVertexArray(q.vao);gl.drawElements(gl.TRIANGLES,q.count,gl.UNSIGNED_INT,0)}
  gl.bindVertexArray(null);
 },dispose(){if(!disposed){cleanup();disposed=true}},vertexBytes:cell.groups.reduce((s,g)=>s+g.interleaved.byteLength,0),indexBytes:cell.groups.reduce((s,g)=>s+g.indices.byteLength,0)};
}
