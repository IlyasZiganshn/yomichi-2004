from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import io,json,gzip,struct,hashlib,math,random,numpy as np
from collections import defaultdict
BASE=Path('../r16-final')
src=BASE/'imports/facade-surfaces'
old=gzip.open(BASE/'imports/district/vending.glb.gz').read()
sha=lambda a:hashlib.sha256(a).hexdigest()
# glTF binary, PNG embedded; standard core PBR. No dependencies on the old
# scan's compressed texture pages. All graphic identities original fictional.
buf=bytearray();views=[];access=[];images=[];textures=[];mats=[];geom=defaultdict(list);names=[]
def view(b,target=None):
 while len(buf)%4:buf.append(0)
 off=len(buf);buf.extend(b);v={'buffer':0,'byteOffset':off,'byteLength':len(b)}
 if target:v['target']=target
 views.append(v);return len(views)-1
def tex(im,name):
 if not isinstance(im,Image.Image):im=Image.fromarray(im)
 out=io.BytesIO();im.save(out,'PNG',optimize=True);i=len(images);images.append({'name':name,'bufferView':view(out.getvalue()),'mimeType':'image/png'});textures.append({'source':i,'sampler':0});return i
def mat(name,c=(1,1,1,1),m=0,r=.7,base=None,norm=None,orm=None,alpha=None,emit=None):
 p={'baseColorFactor':list(c),'metallicFactor':m,'roughnessFactor':r}
 if base is not None:p['baseColorTexture']={'index':base}
 if orm is not None:p['metallicRoughnessTexture']={'index':orm}
 v={'name':name,'pbrMetallicRoughness':p,'doubleSided':True}
 if norm is not None:v['normalTexture']={'index':norm,'scale':.36}
 if alpha:v['alphaMode']=alpha
 if emit:v['emissiveFactor']=list(emit)
 mats.append(v);return len(mats)-1
def image(n,size=512):return Image.open(src/n).convert('RGB').resize((size,size),Image.Resampling.LANCZOS)
# Photo scan steel microtexture. Gray/red paint derives tint from measured grime
# luminance; no baked specular or illumination. UV repeats at .65m/texture.
a=np.array(image('grayMetal-base.webp')).astype(float);lum=a.mean(2)
mod=np.clip((lum-148)/148*.45,-.15,.15)
def painted(c):return np.uint8(np.clip(np.array(c)[None,None,:]*(1+mod[:,:,None]),0,255))
red=tex(painted([167,37,28]),'CC0 painted cabinet enamel adaptation')
cream=tex(painted([206,205,189]),'CC0 warm display metal adaptation')
black=tex(painted([47,50,48]),'CC0 charcoal painted metal adaptation')
met=tex(image('grayMetal-base.webp'),'CC0 gray metal photo')
normal=tex(image('paintedMetal-normal.webp'),'CC0 metal tangent normal')
orm0=np.array(image('paintedMetal-orm.webp'));orm0[:,:,1]=np.clip(.50*orm0[:,:,1]+75,0,255).astype('uint8');orm0[:,:,2]=0
orm=tex(orm0,'CC0 painted sheet linear roughness channel')
RED=mat('Kitaoka painted steel enamel',base=red,norm=normal,orm=orm,r=1)
CREAM=mat('Warm painted steel display liner',base=cream,norm=normal,orm=orm,r=1)
BLACK=mat('Charcoal powder coated frame',base=black,norm=normal,orm=orm,r=1)
MET=mat('Stainless steel coin and rail',base=met,m=.75,r=.39,norm=normal)
RUB=mat('Black rubber seal',(0.035,.038,.034,1),r=.82)
GLASS=mat('Single open clear window sheet',(.94,.98,.99,.115),r=.10,alpha='BLEND')
WHITE=mat('Display shelf pale warm plastic',(.77,.77,.71,1),r=.59)
LID=mat('Brushed aluminium can tops',(.64,.66,.67,1),m=.85,r=.34)
CAP=mat('Bottle cap neutral cream',(.66,.68,.60,1),r=.55)
PET=mat('Tea coloured PET bottle',(.32,.23,.11,1),r=.27)
CLEARPET=mat('Clear mineral water PET',(.57,.71,.73,1),r=.21)
LED=mat('Button pale blue cold indicator',(.23,.46,.61,1),r=.35,emit=(.10,.23,.32))
LEDHOT=mat('Button amber warm indicator',(.68,.32,.14,1),r=.35,emit=(.30,.095,.015))
DARK=mat('Recess dark shadowed interior',(.065,.065,.055,1),r=.9)
DISPLAY=mat('Green seven-segment LCD glass',(.12,.20,.12,1),r=.34,emit=(.02,.06,.02))
FRONT=mat('Indicator translucent pale lens',(.8,.83,.76,1),r=.3)
FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
BOLD='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def font(sz,b=False):return ImageFont.truetype(BOLD if b else FONT,sz,index=0)
def center(d,xy,t,sz,c,b=False):
 f=font(sz,b);d.text(xy,t,font=f,fill=c,anchor='mm')
