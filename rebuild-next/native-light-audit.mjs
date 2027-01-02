// Historical YLF1 reader for diagnostic tooling only. It accepts no runtime
// promotion flag; fresh renderer must use a different, newly baked ABI.
const check=(q,m)=>{if(!q)throw new Error(m)};
const hash=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('');
const asView=b=>new DataView(b.buffer,b.byteOffset,b.byteLength);
const text=(v,o)=>String.fromCharCode(...Array.from({length:4},(_,i)=>v.getUint8(o+i)));
const keyOf=(x,z)=>x+':'+z;
const isSHA=v=>typeof v==='string'&&/^[a-f0-9]{64}$/.test(v);
export function assertNotHistorical(catalog){
  check(catalog?.schema!=='yomichi/historical-native-light-cells/1'&&catalog?.classification!=='HISTORICAL_SOURCE_AUDIT_ONLY_NOT_FRESH_BAKE','Historical light data cannot be rendered as a fresh physical bake');
  // Not an approval function: future new-bake ABI must perform its own seal checks.
}
export async function readHistoricalLightCell({catalog,geometryCatalog,cell,lightingBytes,geometryBytes,expectedNativeGeometrySHA256,expectedSourceManifestSHA256}){
  check(catalog.schema==='yomichi/historical-native-light-cells/1'&&catalog.runtimeAllowed===false&&catalog.classification==='HISTORICAL_SOURCE_AUDIT_ONLY_NOT_FRESH_BAKE','Invalid historical audit scope');
  check(isSHA(expectedNativeGeometrySHA256)&&isSHA(expectedSourceManifestSHA256)&&catalog.nativeGeometrySHA256===expectedNativeGeometrySHA256&&catalog.sourceManifestSHA256===expectedSourceManifestSHA256,'Stale source identity');
  check(geometryCatalog.schema==='yomichi/native-cells/1'&&geometryCatalog.sourceGeometrySHA256===expectedNativeGeometrySHA256&&catalog.cellSizeM===geometryCatalog.cellSizeM,'Geometry catalog mismatch');
  const l=catalog.cells[cell],g=geometryCatalog.cells[cell];
  check(l&&g&&l.geometryPacketSHA256===g.sha256&&l.triangles===g.triangleCount,'Wrong light/geometry binding');
  check(lightingBytes instanceof Uint8Array&&geometryBytes instanceof Uint8Array,'Expected byte arrays');
  check(lightingBytes.byteLength===l.bytes&&geometryBytes.byteLength===g.bytes&&await hash(lightingBytes)===l.sha256&&await hash(geometryBytes)===g.sha256,'Packet byte identity mismatch');
  const v=asView(lightingBytes),gv=asView(geometryBytes);
  check(v.byteLength>=24&&gv.byteLength>=20&&text(v,0)==='YLF1'&&v.getUint32(4,true)===1&&text(gv,0)==='YMC1'&&gv.getUint32(4,true)===1,'Unsupported packet ABI');
  const x=v.getInt32(8,true),z=v.getInt32(12,true),n=v.getUint32(16,true),k=v.getUint32(20,true);
  check(keyOf(x,z)===cell&&gv.getInt32(8,true)===x&&gv.getInt32(12,true)===z&&gv.getUint32(16,true)===n&&n===l.triangles&&k===l.charts&&n>0&&k<=n&&gv.byteLength===20+n*88&&v.byteLength>=24+n*28,'Header/cell mismatch');
  const ids=new Set();for(let i=0;i<n;i++){const id=v.getUint32(24+4*i,true);check(id===gv.getUint32(20+4*i,true)&&id<catalog.triangleCount&&!ids.has(id),'Canonical triangle order mismatch');ids.add(id);}
  const frontOffset=24+4*n,backOffset=frontOffset+16*n;
  let off=backOffset+8*n;const charts=new Map();
  for(let i=0;i<k;i++){check(off+16<=v.byteLength,'Truncated chart header');const id=v.getUint32(off,true),s=v.getUint32(off+4,true),ss=v.getUint32(off+8,true),size=v.getUint32(off+12,true);off+=16;
    check(ids.has(id)&&!charts.has(id)&&s>=2&&s<=128&&(ss===0||ss>=2&&ss<=2048)&&size===8*(s*s+ss*ss)&&off+size<=v.byteLength,'Invalid chart ownership/size');
    charts.set(id,{size:s,solarSize:ss,bytes:lightingBytes.subarray(off,off+size)});off+=size;
  }
  check(off===v.byteLength,'Unexpected trailing data');
  return {cell,count:n,canonicalTriangleIDs:ids,frontBytes:lightingBytes.subarray(frontOffset,backOffset),backBytes:lightingBytes.subarray(backOffset,backOffset+8*n),charts,runtimeAllowed:false};
}
