"""Y-up geometry export. A different scaffold is authored for each retained trunk; growth constrained by roofs.
Every leafy shoot has four noncoplanar faces on two axes; actual geometric individual leaves line the ends.
Metres. No camera billboards, no trunk/shadow baked into leaf albedo. Reproducible, versionable source.
"""
import numpy as np, math as m,random,json,time,collections,argparse
from pathlib import Path
P=Path(__file__).resolve().parent.parent
R=np.array; UP=R([0.,1.,0.]); X=R([1.,0.,0.]); Z=R([0.,0.,1.]);G=[];C=[];FX=[]; rng=random.Random(8397)
FUSED=[]
rnd=lambda a,b:rng.uniform(a,b);V=lambda x,y,z:R([x,y,z],float)
def unit(v): return v/max(1e-8,float(np.linalg.norm(v)))
def rndv(amp=1):return V(rnd(-amp,amp),rnd(-amp,amp),rnd(-amp,amp))
def rvec(v):return np.around(v,5).tolist()
def face(v,col,name,uv,role):
    e=np.cross(v[1]-v[0],v[3]-v[0]); n=unit(e); 
    if np.dot(n,n)<.5:return
    G.append([[rvec(p) for p in v],rvec(n),col,name,[[round(float(u),5),round(float(v),5)] for u,v in uv],role])
def tube(pts,radii,n,name,role=186,color=0x877b69,phase=None):
    phase=rnd(0,6.28) if phase is None else phase
    if name.endswith(' | bark') and radii[0]>.049:
        # Unite trunk, roots and major branch forks into continuous wood, not crossing cylinders.
        cut=next((ii for ii,r in enumerate(radii) if r<.039 and ii>=1),len(radii))
        end=min(len(pts),cut+1);FUSED.append((pts[:end],radii[:end]))
        if cut>=len(pts)-1:return
        # A thin distal twig starts inside the SDF, not on a visible free cut.
        st=max(0,cut-1);pts=pts[st:];radii=radii[st:]
    vv=0.;prev=None; ax=None;wUV=2*m.pi*radii[0]/1.6
    for k,(pt,rad) in enumerate(zip(pts,radii)):
        tg=unit(pts[min(k+1,len(pts)-1)]-pts[max(0,k-1)])
        if ax is None:ax=unit(np.cross(tg,Z if abs(tg[2])<.84 else X))
        else:ax=unit(ax-np.dot(ax,tg)*tg)
        az=unit(np.cross(tg,ax)); ring=[]
        for j in range(n):
            a=phase+2*m.pi*j/n; rr=rad*(1.+.055*m.cos(3*a+phase)+.032*m.sin(5*a+phase))
            ring.append(pt+rr*(ax*m.cos(a)+az*m.sin(a)))
        if prev is not None:
            dv=float(np.linalg.norm(pt-pts[k-1]))/1.6
            for j in range(n):
                j2=(j+1)%n;u0=j*wUV/n;u1=(j+1)*wUV/n
                face([prev[j],prev[j2],ring[j2],ring[j]],color,name,[(u0,vv),(u1,vv),(u1,vv+dv),(u0,vv+dv)],role)
            vv+=dv
        prev=ring
    if radii[-1]>.024:
        for j in range(1,n-1):face([prev[0],prev[j],prev[j+1],prev[j+1]],color,name,[(0,0),(1,0),(1,1),(0,.001)],role)
def curve(a,b,bend,n=4):
    return [a*(1-q)+b*q+bend*m.sin(m.pi*q) for q in np.linspace(0,1,n)]
def move(poly,t):
    t=np.clip(t,.0,.999999);i=int(t*(len(poly)-1));a=t*(len(poly)-1)-i;return poly[i]*(1-a)+poly[i+1]*a
