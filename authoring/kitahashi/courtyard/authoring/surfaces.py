"""Civil courtyard ground, trimmed to the actual parcel; both paths use the footprint's measured clearance.
All visible aggregate/earth comes from credited CC0 material scans. Tiny relief samples the very same scanned displacement; no painted contact shadow.
"""
from pathlib import Path
import json,sys,numpy as np,math,io
from scipy import spatial,interpolate,ndimage
from matplotlib.path import Path as Polygon
from PIL import Image,ImageDraw,ImageFont
from layout import route,land
from glbutil import GLB, texture, font
P=Path(__file__).resolve().parent;O=P/'out/assets/courtyard';S=P/'source'
C=Path(sys.argv[1])if len(sys.argv)>1 else P/'source/scans'
def tex(o,img,key,dim,quality=88):
 if isinstance(img,Path):img=Image.open(img)
 b,mime=texture(img.copy(),dim,False,quality);return {'index':o.tex(b,mime,key)}
def field(i,x,z,period,off,angle):
 h,w=i.shape[:2];u=(x*np.cos(angle)+z*np.sin(angle))/period+off[0];v=(-x*np.sin(angle)+z*np.cos(angle))/period+off[1]
 return i[np.asarray(np.floor((v%1)*h),int)%h,np.asarray(np.floor((u%1)*w),int)%w]