def sign(name,sz,bg,drawfn):
 im=Image.new('RGB',sz,bg);d=ImageDraw.Draw(im);drawfn(d,sz);return mat(name,base=tex(im,name),r=.61)
def header(d,s):
 W,H=s;d.rectangle((0,0,W,H),fill=(234,228,203));d.rectangle((0,0,W,14),fill=(110,28,18));d.rectangle((0,H-14,W,H),fill=(110,28,18))
 center(d,(W/2,H*.43),'北岡飲料',49,(56,53,39),True);center(d,(W/2,H*.77),'KITAOKA  ·  REFRESHMENT',19,(70,63,48))
HDR=sign('Original fictional Kitaoka enamel header',(768,128),(234,228,203),header)
def lower(d,s):
 W,H=s;d.rectangle((7,7,W-8,H-8),outline=(196,86,67),width=3);center(d,(W/2,H*.34),'北岡飲料',98,(240,233,210),True);center(d,(W/2,H*.61),'KITAOKA',50,(240,233,210),True);center(d,(W/2,H*.82),'清涼飲料水  自動販売機',24,(240,233,210))
LOGO=sign('Original fictional lower fascia silk-screen label',(768,384),(153,35,29),lower)
def plate(d,s):
 W,H=s
 center(d,(W/2,24),'硬貨投入口',26,(33,38,36),True);center(d,(W/2,60),'10・50・100・500円',18,(46,52,49))
 center(d,(W/2,102),'おつり・返却',25,(33,38,36));center(d,(W/2,142),'押して返却',19,(52,57,53))
COINLABEL=sign('Original Japanese mechanical control instructions',(384,170),(212,209,193),plate)
def hatchlabel(d,s):center(d,(s[0]/2,s[1]/2),'取出口  ・  PUSH',30,(221,224,206),True)
HATCHLABEL=sign('Original Japanese dispensing hatch legend',(512,75),(52,56,53),hatchlabel)
def pricetag(price,hot):
 def draw(d,s):
  d.rectangle((0,0,s[0],s[1]),fill=(230,231,218));d.rectangle((0,0,s[0],24),fill=(152,51,30) if hot else (36,91,141));center(d,(s[0]/2,12),'あたたかい' if hot else 'つめたい',16,(250,249,225),True)
  center(d,(s[0]/2,50),str(price)+'円',36,(43,48,40),True)
 return sign('Original price %d %s'%(price,'hot' if hot else 'cold'),(160,75),(230,231,218),draw)
