"""Split authored physical crank geometry at its original calibrated pivot. No new shape/handle.
At rest, the index triples are exactly the old triangles; only their draw partition changes."""
from pathlib import Path
import sys,json,struct,hashlib,copy
from parts import partition,GL,np
def split(src,dst):
 G=GL(src);g=G.g;unit=g['nodes'][0]['scale'][0];assert abs(unit-1/8192)<1e-9
 mesh=g['meshes'][0];pr=next(p for p in mesh['primitives'] if g['materials'][p['material']]['name']=='Base_Color');parts=partition(G,pr);moving=[];still=[]
 for i,k in parts.items():
  a,b=k['lo'],k['hi'];isCrank=(a[0]>-.087 and b[0]<.085 and a[1]>.255 and b[1]<.432 and a[2]>.172 and b[2]<.269)
  (moving if isCrank else still).append(k['faces'])
 old=G.a(pr['indices']).reshape(-1,3);mc=np.concatenate(moving);sc=np.concatenate(still);assert 200<len(mc)<900 and len(mc)+len(sc)==len(old);assert sorted(map(tuple,old))==sorted(map(tuple,np.concatenate((mc,sc))))
 # Compactly re-use the original buffer; only two index streams are appended to the binary.
 data=bytearray(G.raw[:g['buffers'][0]['byteLength']]);dtype=old.dtype
 def append(v):
  while len(data)%4:data.append(0)
  off=len(data);v=np.asarray(v,dtype=dtype).ravel();buf=v.tobytes();data.extend(buf);view=len(g['bufferViews']);g['bufferViews'].append(dict(buffer=0,byteOffset=off,byteLength=len(buf),target=34963));acc=len(g['accessors']);g['accessors'].append(dict(bufferView=view,componentType=g['accessors'][pr['indices']]['componentType'],count=len(v),type='SCALAR'));return acc
 new=copy.deepcopy(pr);new['material']=len(g['materials']);g['materials'].append({**copy.deepcopy(g['materials'][pr['material']]),'name':'Kitahashi | physical rotary grip'});new['indices']=append(mc);pr['indices']=append(sc);mesh['primitives'].append(new);g['buffers'][0]['byteLength']=len(data);g['asset']['extras']['rotaryRig']={'pivotMeters':[-.0015,.3425,.217],'axis':'local+Z','jointTriangles':len(mc),'note':'Original model crank partitioned for local rotation using the same geometry and UV.'}
 js=json.dumps(g,separators=(',',':'),ensure_ascii=False).encode();js+=b' '*(-len(js)%4);data+=b'\0'*(-len(data)%4);dst.write_bytes(b'glTF'+struct.pack('<II',2,28+len(js)+len(data))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(data),b'BIN\0')+data);print('same triangles',len(old),'joint',len(mc),'sha256',hashlib.sha256(dst.read_bytes()).hexdigest())
if __name__=='__main__':split(*map(Path,sys.argv[1:3]))
