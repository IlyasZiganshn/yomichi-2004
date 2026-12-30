"""Transfer Quaternius CC0 motion (never source animation tracks) to licensed Kana rig. Input bind skin is the authored Japanese model's actual geometry. Bone-local rest differences are solved in world space; no angular bob, static billboard or frame substitution."""
from gltfutil import *
import math,sys,re,hashlib,gzip,io,zlib
from PIL import Image
R=Path(__file__).resolve().parents[1];OUT=R/'resident/deliver/imports';F=OUT/'residents';F.mkdir(parents=True,exist_ok=True)
src=GL(R/'resident/ual.glb');tar=GL(R/'source/resident-kana.glb')
def jointdata(d,scale):
 sk=d.g['skins'][0];ids=sk['joints'];arr=np.linalg.inv(d.a(sk['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1));res={}
 for i,m in zip(ids,arr):
  v=np.eye(4);v[:3,:3]=matrix3(m);v[:3,3]=m[:3,3]*scale;res[i]=v
 return ids,res
SI,SB=jointdata(src,1.0);TI,TB=jointdata(tar,.01);Tnames={i:re.sub(r'^mixamorig:|_\d+$','',tar.nodes[i]['name']) for i in TI};Snames={n['name']:i for i,n in enumerate(src.nodes)};TN={n:i for i,n in Tnames.items()}
names={'Hips':'hips','Spine':'spine.001','Spine1':'spine.002','Spine2':'spine.003','Neck':'neck','Head':'head'}
for t,L in [('Left','L'),('Right','R')]:
 names.update({t+x:y+'.'+L for x,y in [('Shoulder','shoulder'),('Arm','upper_arm'),('ForeArm','forearm'),('Hand','hand'),('UpLeg','thigh'),('Leg','shin'),('Foot','foot'),('ToeBase','toe')]})
 for fam,slug in [('Index','f_index'),('Middle','f_middle'),('Pinky','f_pinky'),('Ring','f_ring'),('Thumb','thumb')]:
  for seg in [1,2,3]:names[t+'Hand'+fam+str(seg)]=f'{slug}.{seg:02d}.{L}'
mapping={TN[k]:Snames['DEF-'+v] for k,v in names.items()}
def nrm(x):return x/(np.linalg.norm(x)+1.e-15)
def quatbetween(a,b):
 a,b=nrm(a),nrm(b);cr=np.cross(a,b);co=np.dot(a,b)
 if co<-.99998:
  axis=nrm(np.cross(a,[1,0,0]) if abs(a[0])<.8 else np.cross(a,[0,1,0]));return Rot.from_rotvec(np.pi*axis).as_matrix()
 return Rot.from_quat(np.r_[cr,1+co]/np.linalg.norm(np.r_[cr,1+co])).as_matrix()
childDir={'LeftArm':'LeftForeArm','LeftForeArm':'LeftHand','RightArm':'RightForeArm','RightForeArm':'RightHand','LeftUpLeg':'LeftLeg','LeftLeg':'LeftFoot','LeftFoot':'LeftToeBase','RightUpLeg':'RightLeg','RightLeg':'RightFoot','RightFoot':'RightToeBase','LeftShoulder':'LeftArm','RightShoulder':'RightArm','LeftHand':'LeftHandMiddle1','RightHand':'RightHandMiddle1'}
for side in ('Left','Right'):
 for fam in ('Index','Middle','Pinky','Ring','Thumb'):
  for seg in (1,2):childDir[side+'Hand'+fam+str(seg)]=side+'Hand'+fam+str(seg+1)
align={}
for j,s in mapping.items():
 name=Tnames[j];align[j]=np.eye(3)
 if name not in childDir:continue
 ct=TN[childDir[name]];cs=mapping.get(ct)
 if cs is None:cs=Snames['DEF-f_middle.01.'+('L' if name.startswith('Left') else 'R')]
 td=TB[ct][:3,3]-TB[j][:3,3];sd=SB[cs][:3,3]-SB[s][:3,3]
 align[j]=quatbetween(td,sd)
# Keep parent's natural wrist and finger rest twist instead of copying sideways from Blender's differently rolled hand axes.
for side in ('Left','Right'):
 j=TN[side+'Hand'];align[j]=align[TN[side+'ForeArm']]
 for fam in ('Index','Middle','Pinky','Ring','Thumb'):align[TN[side+'Hand'+fam+'3']]=align[TN[side+'Hand'+fam+'2']]
prim=tar.g['meshes'][0]['primitives'][0];at=prim['attributes'];pos=tar.a(at['POSITION']).astype(np.float64)*.01;normal=tar.a(at['NORMAL']).astype(np.float64);uv=tar.a(at['TEXCOORD_0']);ind=tar.a(prim['indices']);J=tar.a(at['JOINTS_0']).astype(int);weight=tar.a(at['WEIGHTS_0']).astype(float);weight/=np.maximum(.00001,weight.sum(axis=1,keepdims=True));Wp=np.round(weight*255).astype(int);Wp[np.arange(len(pos)),np.argmax(weight,axis=1)]+=255-Wp.sum(1)
weight=Wp/255;jsorted=list(TI);parent={i:tar.parent.get(i) for i in TI}
def pose(a,t):
 SW=src.sample(a,t);TW={};globalH=TN['Hips'];hi=mapping[globalH];dp=SW[hi][:3,3]-SB[hi][:3,3];ratio=np.linalg.norm(TB[TN['LeftUpLeg']][:3,3]-TB[TN['LeftFoot']][:3,3])/np.linalg.norm(SB[Snames['DEF-thigh.L']][:3,3]-SB[Snames['DEF-foot.L']][:3,3])
 def visit(j):
  if j in TW:return TW[j]
  par=parent.get(j);P=visit(par) if par in TB else np.eye(4);bp=TB.get(par,np.eye(4));b=TB[j];local=np.linalg.inv(bp)@b
  W=P@local
  if j in mapping:
   s=mapping[j];Rrot=matrix3(SW[s])@matrix3(SB[s]).T@align[j]@matrix3(b);W[:3,:3]=Rrot
  if j==globalH:W[:3,3]=b[:3,3]+dp*ratio
  TW[j]=W;return W
 for i in TI:visit(i)
 skin=np.stack([TW[i]@np.linalg.inv(TB[i]) for i in TI]);xyz,n=deform(skin)
 # A single sole normally contacts the ground. Maintain the source walk's toe roll and lateral sway, instead of forcing both feet to fixed y throughout.
 h=float(xyz[:,1].min());skin[:,1,3]-=h;xyz[:,1]-=h
 return skin[:,:3,:],xyz,n,h
def deform(skin):
 A=skin[J];m=(weight[:,:,None,None]*A).sum(1);p=np.einsum('nij,nj->ni',m[:,:3,:3],pos)+m[:,:3,3];n=np.einsum('nij,nj->ni',m[:,:3,:3],normal);n/=np.linalg.norm(n,axis=1,keepdims=True).clip(.0001);return p,n
clipmap={'walk':'Walk_Formal_Loop','idle':'Idle_Loop','speak':'Idle_Talking_Loop'}
pal=[];frames={};ranges=[];byanim={a['name']:a for a in src.g['animations']};ground=[];sampleposes={};contacts=[]
for dest,nm in clipmap.items():
 a=byanim[nm];dur=float(max(src.a(s['input']).max() for s in a['samplers']));cnt=max(12,round(dur*24));frames[dest]={'first':len(pal),'count':cnt,'duration':dur,'source':nm}
 for j,t in enumerate(np.arange(cnt)*dur/cnt):
  skin,xyz,n,h=pose(a,float(t));pal.append(skin);ranges.append([xyz.min(0),xyz.max(0)]);ground.append(h)
  if dest=='idle' and j==0: static=(xyz.copy(),n.copy())
  if dest=='walk' and j in (0,cnt//4,cnt//2,cnt*3//4):sampleposes[j]=(xyz.copy(),n.copy())
  if dest=='walk':
   tips=[]
   for side in ('Left','Right'):
    jidx=TI.index(TN[side+'Foot']);ids=np.where(((J==jidx)&(weight>.25)).any(1))[0];tips.append([float(xyz[ids,1].min()),float(xyz[ids,2].mean())])
   contacts.append(tips)
pals=np.array(pal,'<f4');lo=np.min([r[0] for r in ranges],0);hi=np.max([r[1] for r in ranges],0);print('pose/extents',lo.round(3),hi.round(3),'ground adjustment m',min(ground),max(ground),flush=True)
C=np.array(contacts);dt=frames['walk']['duration']/frames['walk']['count'];speeds=[]
for side in (0,1):
 for a,b in zip(C,np.roll(C,-1,axis=0)):
  dz=(a[side,1]-b[side,1])/dt
  if max(a[side,0],b[side,0])<.035 and dz>.15:speeds.append(float(dz))
vel=float(np.median(speeds));print('contact matching',vel,'m/s',len(speeds),'samples',flush=True)
# Round normals/joint weights to bytes; animations are affine palettes (not per-frame geometry) so downloads stay light.
bb=bytearray();streams={}
def stream(name,a):
 while len(bb)%4:bb.append(0)
 a=np.ascontiguousarray(a);streams[name]={'byteOffset':len(bb),'byteLength':a.nbytes,'elements':list(a.shape),'dtype':str(a.dtype)};bb.extend(a.tobytes())
stream('positions',pos.astype('<f4'));stream('normals',np.rint(np.clip(normal,-1,1)*127).astype('i1'));stream('joints',J.astype('u1'));stream('weights',Wp.astype('u1'));stream('palettes',pals);compressed=gzip.compress(bytes(bb),compresslevel=9,mtime=0);(F/'kana.motion.bin.gz').write_bytes(compressed)
settings={'version':1,'vertexCount':len(pos),'jointCount':len(TI),'bounds':[(lo-.025).tolist(),(hi+.025).tolist()],'streams':streams,'clips':frames,'walkSpeed':vel,'sourceModelSHA256':hashlib.sha256((R/'source/resident-kana.glb').read_bytes()).hexdigest(),'motionSource':'Quaternius Universal Animation Library: Standard (only Walk_Formal_Loop, Idle_Loop, Idle_Talking_Loop)','motionSourceSHA256':hashlib.sha256((R/'resident/quaternius-standard.zip').read_bytes()).hexdigest(),'motionSHA256':hashlib.sha256(compressed).hexdigest()}
(F/'kana.motion.json').write_text(json.dumps(settings,ensure_ascii=False,separators=(',',':')))
# Static GLB already stands naturally even before the controller starts; deliberately no upstream motion or opaque external assets.
bl=bytearray();vs=[];ac=[]
def vview(b,tar=None):
 while len(bl)%4:bl.append(0)
 ent={'buffer':0,'byteOffset':len(bl),'byteLength':len(b)};bl.extend(b)
 if tar:ent['target']=tar
 vs.append(ent);return len(vs)-1
def attr(a,c,t,target=34962,dim=False):
 ent={'bufferView':vview(a.tobytes(),target),'componentType':c,'count':len(a),'type':t}
 if dim:ent.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 ac.append(ent);return len(ac)-1
xyz,n=static
g={'asset':{'version':'2.0','generator':'Yomichi 2004 public-source adaptation','extras':{'title':'Kana, a visitor in Kitahashi','creator':'ddd (endonoriko), CC BY 4.0','source':tar.g['asset']['extras']['source'],'motion':'Quaternius, CC0 1.0; independently retargeted. No source model animation shipped.'}},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':'Kitahashi visitor','mesh':0}],'meshes':[{'primitives':[{'attributes':{'POSITION':attr(xyz.astype('<f4'),5126,'VEC3',dim=True),'NORMAL':attr(n.astype('<f4'),5126,'VEC3'),'TEXCOORD_0':attr(uv.astype('<f4'),5126,'VEC2')},'indices':attr(ind.astype('<u2'),5123,'SCALAR',34963),'material':0}]}],'textures':[{'source':0}],'materials':[{'name':'Summer cotton, skin, leather and hair','doubleSided':True,'pbrMetallicRoughness':{'baseColorTexture':{'index':0},'metallicFactor':0,'roughnessFactor':.77}}]}
img=Image.open(io.BytesIO(tar.buf(tar.g['images'][0]['bufferView']))).convert('RGB');img.thumbnail((1024,1024),Image.Resampling.LANCZOS);b=io.BytesIO();img.save(b,format='JPEG',quality=92,subsampling=0,optimize=True);g['images']=[{'mimeType':'image/jpeg','bufferView':vview(b.getvalue())}]
g['accessors']=ac;g['bufferViews']=vs;g['buffers']=[{'byteLength':len(bl)}]
while len(bl)%4:bl.append(0)
js=json.dumps(g,ensure_ascii=False,separators=(',',':')).encode()
while len(js)%4:js+=b' '
(F/'kana.glb').write_bytes(b'glTF'+struct.pack('<II',2,28+len(js)+len(bl))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(bl),b'BIN\0')+bl)
# Debug geometry is private and never included in the game download.
np.savez_compressed(R/'proof/kana-poses.npz',**{f'p{i}':v[0] for i,v in sampleposes.items()},idle=xyz,indices=ind,uv=uv,contacts=C)
print('output',[(p.name,p.stat().st_size) for p in F.iterdir()],flush=True)