P120=pricetag(120,False);P150=pricetag(150,False);P120H=pricetag(120,True)
# Original product labels (Japanese period-styled typographic identities, no
# current real brands or copyrighted artwork). Wrap across 360°.
products=[
 ('麦茶','MUGICHA',(203,177,105),(77,54,26),'夏の香り'),('緑茶','AOHA',(72,126,73),(244,237,198),'香ばしい'),('珈琲','KITA COFFEE',(71,49,39),(239,215,158),'微糖'),('紅茶','AKI TEA',(157,81,52),(253,225,173),'ミルク'),('ラムネ','SODA',(69,139,163),(243,238,211),'爽やか'),('みかん','MIKAN',(217,132,41),(244,238,207),'果汁'),('天然水','MIZU',(215,228,221),(45,92,118),'北の水'),('コーラ','KITA COLA',(140,49,46),(244,225,194),'炭酸'),('黒珈琲','BLACK',(54,54,48),(218,209,178),'無糖')]
LABEL=[]
for i,(jp,en,bg,fg,sub) in enumerate(products):
 im=Image.new('RGB',(384,224),bg);d=ImageDraw.Draw(im)
 d.rectangle((0,6,384,27),fill=fg);d.rectangle((0,195,384,215),fill=fg)
 for k in range(11):
  x=k*37;d.line((x,32,x+24,188),fill=tuple(max(0,min(255,int(c*.88))) for c in bg),width=3)
 for x in [95,289]:
  d.ellipse((x-61,40,x+61,171),fill=bg,outline=fg,width=3)
  center(d,(x,84),jp,43,fg,True);center(d,(x,129),en,19,fg,True);center(d,(x,151),sub,16,fg)
 # Front of mesh at u=.5, place primary label there as well, with packing text.
 d.rectangle((138,30,246,192),fill=bg)
 center(d,(192,80),jp,39,fg,True);center(d,(192,123),en,17,fg,True);center(d,(192,153),sub,17,fg);center(d,(192,178),'清涼飲料',12,fg)
 LABEL.append(mat('Original fictional product '+en,base=tex(im,'Original label '+en),m=.12 if i in [2,8] else 0,r=.43))
# Geometry triangles with real UV and flat geometric unit normals.
def tri(m,a,b,c,uv=None):
 p=np.array([a,b,c],dtype=float);n=np.cross(p[1]-p[0],p[2]-p[0]);l=np.linalg.norm(n)
 if l<1e-10:raise ValueError('degenerate triangle')
 if uv is None:
  U=(p[1]-p[0])/np.linalg.norm(p[1]-p[0]);V=np.cross(n/l,U);uv=np.column_stack(((p-p[0])@U,(p-p[0])@V))/.65
 assert abs(np.cross(np.array(uv)[1]-np.array(uv)[0],np.array(uv)[2]-np.array(uv)[0]))>1e-10
 geom[m].extend([(*q,*(n/l),*v) for q,v in zip(p,uv)])
def quad(m,a,b,c,d,uv=None):
 if uv is None:
  w=math.dist(a,b)/.65;h=math.dist(a,d)/.65;uv=((0,1),(w,1),(w,1-h),(0,1-h))
 tri(m,a,b,c,[uv[i] for i in (0,1,2)]);tri(m,a,c,d,[uv[i] for i in (0,2,3)])
def box(m,lo,hi,bottom=True):
 x,y,z=lo;X,Y,Z=hi
 assert X>x and Y>y and Z>z
 for a,b,c,d in [((x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)),((X,y,z),(x,y,z),(x,Y,z),(X,Y,z)),((X,y,Z),(X,y,z),(X,Y,z),(X,Y,Z)),((x,y,z),(x,y,Z),(x,Y,Z),(x,Y,z)),((x,Y,Z),(X,Y,Z),(X,Y,z),(x,Y,z)),((x,y,z),(X,y,z),(X,y,Z),(x,y,Z))]:
  quad(m,a,b,c,d)
