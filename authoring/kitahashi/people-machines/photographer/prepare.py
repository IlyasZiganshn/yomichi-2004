"""A 1.70-m, foot-grounded male shop owner from the publisher's CC0 source mesh, original atlas and silhouette.
Hand/cardigan contact makes large elbow swings implausible. Source-aware joint masks allow small forearm/wrist rotation only.
Upper-body posture, greeting, examining a print and independent gaze remain genuinely skinned. No posed duplicate models or flipbooks.
"""
from pathlib import Path
import json,struct,io,gzip,hashlib,copy,numpy as np
from PIL import Image
R=Path(__file__).resolve().parent;E=R/'export';E.mkdir(exist_ok=True);S=json.loads((R/'realistic-young-asian-man.json').read_text());b=(R/'realistic-young-asian-man.glb').read_bytes();sha=lambda b:hashlib.sha256(b).hexdigest();assert sha(b)==S['sha256'];l=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+l]);raw=memoryview(b)[l+28:];vs=g['bufferViews'];a=g['accessors'][0];n=a['count'];P=np.frombuffer(raw,'<f4',n*3,vs[a['bufferView']].get('byteOffset',0)).reshape(-1,3).copy()
P-=np.array([0,P[:,1].min(),0]);P*=1.70/np.ptp(P[:,1]);Y=P[:,1];X=np.abs(P[:,0]);
def sm(e0,e1,x):
 t=np.clip((x-e0)/(e1-e0),0,1);return t*t*(3-2*t)
# Chest and skull allow full natural gaze; masks do not move the floor or distort the head.
w=np.zeros((n,9));w[:,0]=1
def replace(mask,ids):
 global w
 w*=1-mask[:,None];w[np.arange(n),ids]+=mask
replace(sm(.73,1.03,Y),1);replace(sm(.98,1.27,Y),2);replace(sm(1.35,1.445,Y)*(1-sm(.062,.13,X)),3);replace(sm(1.445,1.508,Y),4)
# One shell touches under both sleeves near y.87; keep shared sleeve seam with the torso.
# Distal glove/wrist has its own surface below the sleeve.
arm=(1-sm(1.16,1.31,Y))*sm(.685,.735,Y)*sm(.169,.228,X)
replace(arm,np.where(P[:,0]<0,5,7));hand=arm*(1-sm(.846,.917,Y));replace(hand,np.where(P[:,0]<0,6,8))
idx=np.argsort(-w,axis=1,kind='stable')[:,:4];wt=np.take_along_axis(w,idx,axis=1);wt/=wt.sum(1,keepdims=True);wt=np.rint(wt*255).astype(int);wt[np.arange(n),wt.argmax(1)]+=255-wt.sum(1);assert np.all(wt.sum(1)==255);assert np.all(w[Y<.67,0]==1) and np.all(w[Y>1.52,4]==1)
D=bytearray();V=[]
def view(body,target=None):
 D.extend(b'\0'*(-len(D)%4));v=dict(buffer=0,byteOffset=len(D),byteLength=len(body));D.extend(body)
 if target:v['target']=target
 V.append(v);return len(V)-1
def bytesV(i):
 v=vs[i];o=v.get('byteOffset',0);return raw[o:o+v['byteLength']]
v0=view(P.astype('<f4').tobytes(),34962);assert v0==0
for j in range(1,4):view(bytesV(j),vs[j]['target'])
textures=[]
for i,(dim,qual) in enumerate([(1024,92),(256,90),(512,94)]):
 im=g['images'][i];srcb=bytesV(im['bufferView']);pic=Image.open(io.BytesIO(srcb)).convert('RGB');sz=pic.size;pic.thumbnail((dim,dim),Image.Resampling.LANCZOS);f=io.BytesIO();pic.save(f,format='JPEG',quality=qual,subsampling=0,optimize=True);new=f.getvalue();im['bufferView']=view(new);textures.append(dict(kind=im['name'],sourceSize=sz,targetSize=pic.size,sourceSHA256=sha(srcb),adaptedSHA256=sha(new),bytes=len(new)))
g['asset']={'version':'2.0','generator':'Yomichi | CC0 local character adaptation','extras':{'source':S['page'],'sourceSHA256':S['sha256'],'license':S['license'],'sourceMethod':'Mint Modeler: generated mesh, not a physical scan.'}};g['accessors'][0]['min']=P.min(0).astype(float).tolist();g['accessors'][0]['max']=P.max(0).astype(float).tolist();g['bufferViews']=V;g['buffers']=[dict(byteLength=len(D))];g['nodes'][0]['name']='Hoshino, photographer';g['materials'][0]['name']='Owned-source summer cardigan / shirt / face / shoes';g['materials'][0]['occlusionTexture']={'index':1};doc=json.dumps(g,separators=(',',':')).encode();doc+=b' '*(-len(doc)%4);D.extend(b'\0'*(-len(D)%4));out=b'glTF'+struct.pack('<II',2,len(D)+len(doc)+28)+struct.pack('<I4s',len(doc),b'JSON')+doc+struct.pack('<I4s',len(D),b'BIN\0')+D;out=gzip.compress(out,compresslevel=7,mtime=0);(E/'hoshino.glb.gz').write_bytes(out);skin=np.column_stack([idx,wt]).astype('u1').tobytes();skin=gzip.compress(skin,compresslevel=7,mtime=0);(E/'hoshino.skin.bin.gz').write_bytes(skin)
gdoc=dict(source=S,sourceBounds={'height':1.907728,'targetHeight':1.70},vertexCount=n,sourceTriangles=18950,adaptedTriangles=18950,textures=textures,storage={'estimateUncompressedGpuMipsBytes':int(4*4/3*sum(t['targetSize'][0]*t['targetSize'][1]for t in textures)),'surfaceColorSpace':['sRGB','linear','linear']},joints=['fixed sole and hips','lumbar','chest','neck','head','right forearm','right wrist','left forearm','left wrist'],parent=[-1,0,1,2,3,2,5,2,7],pivots=[[0,0,0],[0,.83,-.046],[0,1.085,-.045],[0,1.375,-.048],[0,1.463,-.038],[-.226,1.075,-.021],[-.226,.869,.009],[.226,1.075,-.021],[.226,.869,.009]],sha256={'hoshino.glb.gz':sha(out),'hoshino.skin.bin.gz':sha(skin)},transferBytes=len(out)+len(skin),position=[6.17,.145,4.96],yaw=-1.570796327,notes='Same source indexing/UVs for all 18,950 original triangles; only metric fitting, texture mip budget, nine-joint skin masks, and local character/dialogue. No AI image billboard, no physical scan claim, no source animation.');(E/'hoshino.json').write_text(json.dumps(gdoc,ensure_ascii=False,indent=2));print(n,gdoc['transferBytes'],gdoc['storage'],gdoc['sha256'])