def mk_terrain():
 o=GLB();gdiff=Image.open(S/'gravel_Diffuse.jpg');gd=np.asarray(Image.open(S/'gravel_Displacement.jpg').convert('L'),float)/255
 # Distinct survey-scale photographic phases with a continuous low-frequency blend across the soil. Only macro colour uses a baked UV1; native UV0 remains metric for the fine roughness/normal/ambient maps.
 lo=np.array([10.6,5.5]);hi=np.array([23.0,14.9]); H,W=1408,1792
 v,u=np.mgrid[0:H,0:W];xx=lo[0]+u/(W-1)*(hi[0]-lo[0]);zz=lo[1]+v/(H-1)*(hi[1]-lo[1]);so=np.asarray(Image.open(C/'brown_mud_03_diff.jpg').convert('RGB'));g=np.asarray(gdiff.convert('RGB'));wgt=np.clip(.47+.32*np.cos(xx*.94+zz*.67)+.21*np.cos(zz*1.67-xx*.38),0,1)[...,None]
 s1=field(so,xx,zz,1.12,[.23,.52],.28).astype('f');s2=field(so,xx,zz,1.65,[.91,.08],-1.4).astype('f');gr=field(g,xx,zz,1.42,[.33,.77],.24).astype('f')
 # Gravel intrusions near the path and the rear of the shop, rather than a uniformly tiled lawn.
 mid=spatial.cKDTree(np.array(route)[5:21]);ds=mid.query(np.c_[xx.ravel(),zz.ravel()])[0].reshape(H,W);mix=(.26*np.exp(-ds*.65)+.065*wgt[...,0])[...,None]
 soil=Image.fromarray(np.uint8(np.clip((s1*wgt+s2*(1-wgt))*(1-mix)+gr*mix,0,255)),'RGB')
 sl_base=tex(o,soil,'Real brown earth and pebble soil across actual parcel',1792);sl_base['texCoord']=1
 sl_n=tex(o,C/'brown_mud_03_nor_gl.jpg','Brown mud OpenGL normal',768);sl_arm=tex(o,C/'brown_mud_03_arm.jpg','Brown mud AO rough metal',768)
 g_base=tex(o,gdiff,'Tracked gravel diffuse',1024);g_arm=tex(o,S/'gravel_arm.jpg','Gravel AO rough metal',768);g_n=tex(o,S/'gravel_nor_gl.jpg','Gravel OpenGL normal',768)
 o.d['materials']=[{'name':'Deposited soil, historically planted court','pbrMetallicRoughness':{'baseColorTexture':sl_base,'roughnessFactor':1,'metallicFactor':0.,'metallicRoughnessTexture':sl_arm},'normalTexture':{**sl_n,'scale':.65},'occlusionTexture':{**sl_arm,'strength':.65}},{'name':'Walkable tamped gravel','pbrMetallicRoughness':{'baseColorTexture':g_base,'roughnessFactor':1,'metallicFactor':0.,'metallicRoughnessTexture':g_arm},'normalTexture':{**g_n,'scale':.55},'occlusionTexture':{**g_arm,'strength':.65}}]
 def elevation(p):return .029+.004*np.sin(p[:,0]*.51)+.003*np.cos(p[:,1]*.75)+.012*field(gd,p[:,0],p[:,1],1.85,[.22,.53],.28)
 def block(p,y,indices,idx,uv0,uv1):
  vertices=np.column_stack([p[:,0],y,p[:,1]]);ti=np.array(indices).reshape(-1,3);cross=np.cross(vertices[ti[:,1]]-vertices[ti[:,0]],vertices[ti[:,2]]-vertices[ti[:,0]]);down=cross[:,1]<0;ti[down]=ti[down][:,[0,2,1]];fac=np.cross(vertices[ti[:,1]]-vertices[ti[:,0]],vertices[ti[:,2]]-vertices[ti[:,0]]);nn=np.full_like(vertices,0.);[np.add.at(nn,ti[:,j],fac)for j in range(3)];nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-8);return o.prim({'POSITION':[vertices],'NORMAL':[nn],'TEXCOORD_0':[uv0],'TEXCOORD_1':[uv1],'idx':[ti.ravel()]},idx)
 poly=np.asarray(land);rim=[]
 for a,b in zip(poly,np.roll(poly,-1,axis=0)):
  n=math.ceil(np.linalg.norm(b-a)/.38);rim.extend(a+(b-a)*t for t in np.arange(n)/n)
 rng=np.random.default_rng(200408);x,z=np.meshgrid(np.arange(10.93,22.8,.38),np.arange(5.95,14.03,.38));p=np.c_[x.ravel(),z.ravel()];p+=rng.uniform(-.11,.11,p.shape);inside=Polygon(poly);p=p[inside.contains_points(p,radius=-.05)];p=np.vstack([np.array(rim),p]);tr=spatial.Delaunay(p).simplices; keep=inside.contains_points(p[tr].mean(1),radius=.004)
 for a,b in [(0,1),(1,2),(2,0)]:keep &= inside.contains_points((p[tr[:,a]]+p[tr[:,b]])*.5,radius=.005)
 tr=tr[keep];pr=[block(p,elevation(p),tr,0,p/1.19,(p-lo)/(hi-lo))]
 # Sloped, uneven limit, rather than a floating cardboard cutout.
 def skirts(edge,ys,base,mat):
  ep=np.array(edge);loy=np.minimum(ys-.14,base);verts=[];n=[];uv=[];tri=[]
  for k in range(len(ep)):
   i=(k+1)%len(ep);p0,p1=ep[k],ep[i];d=p1-p0;L=np.linalg.norm(d)
   if L<.00001:continue
   nn=np.array([d[1],0,-d[0]])/L;ii=len(verts);verts.extend([[p0[0],ys[k],p0[1]],[p0[0],loy[k],p0[1]],[p1[0],loy[i],p1[1]],[p1[0],ys[i],p1[1]]]);n.extend([nn]*4);uv.extend([[0,0],[0,.14],[L,.14],[L,0]]);tri.extend([ii,ii+1,ii+2,ii,ii+2,ii+3])
  vv=np.array(verts);return o.prim({'POSITION':[vv],'NORMAL':[np.array(n)],'TEXCOORD_0':[np.array(uv)],'TEXCOORD_1':[(vv[:,[0,2]]-lo)/(hi-lo)],'idx':[np.array(tri)]},mat)
 pr.append(skirts(rim,elevation(np.array(rim)),-.22,0))
 # The lane turns tightly behind the real neighborhood map; stop mouth surfaces at the curb.
 r=np.array([[12.50,21.32],*route[3:-1],[21.45,21.55]]);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(r,axis=0),axis=1))];ls=np.linspace(0,s[-1],int(s[-1]/.13)+1);c=interpolate.PchipInterpolator(s,r,axis=0)(ls);t=np.gradient(c,axis=0);t/=np.linalg.norm(t,axis=1)[:,None];ort=np.c_[-t[:,1],t[:,0]];clear=np.load(P/'clearance.npy');limit=clear[np.clip(((c[:,1]-4)*80).astype(int),0,clear.shape[0]-1),np.clip(((c[:,0]-9)*80).astype(int),0,clear.shape[1]-1)]
 wid=np.minimum(.75+.13*np.sin(ls*.68)+.05*np.cos(ls*1.11),np.maximum(.265,limit-.068));ww=np.array([-1,-.63,-.2,.22,.62,1]);ep=c[:,None,:]+ort[:,None,:]*wid[:,None,None]*ww[None,:,None];v=ep.reshape(-1,2);tt=np.tile(ww,len(c));height=elevation(v)+.029+.009*(1-tt*tt)
 # Outside the soil parcel follow the threshold and pavement with tapered crown and submerged edge.
 height+=np.maximum(0,np.clip((v[:,1]-19.6)/1.8,0,1))*.029;height-=.018*np.maximum(0,(np.abs(tt)-.62)/.38)
 tri=[];N=len(ww)
 for i in range(len(c)-1):
  for k in range(N-1):e=i*N+k;tri.extend([[e,e+1,e+N+1],[e,e+N+1,e+N]])
 uv=np.c_[.7+(np.tile(ww,len(c))+1)*np.repeat(wid,len(ww))/1.31,.37+np.repeat(ls,N)/1.31];pr.append(block(v,height,np.array(tri),1,uv,(v-lo)/(hi-lo)));edge=np.vstack([ep[:,0],ep[::-1,-1]]);ys=np.r_[height[0::N],height[(N-1)::N][::-1]];pr.append(skirts(edge,ys,-.12,1))
 (P/'out/contact-samples.json').write_text(json.dumps([[round(float(x),4),round(float(z),4),round(float(w),4)] for (x,z),w in zip(c,wid)],separators=(',',':')));o.write(O/'ground.glb',pr);(P/'out/footprint-metrics.json').write_text(json.dumps({'pathMeters':round(float(s[-1]),3),'loopStreetToStreetMeters':round(float(np.linalg.norm(np.diff(np.array(route),axis=0),axis=1).sum()),3),'minimumWallClearanceCenter':round(float(limit.min()),4),'actualRadius':.21,'groundTris':sum(o.d['accessors'][g['indices']]['count']//3 for g in pr),'soilPolygon':land},indent=2))
def boards():
 # Artwork is a new paper insert fitted exactly inside the source NTB_Face; board/frame and bolts remain actual purchased/free geometry.
 for name,inside in [('notice-inside',True),('notice-outside',False)]:
  o=GLB();im=Image.new('RGB',(1024,648),'#e5dfc8');d=ImageDraw.Draw(im);d.rectangle((15,15,1008,632),outline='#667558',width=6);d.rectangle((31,29,993,159),fill='#486b51');d.text((512,92),'北橋　共同花壇',font=font(84,True),anchor='mm',fill='#fbf6db')
  d.text((505,230),'八月の水やり当番' if inside else '花の小道　↑',font=font(67,True),fill='#4a453c',anchor='mm')
  if inside:
   for i,(k,val) in enumerate([('火曜日','森 家'),('水曜日','伊藤家'),('木曜日','花屋')]):
    y=302+i*58;d.line((135,y+48,869,y+48),fill='#a8a388',width=2);d.text((170,y),k,font=font(37),fill='#575144');d.text((550,y),val,font=font(37),fill='#625e4f')
  else:
   d.text((510,340),'路地を抜けて、木陰のベンチへ。',font=font(35),fill='#4e5647',anchor='mm');d.text((510,421),'通り抜けできます',font=font(43),fill='#5a604f',anchor='mm')
  d.text((93,566),'北橋町内会　　平成十六年八月',font=font(29),fill='#645f4a');tx=tex(o,im,name,900);o.d['materials']=[{'name':'Fitted paper behind glass, dated 2004','pbrMetallicRoughness':{'baseColorTexture':tx,'metallicFactor':0.,'roughnessFactor':.83}}]
  v=np.array([[-.438,1.020,.0557],[.438,1.020,.0557],[.438,1.581,.0557],[-.438,1.581,.0557]]);pr=o.prim({'POSITION':[v],'NORMAL':[np.tile([0.,0.,1.],(4,1))],'TEXCOORD_0':[np.array([[0,1],[1,1],[1,0],[0,0]])],'idx':[np.array([0,1,2,0,2,3])]},0);o.write(O/(name+'.glb'),[pr])
if __name__=='__main__':mk_terrain();boards()