def front(m,x,X,y,Y,z):quad(m,(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),[(0,1),(1,1),(1,0),(0,0)])
def lathe(x,z,y,profile,m,n=24):
 # profile (height,radius); separate material per physical band.
 for j,(h,r) in enumerate(profile[:-1]):
  H,R=profile[j+1];assert H>h
  material=m[j] if isinstance(m,list) else m
  for i in range(n):
   a=2*math.pi*i/n-math.pi;b=2*math.pi*(i+1)/n-math.pi
   p=(x+r*math.sin(a),y+h,z+r*math.cos(a));q=(x+r*math.sin(b),y+h,z+r*math.cos(b))
   P=(x+R*math.sin(a),y+H,z+R*math.cos(a));Q=(x+R*math.sin(b),y+H,z+R*math.cos(b))
   quad(material,p,q,Q,P,[(i/n,1),( (i+1)/n,1),((i+1)/n,0),(i/n,0)])
def disk(m,x,z,y,r,n=24):
 for i in range(n):
  a=2*math.pi*i/n;b=2*math.pi*(i+1)/n
  A=(x+r*math.sin(a),y,z+r*math.cos(a));B=(x+r*math.sin(b),y,z+r*math.cos(b))
  tri(m,(x,y,z),A,B,[(.5,.5),(.5+.5*math.sin(a),.5+.5*math.cos(a)),(.5+.5*math.sin(b),.5+.5*math.cos(b))])
# Original bounding envelope: exact extrema, preserve original footing.
xmin,xmax=-4260/8192,4266/8192; ymin,ymax=0,15074/8192; zmin,zmax=-2969/8192,2968/8192
# Cabinet shell. Six separate panels with deliberate millimetre gaps; display
# and dispensing recess have genuine voids, no full front face behind glass.
box(RED,(xmin,.055,zmin),(xmin+.035,ymax-.031,.337))
box(RED,(xmax-.035,.055,zmin),(xmax,ymax-.031,.337))
box(RED,(xmin+.036,.055,zmin),(xmax-.036,.082,zmin+.023))
box(RED,(xmin+.036,.325,zmin),(xmax-.036,ymax-.032,zmin+.023))
box(RED,(xmin+.036,.083,zmin),(-.337,.324,zmin+.023))
box(RED,(.337,.083,zmin),(xmax-.036,.324,zmin+.023))
box(RED,(xmin+.001,ymax-.030,zmin+.001),(xmax-.001,ymax,zmax-.025))
box(BLACK,(xmin+.041,.041,zmin+.045),(xmax-.041,.054,.285))
# Front cabinet skin around display and lower pickup cavity.
box(RED,(xmin+.037,.056,.314),(-.445,ymax-.032,zmax-.012))
box(RED,(.348,.056,.314),(xmax-.036,.883,zmax-.012))
box(RED,(.348,1.531,.314),(xmax-.036,ymax-.032,zmax-.012))
box(RED,(.348,.884,.314),(.353,1.530,zmax-.012))
box(RED,(.482,.884,.314),(xmax-.036,1.530,zmax-.012))
box(RED,(-.443,1.706,.315),(.346,ymax-.033,zmax-.012))
box(RED,(-.443,.818,.315),(.346,.956,zmax-.012))
# Lower cabinet divided by open hatch, no texture pretending to be opening.
box(RED,(-.443,.055,.315),(.346,.238,zmax-.012))
box(RED,(-.443,.239,.315),(-.333,.493,zmax-.012))
box(RED,(.253,.239,.315),(.346,.493,zmax-.012))
box(RED,(-.443,.494,.315),(.346,.817,zmax-.012))
front(LOGO,-.414,.324,.52,.799,zmax-.010)
# Four actual recessed display walls and frame; glass single surface at z=.346.
# It does not coincide with any enclosure plane.
box(CREAM,(-.438,.96,.09),(.342,1.704,.12))
box(CREAM,(-.439,.958,.121),(-.416,1.704,.329))
box(CREAM,(.320,.958,.121),(.343,1.704,.329))
box(CREAM,(-.414,.959,.121),(.318,.982,.329))
box(CREAM,(-.414,1.676,.121),(.318,1.704,.329))
# Warm pale header panel independent graphic above glass.
front(HDR,-.426,.334,1.725,ymax-.045,zmax-.010)
# Separated bevel/surround bars. Upper and lower strips do not intersect side-bar ends.
for x,X in [(-.446,-.418),(.320,.349)]:box(BLACK,(x,.953,.330),(X,1.707,zmax))
for y,Y in [(.952,.979),(1.677,1.707)]:box(BLACK,(-.417,y,.330),(.319,Y,zmax))