def leaf(p,axis,L,W,bias,role,name,tile=None,roll=0,col=0xffffff,midseg=True):
    ax=unit(axis); across=unit(np.cross(ax,UP if abs(ax[1])<.88 else Z))
    nr=unit(np.cross(across,ax));
    if nr[1]<0:nr=-nr
    ac=unit(across*m.cos(roll)+nr*m.sin(roll));nr=unit(np.cross(ac,ax)); 
    if nr[1]<0:nr=-nr
    # Half lengths and across-rachis fold keep the leaf in three dimensions, independent of camera.
    # Both edges lie in a single continuous field near connected petiole.
    j=rng.randrange(4) if tile is None else tile; multi=role in (180,182)
    def vertex(u,t):
        width=(u-.5)*W;return p+ax*t*L + ac*(width*(1+.10*t)) +(-UP*.58+nr*.42)*bias*(t*t)*L + nr*(abs(u-.5)*W*(.16+.14*t)) + ac*(.025*L*m.sin(m.pi*t))
    def uv(u,t):
        return ((j%2+u*.994+.003)*.5,(j//2+(1-t)*.994+.003)*.5) if multi else (.002+.996*u,.002+.996*(1-t))
    ss=[0.,.54,1.] if midseg else [0.,1.]
    for t,v in zip(ss,ss[1:]):
        for u,w in ((0,.5),(.5,1)):
            face([vertex(u,t),vertex(w,t),vertex(w,v),vertex(u,v)],col,name,[uv(u,t),uv(w,t),uv(w,v),uv(u,v)],role)
# Each principal arm: angle across/along street (0=+X, 90=+Z), endpoint horizontal spread and relative height.
# At retained root positions, cherry crowns spread with low sweeps, keyaki rises in unequal vase leaders.
trees=[
(-3.23,4.33,'sakura',6.35,.224,1.70,[(6,2.45,.70),(67,2.20,.86),(132,1.92,.72),(201,1.83,.91),(259,2.48,.82),(323,1.72,1.),(18,.72,1.05)]),
(-2.83,-4.20,'keyaki',6.92,.187,1.99,[(33,1.98,.89),(101,1.88,.82),(162,1.4,.95),(242,2.05,.84),(307,1.80,.99),(347,.68,1.01)]),
(-2.94,-9.73,'sakura',6.07,.244,1.46,[(1,2.39,.71),(82,1.84,.87),(150,1.62,.94),(216,1.27,.74),(279,2.38,.83),(318,1.65,1.00)]),
(2.78,-7.24,'keyaki',7.28,.17,2.29,[(24,1.22,.88),(99,1.84,.91),(160,1.98,.79),(194,1.73,.96),(255,1.67,.86),(323,1.44,.97),(185,.62,1.02)]),
(3.37,-10.75,'sakura',5.62,.24,1.63,[(41,.98,.91),(94,1.67,.84),(164,1.90,.70),(225,1.78,.86),(290,1.27,.72),(181,.91,1.04)]),
(3.57,-16.83,'keyaki',7.06,.213,1.70,[(7,1.15,.90),(73,2.28,.82),(126,2.08,.93),(185,1.82,.80),(248,2.08,.94),(309,1.22,.87),(204,.56,1.05)]),
(-4.19,-20.48,'sakura',6.71,.178,2.01,[(16,2.68,.77),(69,1.75,.89),(144,1.34,.96),(211,1.71,.82),(275,2.01,.91),(336,1.20,1.00)])]
counts={}
def make_tree(i,tr):
    x,z,sp,h,rad,first,arms=tr; root=V(x,.057,z); sign=1 if x>0 else -1; start=len(G); base=f'Aug04 {i} {sp}'; bark=base+' | bark';can=base+' | foliate shoots';ln=base+' | sun leaves'
    # Permit full street-facing canopy; softly redirect back-facing shoots beside nearby façades.
    # Constraints are smooth (not a clipped flat plane) and loosen above lower eaves.
    building_clear=[1.22,.93,1.18,.83,1.10,1.20,.92][i]
    def fit(q):
        q=q.copy();d=(q[0]-x)*sign
        if d>.25:
            lim=building_clear+.25*max(0.,float(q[1]-4.65));cl=lim*(1.-m.exp(-(d-.25)/lim))
            q[2]+=.19*(d-.25-cl)*(1 if q[2]>z else -1);q[0]=x+sign*(.25+cl)
        if i==4 and q[1]>1.8:
            # The laundry's 3.12m concrete cheek at (3.385,-9.83) requires an upwards crown fork.
            q[1]+=.69*m.exp(-((q[0]-3.39)/.92)**2-((q[2]+9.83)/.75)**2-((q[1]-2.98)/1.30)**2)
        return q
    def shape(poly):return [fit(p) for p in poly]
    lean=V(rnd(-.13,.13)-sign*.15,0,rnd(-.28,.28)); ctr=root+UP*first+lean; hub=ctr+UP*.82+lean*.6
    trunk=[root,root+lean*.055+UP*.20,root+lean*.24+UP*(first*.48),ctr,hub,hub+lean*.40+UP*.49]
    tube(trunk,[rad*1.36,rad*1.01,rad*.88,rad*.79,rad*.42,rad*.075],11,bark)
    # Buttress flare tapers back into a real soil/wood contact, separately modelled.
    for j in range(5):
        angle=j*1.31+rnd(-.18,.18);d=V(m.cos(angle),0,m.sin(angle));b=root+UP*.25+d*rad*.30
        t=root+d*rad*rnd(1.8,2.25);t[1]=.045
        tube(curve(b,t,UP*.02,3),[rad*.33,rad*.20,.009],5,bark)
    for j,(deg,extent,hh) in enumerate(arms):
        a=m.radians(deg);D=V(m.cos(a),0,m.sin(a));side=V(-D[2],0,D[0]);origin=move(trunk,.50+.077*j);target=root+extent*D+h*hh*UP
        arm=curve(origin,target,side*rnd(-.65,.65)+D*(.40 if sp=='sakura' else -.30)+UP*rnd(-.33,.24),6)
        pu=(1.12,.94,.81,1.01,.76,.72,.67)[j];tube(shape(arm),[rad*pu*k for k in (.46,.38,.278,.191,.113,.038)],8 if j<4 else 7,bark)
        secnum=(6 if j%2==0 else 5)
        for si in range(secnum):
            f=[.265,.415,.56,.70,.83,.955][si]+rnd(-.032,.03);b=move(arm,f)
            theta=a+(1 if si%2 else -1)*rnd(.55,1.40);e=V(m.cos(theta),0,m.sin(theta))
            # distinct voids between principal crowns; tertiary axes do not grow from independent volume points
            if sp=='sakura':shift=e*rnd(.73,1.37)+UP*rnd(.35,1.09)
            else:shift=e*rnd(.52,1.16)+UP*rnd(.76,1.42)
            endpoint=b+shift; seg=curve(b,endpoint,e*.09+side*rnd(-.14,.14)+UP*rnd(.05,.18),4)
            sr=rad*min(.161,.224*(1-.70*f));tube(shape(seg),[sr,sr*.72,sr*.45,sr*.14],5,bark)
            for ti in range(4):
                ft=.36+.158*ti+rnd(-.06,.05);bb=move(seg,ft);delta=theta+(1 if ti%2 else -1)*rnd(.52,1.42);d=V(m.cos(delta),0,m.sin(delta))
                ee=bb+d*rnd(.42,.84)+e*rnd(.16,.43)+UP*rnd(-.08,.46); axis=curve(bb,ee,UP*.075,3)
                tube(shape(axis),[.0126,.0081,.003],4,bark)
                # 4/5 alternate shoots along each tertiary and a shoot at its growing tip.
                nshoots=(5 if sp=='sakura' else 5); ax=unit(ee-bb);sx=unit(np.cross(ax,UP))
                for ss in range(nshoots+1):
                    t=(ss+.47)/(nshoots+.72);p=move(axis,t);ph=(ss%2*2-1)*rnd(.68,1.1)
                    direction=unit(ax*.59 + sx*ph + UP*rnd(-.68,.33)+rndv(.085));L=rnd(.54,.75) if sp=='sakura' else rnd(.50,.69)
                    pf=fit(p);ef=fit(p+direction*L); vec=ef-pf
                    leaf(pf,vec,float(np.linalg.norm(vec)),L*rnd(.70,.94),rnd(.115,.26),180 if sp=='sakura' else 182,can,roll=rnd(-.67,.66))
                # Individual three-dimensional blade pair with tips separate from compound terminal sprays.
                if ti in [1,3]:
                    for ij in range(2):
                        pp=fit(move(axis,.84+.13*ij));tg=unit(ax*.55+sx*(ij*2-1)+UP*rnd(-.68,.22))
                        leaf(pp,tg,rnd(.08,.139) if sp=='sakura' else rnd(.059,.094),rnd(.038,.063),.17,181 if sp=='sakura' else 185,ln,roll=rnd(-.53,.55),midseg=False)
    from fused_wood import shell
    for vv,uvv in shell(FUSED,step=.028,budget=1480):face(vv,0x877b69,bark,uvv,186)
    FUSED.clear();counts[base]=len(G)-start
def fatsia(x,z,y,H,sid):
    root=V(x,y,z);name=f'Aug04 W1 fatsia {sid}';st=[root,root+V(.022,.22*H,.005),root+V(.008,.53*H,.01)]
    tube(st,[.023*H,.018*H,.012*H],6,name+' | stems')
    for j in range(10):
        a=j*2.399+rnd(-.12,.12);dd=V(m.cos(a),0,m.sin(a));size=rnd(.18,.31)*H;t=move(st,rnd(.61,1.));e=t+dd*rnd(.16,.31)*H+UP*rnd(.09,.28)*H
        tube(curve(t,e,UP*.012,3),[.009,.006,.004],4,name+' | stems')
        leaf(e,dd+UP*rnd(-.44,1.28),size,size*rnd(.96,1.12),.16,184,name+' | palmate leaves',roll=rnd(-.36,.37))
def aucuba(x,z,y,H,sid):
    r=V(x,y,z);name=f'Aug04 W1 aoki {sid}'
    for j in range(4):
        a=j*1.57+rnd(-.24,.24);d=V(m.cos(a),0,m.sin(a));p=curve(r,r+UP*rnd(.55,.9)*H+d*rnd(.10,.28)*H,d*.04,4);tube(p,[.013,.011,.008,.003],5,name+' | nodes')
        for n in range(5):
            b=move(p,.16+n*.18)
            for s in (-1,1):
                ph=a+n*1.59+s*1.39;dd=V(m.cos(ph),rnd(-.14,.55),m.sin(ph))
                leaf(b,dd,rnd(.099,.155)*H,rnd(.045,.068)*H,.21,183,name+' | opposite leaves',roll=rnd(-.38,.38))
def material(name,col,rough,**kw):
    return dict(name=name,color=col,roughness=rough,metallic=0,**kw)
def main():
    global rng
    for i,tr in enumerate(trees):rng=random.Random(2267+i*311);make_tree(i,tr)
    rng=random.Random(33721);fatsia(-4.40,3.66,.072,.79,1);aucuba(-4.38,4.43,.072,.63,1);fatsia(-4.40,8.35,.072,.54,2);aucuba(-4.38,7.81,.072,.73,2)
    mats={};names=['Sakura alternate-leaf terminal shoots','Sakura primary blade','Japanese keyaki serrate shoots','Aoki evergreen opposite leaf','Yatsude palmate seven-lobed leaf','Japanese keyaki primary blade']
    for j,(name,col,rou,trans) in enumerate(zip(names,[0x416029,0x42662a,0x4d6f2c,0x355025,0x3e6028,0x4d6a2a],[.56,.55,.64,.46,.5,.62],[.27,.28,.24,.16,.21,.24])):
        n=180+j;mats[n]=material(name,col,rou,cutoff=128/255,alphaCutoff=128/255,twoSided=True,translucency=trans,transmission=trans,metresPerRepeat=1,layer=j,uv='normalized top-left',texture=dict(baseColor=f'materials/{n}-base.png',normal=f'materials/{n}-normal.png',roughness=f'materials/{n}-roughness.png',alpha=f'materials/{n}-alpha.png'))
    mats[186]=material('Sakura bark / physical scan, 1.60 m tile',0x7b685a,.82,metresPerRepeat=1.6,uv='normalized; 1.60m tile',texture=dict(baseColor='materials/sakura_bark_Diffuse.jpg',normal='materials/sakura_bark_nor_gl.jpg',orm='materials/sakura_bark_arm.jpg'))
    rm=[f'R12 tree {i} {kind}' for i in range(7) for kind in ('leaf','branch')]+[f'Tree {i} physical trunk envelope' for i in range(7)]
    # Renderer calibrates face reflectance by mean texture RGB. Preserve the source optical albedo; white per-face would whiten leaves.
    from PIL import Image,ImageStat
    col_by_role={}
    for n in range(180,186):
        img=Image.open(P/'materials'/f'{n}-base.png'); rgb=[round(a) for a in ImageStat.Stat(img.convert('RGB'),mask=img.getchannel('A')).mean]
        col_by_role[n]=(rgb[0]<<16)|(rgb[1]<<8)|rgb[2];mats[n]['color']=col_by_role[n]
    for q in G:
        if q[5] in col_by_role:q[2]=col_by_role[q[5]]
    preservedCuts=[[-3.23,4.33,.475528,.5,4.04,.11],[-2.83,-4.20,.418464,.44,4.41,.11],[-2.94,-9.7299995,.532592,.559999,4.78,.11],[2.78,-7.24,.361402,.38,5.15,.11],[3.37,-10.75,.532592,.56,4.04,.11],[3.57,-16.83,.475528,.5,4.41,.11],[-4.19,-20.4799995,.380422,.400001,4.78,.11]]
    cut=[c+[f'Aug04 retained root collider {i}'] for i,c in enumerate(preservedCuts)]
    data=dict(schema='Yomichi render faces 1',units='metres; Y up',uv='all UV normalized to specific maps; opaque bark repeats; leaf images v=0 at top',geo=G,cut=cut,removeObjects=rm,removeCuts=[],materials=mats,roots=[{'x':t[0],'z':t[1],'species':t[2],'heightGuide':t[3],'retainedCollision':f'Tree {i} physical trunk envelope'} for i,t in enumerate(trees)],counts=counts)
    (P/'gardens.json').write_text(json.dumps(data,separators=(',',':')))
    print('Quads',len(G),'triangles',len(G)*2,'by tree',counts)
if __name__=='__main__':main()