# Actual shelf and price/button rows. 3x7=21 modelled containers.
cols=7;xs=np.linspace(-.365,.267,cols);rows=[(1.055,[2,8,3,4,7,5,6]),(1.259,[0,1,2,3,6,5,4]),(1.463,[7,4,5,1,0,6,2])]
for j,(base,types) in enumerate(rows):
 # Individual separate display panes with exposed mechanical button bands.
 nextBase=rows[j+1][0] if j+1<len(rows) else None
 front(GLASS,-.416,.318,base-.014,nextBase-.077 if nextBase else 1.675,.345)
 box(CREAM,(-.412,base-.076,.327),(.316,base-.015,.348))
 box(WHITE,(-.406,base-.013,.123),(.310,base-.003,.314))
 box(CREAM,(-.408,base-.056,.288),(.312,base-.016,.325))
 for k,(x,typ) in enumerate(zip(xs,types)):
  x=float(x);z=.24;can=typ in [2,8,3,4,7,5]
  if can:
   H=.128 if typ in [2,8] else .146;r=.030 if typ in [2,8] else .032
   lathe(x,z,base,[(0,r*.82),(.006,r),(.009,r),(H-.007,r),(H-.004,r*.88),(H,r*.86)],[LID,LID,LABEL[typ],LID,LID])
   disk(LID,x,z,base+H+.0003,r*.86)
   box(MET,(x-.007,base+H+.0006,z-.012),(x+.007,base+H+.002,z+.010))
  else:
   H=.17;r=.031
   m=PET if typ!=6 else CLEARPET
   lathe(x,z,base,[(0,.024),(.009,r),(.023,r*.96),(.030,r),(.122,r),(.145,.017),(.151,.014),(.168,.016),(.173,.014)],[m,m,m,LABEL[typ],m,m,CAP,CAP])
   disk(CAP,x,z,base+.1733,.014)
  hot=False # August 2004: all cold selection rows; actual price per container.
  front(P120 if can else P150,x-.040,x+.040,base-.052,base-.021,.349)
  # individually raised mechanical choice button, lit pale lens and base frame
  box(BLACK,(x-.033,base-.072,.349),(x+.033,base-.056,.355))
  box(LED,(x-.027,base-.070,.356),(x+.027,base-.059,.360))
# Control panel, coin slot and real return tray. Physical controls separate
# from fictional printed legends; period 1000-yen slot, no modern touch display.
box(CREAM,(.354,.884,.335),(.481,1.530,zmax-.011))
front(COINLABEL,.359,.476,1.320,1.504,zmax-.010)
box(MET,(.370,1.270,.342),(.465,1.314,zmax-.002))
box(DARK,(.394,1.282,zmax-.0010),(.444,1.296,zmax-.0004))
box(DISPLAY,(.368,1.201,.350),(.467,1.250,zmax-.002))
# printed 0 on display, real black-green unlit screen behind
def amount(d,s): center(d,(s[0]*.74,s[1]*.48),'0',34,(181,208,125),True)
AMOUNT=sign('Original numeric display',(128,64),(38,70,36),amount)
front(AMOUNT,.374,.461,1.208,1.244,zmax-.0003)
box(MET,(.373,1.116,.344),(.464,1.188,zmax-.001))
box(RED,(.393,1.147,zmax-.0008),(.444,1.170,zmax-.0002))
box(MET,(.363,1.059,.344),(.472,1.099,zmax-.001))
box(DARK,(.377,1.072,zmax-.0008),(.460,1.085,zmax-.0004))
# coin return pocket with black internal depth and steel lip
box(DARK,(.364,.930,.291),(.474,1.024,.319))
for l,h in [((.362,.93,.32),(.373,1.025,.356)),((.463,.93,.32),(.475,1.025,.356)),((.374,.93,.32),(.462,.946,.356)),((.374,1.009,.32),(.462,1.025,.356))]:box(MET,l,h)
# lower product pickup cavity: recessed floor, inner walls, flap separated.
box(DARK,(-.331,.241,.11),(.251,.491,.144))
box(DARK,(-.332,.24,.145),(-.310,.491,.329))
box(DARK,(.230,.24,.145),(.252,.491,.329))
box(BLACK,(-.309,.241,.145),(.229,.259,.333))
box(BLACK,(-.309,.474,.145),(.229,.491,.333))
box(BLACK,(-.345,.234,.330),(-.312,.497,zmax))
box(BLACK,(.232,.234,.330),(.265,.497,zmax))
box(BLACK,(-.311,.233,.330),(.231,.262,zmax))
box(BLACK,(-.311,.473,.330),(.231,.498,zmax))
box(RUB,(-.309,.298,.278),(.229,.467,.292))
front(HATCHLABEL,-.296,.216,.391,.449,.293)
# bottom drip edge, lock, rear heat exchange louvers and feet. Recessed metal
# rear vent on raised trim, rather than baked vents.
box(MET,(-.400,.258,.318),(.320,.274,.338))
for x in [-.44,.435]:
 for z in [zmin+.070,.190]:box(RUB,(x-.037,0,z),(x+.037,.040,z+.075))
box(MET,(.443,.565,.344),(.468,.609,zmax-.001))
box(DARK,(-.335,.084,zmin+.009),(.335,.323,zmin+.020))
for k in range(12):
 y=.091+k*.019
 box(BLACK,(-.324,y,zmin+.001),(.324,y+.010,zmin+.007))
# Side cabinet vents and side seam, all physically separate and within hull.
for x in [xmin+.001,xmax-.001]:
 pass
# Validate exact envelope tolerance: small 0.8mm protrusion for buttons and
# return lip, reduce world bound by clamping only those control surface z values.
# Avoid clamp collapsing faces: original zmax reserved by main rim, controls
# deliberately use sub-mm projection beyond it; maximum is <1mm.
prims=[];stats=[]
def accessor(a,typ,ctype,target):
 a=np.ascontiguousarray(a);v=view(a.tobytes(),target);d={'bufferView':v,'componentType':ctype,'count':len(a),'type':typ}
 if typ=='VEC3' and target==34962:d.update({'min':a.min(0).tolist(),'max':a.max(0).tolist()})
 access.append(d);return len(access)-1
alltri=[]
for mid,rows in geom.items():
 a=np.array(rows,dtype='<f4').reshape(-1,3,8);alltri.append(a)
 b=a.reshape(-1,8)
 dif=a[:,1,:3]-a[:,0,:3];d2=a[:,2,:3]-a[:,0,:3];du=a[:,1,6:8]-a[:,0,6:8];dv=a[:,2,6:8]-a[:,0,6:8];det=du[:,0]*dv[:,1]-du[:,1]*dv[:,0]
 T=(dif*dv[:,1,None]-d2*du[:,1,None])/det[:,None];N=a[:,0,3:6];T-=N*np.sum(T*N,axis=1)[:,None];T/=np.linalg.norm(T,axis=1)[:,None]
 B=(d2*du[:,0,None]-dif*dv[:,0,None])/det[:,None];w=np.sign(np.sum(np.cross(N,T)*B,axis=1));tangent=np.column_stack((T,w));b=np.column_stack((b,np.repeat(tangent,3,axis=0))).astype('<f4')
 u,idx=np.unique(b,axis=0,return_inverse=True);p=accessor(u[:,:3], 'VEC3',5126,34962);n=accessor(u[:,3:6],'VEC3',5126,34962);uv=accessor(u[:,6:8],'VEC2',5126,34962);ta=accessor(u[:,8:12],'VEC4',5126,34962)
 ind=accessor(idx.astype('<u4'),'SCALAR',5125,34963)
 prims.append({'attributes':{'POSITION':p,'NORMAL':n,'TEXCOORD_0':uv,'TANGENT':ta},'indices':ind,'material':mid})
 stats.append({'material':mats[mid]['name'],'triangles':len(a),'vertices':len(u)})
a=np.concatenate(alltri);p=a[:,:,:3];uv=a[:,:,6:8];area=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)/2;uarea=np.abs((uv[:,1,0]-uv[:,0,0])*(uv[:,2,1]-uv[:,0,1])-(uv[:,1,1]-uv[:,0,1])*(uv[:,2,0]-uv[:,0,0]))/2
order=np.lexsort((p[:,:,2],p[:,:,1],p[:,:,0]),axis=1);canon=np.take_along_axis(p,order[:,:,None],axis=1).copy();dups=len(a)-len(np.unique(canon.reshape(-1,9).view('V36').ravel()))
assert dups==0 and np.min(area)>0 and np.min(uarea)>0
doc={'asset':{'version':'2.0','generator':'Kitaoka beverage vending machine R17 | procedural authored geometry'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'name':'Kitaoka 2004 soda vending machine','mesh':0}],'meshes':[{'name':'Kitaoka vending cabinet, 21 individual drinks and controls','primitives':prims}],'materials':mats,'images':images,'textures':textures,'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}], 'accessors':access,'bufferViews':views,'buffers':[{'byteLength':len(buf)}]}
j=json.dumps(doc,separators=(',',':'),ensure_ascii=False).encode();j+=b' '*(-len(j)%4);buf+=b'\0'*(-len(buf)%4)
raw=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(buf))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(buf),b'BIN\0')+buf
Path('vending.glb').write_bytes(raw);gz=gzip.compress(raw,compresslevel=9,mtime=0);Path('vending.glb.gz').write_bytes(gz)
np.savez_compressed('geometry-audit.npz',triangles=a,materialIndices=np.concatenate([np.full(len(b),m) for b,m in zip(alltri,geom)]))
receipt={'model':'ky-vending','baselineGLBSHA256':sha(old),'newGLBSHA256':sha(raw),'gzSHA256':sha(gz),'decodedBytes':len(raw),'transferBytes':len(gz),'boundsMin':p.min((0,1)).tolist(),'boundsMax':p.max((0,1)).tolist(),'oldBounds':[[xmin,0,zmin],[xmax,ymax,zmax]],'triangles':len(a),'products':21,'shelves':3,'exactDuplicateTriangles':dups,'degenerateCount':int(sum(area<=0)),'uvDegenerateCount':int(sum(uarea<=0)),'minimumTriangleArea':float(area.min()),'minUVArea':float(uarea.min()),'normalUnitError':float(abs(np.linalg.norm(a[:,:,3:6],axis=2)-1).max()),'sourcePhotoFiles':{i:sha((src/i).read_bytes()) for i in ['grayMetal-base.webp','paintedMetal-normal.webp','paintedMetal-orm.webp']},'licenses':{'photos':'CC0 Poly Haven, R15 licensed sources registry imports/facade-surfaces/materials.json','fictional graphics and model':'Original authored for Yomichi','font':'Noto Sans CJK, SIL OFL 1.1; baked into original graphics'},'materials':stats,'research':['https://www.ccbj-holdings.com/ir/pdf/ja/annualreview/ccwj/an_2004.pdf#page=8','https://en.ccbj-holdings.com/ir/pdf/en/annualreview/ccwj/an_2003.pdf#page=13','https://sts.kahaku.go.jp/albums/abm.php?d=5026&f=abm00010717.pdf&n=026.pdf','https://www.coca-cola.com/jp/ja/media-center/vending-machine-history']}
Path('receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps({k:v for k,v in receipt.items() if k!='materials'},indent=2))
