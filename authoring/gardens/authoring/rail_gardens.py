"""Aki4 rail-side planting in metric scene coordinates. Separate delta, no V2 edits."""
import random,math as m,json,numpy as np,sys
from pathlib import Path
from PIL import Image,ImageStat
from fused_wood import shell
import build_gardens as bg
P=Path(__file__).resolve().parent.parent
R=np.array;V=bg.V;UP=bg.UP;X=bg.X;Z=bg.Z;unit=bg.unit;curve=bg.curve;move=bg.move;face=bg.face;tube=bg.tube;G=bg.G;FUSED=bg.FUSED
bg.rng=random.Random(830278);rnd=bg.rnd
cut=[];newroots=[];remove=[];info={}
def blade(p,axis,L,W,sag,role,name,roll=0,variant=None,col=0xffffff):
    if role!=187:
        bg.leaf(p,axis,L,W,sag,role,name,roll=roll,col=col,midseg=False);return
    ax=unit(axis);across=unit(np.cross(ax,UP if abs(ax[1])<.85 else Z));nr=unit(np.cross(across,ax))
    if nr[1]<0:nr=-nr
    ac=unit(across*m.cos(roll)+nr*m.sin(roll));n=unit(np.cross(ac,ax));
    if n[1]<0:n=-n
    j=bg.rng.randrange(4) if variant is None else variant
    def vertex(u,t):return p+ax*t*L+ac*(u-.5)*W+n*(abs(u-.5)*W*.24)-UP*(t*t)*L*sag
    def uv(u,t):return ((j%2+.997*u+.0015)*.5,(j//2+.997*(1-t)+.0015)*.5)
    for u,w in [(0,.5),(.5,1)]:face([vertex(u,0),vertex(w,0),vertex(w,1),vertex(u,1)],col,name,[uv(u,0),uv(w,0),uv(w,1),uv(u,1)],role)
def reserve(name,x,z,y,r,h):
    cut.append([x,z,2.1*r,2.1*r, min(2.3,h),y,name+' root physical contact']);newroots.append((name,x,z,y,r,h))
# Each distinct silhouette uses its own hand-directed fork architecture in metres and degrees.
specs=[
# old roots replaced by planted, continuous bark contact; asymmetrical crowns turn away from the houses.
dict(name='Kosen Morita | mature angled green nira maple',root=(-3.74,.035,-34.37),H=5.55,rad=.16,first=1.78,sp='momiji',arms=[(75,1.38,.79),(15,1.58,.72),(315,1.65,.86),(245,.82,.96),(128,1.02,1.00)],wallx=-4.08,wallside=-1,capY=2.82),
dict(name='Kosen workshop | low pruned green momiji',root=(3.61,.030,-33.20),H=4.88,rad=.145,first=1.62,sp='momiji',arms=[(320,1.10,.87),(250,1.55,.76),(182,1.66,.84),(102,1.27,1.0),(210,.61,.98)],wallx=4.33,wallside=1,capY=3.1),
dict(name='Kosen apartments | asymmetrical mature maple',root=(3.25,.039,-41.20),H=5.10,rad=.127,first=1.36,sp='momiji',arms=[(8,1.05,.89),(69,1.58,.80),(180,1.16,.71),(252,1.42,.95),(319,.67,1.02)],wallx=1.63,wallside=-1,capY=4.0),
dict(name='East enclosed garden | taller summer keyaki',root=(12.56,.061,-32.80),H=7.18,rad=.276,first=2.29,sp='keyaki',arms=[(25,2.17,.88),(87,1.68,.97),(163,1.7,.82),(218,1.58,.92),(302,1.43,.94),(111,.70,1.05)],wallx=10.23,wallside=-1,capY=3.72),
dict(name='West approach | spreading partly pruned sakura',root=(-4.64,.023,-25.72),H=4.95,rad=.172,first=1.86,sp='sakura',arms=[(12,1.47,.76),(99,1.23,.78),(174,1.58,.87),(238,1.60,.80),(306,1.55,.94),(60,.67,1.02)],wallx=-4.85,wallside=-1,capY=0.0,rail=True),
dict(name='East approach | mature rounded Japanese maple',root=(4.98,.022,-25.44),H=4.35,rad=.127,first=1.2,sp='momiji',arms=[(45,1.30,.75),(127,1.68,.82),(197,1.42,.76),(276,1.07,.95),(336,.73,1.0)],wallx=5.0,wallside=1,capY=0.0,rail=True),
dict(name='Rear horizon west | broad street keyaki',root=(-11.88,-.04,-44.35),H=7.86,rad=.281,first=2.96,sp='keyaki',arms=[(21,1.91,.86),(84,2.01,.95),(166,2.12,.90),(226,1.83,.82),(311,1.72,.98),(73,.70,1.05)],wallx=-10.74,wallside=1,capY=4.65),
dict(name='Rear horizon east | mature unpruned keyaki',root=(12.86,-.04,-46.10),H=8.6,rad=.296,first=2.85,sp='keyaki',arms=[(7,2.2,.86),(97,2.16,.82),(158,2.05,.95),(239,1.80,.87),(303,1.96,.93),(20,1.08,1.03)],wallx=11.57,wallside=-1,capY=4.60),
dict(name='Mizunoki garden west | August maple over timber fence',root=(-7.90,.012,30.81),H=5.5,rad=.20,first=1.42,sp='momiji',arms=[(14,1.53,.91),(86,1.48,.77),(165,1.75,.85),(232,1.69,.90),(299,.85,1.03)],wallx=-6.64,wallside=1,capY=3.60),
dict(name='Mizunoki home inner court | keyaki frame',root=(5.01,.012,30.75),H=6.25,rad=.21,first=1.98,sp='keyaki',arms=[(5,1.65,.91),(82,1.64,.83),(151,1.69,.98),(239,1.49,.82),(305,1.64,.95)],wallx=2.99,wallside=-1,capY=3.6),
dict(name='South east garden | mature asymmetrical keyaki over fence',root=(16.55,.014,31.18),H=6.8,rad=.24,first=2.11,sp='keyaki',arms=[(11,1.97,.90),(93,1.6,.84),(172,1.71,.91),(241,1.89,.81),(311,1.90,.96)],wallx=15.2,wallside=-1,capY=3.35),
]
def tree(i,cfg):
    name=cfg['name'];start=len(G);r=V(*cfg['root']);H=cfg['H'];rad=cfg['rad'];first=cfg['first'];sp=cfg['sp']
    bg.rng=random.Random(177238+4171*i)
    bark=name+' | bark';fol=name+' | foliate shoots'
    lean=V(rnd(-.22,.26),0,rnd(-.24,.18))
    # Constrain plant architecture, not clipped leaf rectangles. Entire terminal stems follow the same fit.
    def fit(p):
        q=p.copy();ws=cfg.get('wallside',0);wx=cfg.get('wallx',0)
        if cfg.get('capY',0)>0 and (q[0]-wx)*ws>-.26 and q[1]<(cfg['capY']+.80):
            k=(q[0]-wx)*ws+.26
            q[0]=wx-ws*.26+ws*(.07*(1-m.exp(-max(0,k)/.07)))
        if cfg.get('rail') and q[2]<-27.37 and q[1]<5.2:q[2]=-27.37+.24*(1-m.exp(-(-27.37-q[2])/.24))
        if r[2]<-32.0 and r[2]>-35.0 and q[2]>-32.12:
            q[2]=-32.12+.12*(1.-m.exp(-(q[2]+32.12)/.20))
        return q
    fitpoly=lambda p:[fit(v) for v in p]
    spine=[r,r+UP*.22+lean*.03,r+UP*(first*.52)+lean*.32,r+UP*first+lean,r+UP*(first+.66)+lean*1.7,r+UP*(first+1.03)+lean*1.96]
    tube(spine,[rad*1.29,rad*.99,rad*.87,rad*.70,rad*.42,rad*.061],9,bark)
    for j in range(4):
        a=j*1.56+rnd(-.24,.24);d=V(m.cos(a),0,m.sin(a));e=r+d*rad*rnd(1.68,2.45);e[1]=r[1]-.02
        tube(curve(r+UP*rad*.82+d*rad*.24,e,UP*.022,3),[rad*.35,rad*.17,.007],5,bark)
    for j,(ang,ex,hh) in enumerate(cfg['arms']):
        a=m.radians(ang);d=V(m.cos(a),0,m.sin(a));s=V(-d[2],0,d[0])
        origin=move(spine,.49+.071*j);end=r+d*ex+UP*(hh*H);bend=s*rnd(-.31,.38)+d*(.27 if sp=='sakura' else ( .43 if sp=='momiji' else -.22))+UP*rnd(-.36,.12)
        arm=curve(origin,end,bend,6);pu=(1.08,.92,.82,.68,.71,.67)[j]
        tube(fitpoly(arm),[rad*pu*k for k in (.43,.35,.26,.16,.09,.023)],7,bark)
        for k in range(4 if sp=='keyaki' else 5):
            f=(.27,.48,.66,.82,.945)[k]+rnd(-.025,.02);sec=move(arm,f);ang2=a+(1 if k%2 else -1)*rnd(.65,1.40);d2=V(m.cos(ang2),0,m.sin(ang2));s2=V(-d2[2],0,d2[0])
            lg=rnd(.59,1.04)*(1 if f<.79 else .85);rise=rnd(.10,.52) if sp=='momiji' else rnd(.33,.82)
            end2=sec+d2*lg+UP*rise;seg=curve(sec,end2,s2*rnd(-.13,.13)+UP*.11,4);sr=rad*(.14-.055*f);tube(fitpoly(seg),[sr,sr*.70,sr*.43,sr*.11],5,bark)
            for ti in range(3):
                f2=(.43,.70,.93)[ti]+rnd(-.035,.035);bs=move(seg,f2);dt=unit(d2*.57+s2*(1 if ti%2 else -1)*rnd(.60,1.04)+UP*rnd(-.38,.46));te=bs+dt*rnd(.40,.70)*(.86 if sp=='momiji' else 1.0);twig=curve(bs,te,UP*.06,3);tube(fitpoly(twig),[.0102,.0063,.0027],4,bark)
                for qi in range(5 if sp=='momiji' else 4):
                    t=(qi+.53)/(5.5 if sp=='momiji' else 4.45);pt=move(twig,t);side=unit(np.cross(dt,UP));direction=unit(dt*.56+side*(-1 if qi%2 else 1)*rnd(.59,1.1)+UP*rnd(-.40,.47))
                    size=rnd(.51,.70) if sp=='momiji' else rnd(.53,.74);p=fit(pt);ee=fit(pt+direction*size);av=ee-p
                    blade(p,av,float(np.linalg.norm(av)),size*rnd(.65,.95),rnd(.09,.21),187 if sp=='momiji' else (180 if sp=='sakura' else 182),fol,roll=rnd(-.57,.70))
                if sp!='momiji' and ti%2==0:
                    blade(fit(move(twig,.89)),dt+side*.3,rnd(.077,.114),.05,.16,181 if sp=='sakura' else 185,fol+' individual',roll=.2)
    for vv,uvv in shell(FUSED,step=.033,budget=660,ground=r[1]-.028):
        face(vv,0x877b69,bark,uvv,186)
    FUSED.clear()
    reserve(name,r[0],r[2],r[1],rad,H);info[name]=len(G)-start
def aucuba(x,z,y,H,i):
    global G
    name=f'Kosen low aoki boundary group {i}';p=V(x,y,z)
    for j in range(5):
        a=j*1.38+rnd(-.3,.3);d=V(m.cos(a),0,m.sin(a));base=p+d*.028;end=base+UP*H*rnd(.54,.92)+d*H*rnd(.16,.35);st=curve(base,end,UP*.035,4);tube(st,[.013,.010,.005,.002],4,name+' | stems')
        for k in range(5):
            t=.18+k*.175;b=move(st,t)
            for s in (-1,1):
                theta=a+1.8*k+s*1.16;di=V(m.cos(theta),rnd(-.25,.55),m.sin(theta));ll=rnd(.095,.155)*H/.78
                blade(b,di,ll,ll*.48,.21,183,name+' | glossy opposite leaves',roll=rnd(-.39,.40))
def fatsia(x,z,y,H,i):
    p=V(x,y,z);n=f'Kosen yatsude shade plant {i}';st=[p,p+UP*(H*.32),p+V(.04,H*.55,.015)];tube(st,[.016,.012,.007],5,n+' stems')
    for j in range(12):
        a=j*2.399+rnd(-.2,.2);d=V(m.cos(a),0,m.sin(a));size=rnd(.205,.313)*H/.75;pp=move(st,rnd(.64,1.0));e=pp+d*H*rnd(.13,.28)+UP*H*rnd(.06,.25)
        tube(curve(pp,e,UP*.02,3),[.006,.004,.0028],4,n+' | petioles')
        blade(e,d+UP*rnd(-.43,.57),size,size*.96,.16,184,n+' | palmately lobed leaves',roll=rnd(-.34,.4))
def pad(x0,z0,x1,z1,y,name):
    v=[V(x0,y,z0),V(x0,y,z1),V(x1,y,z1),V(x1,y,z0)];uv=[(p[0]/1.1,-p[2]/1.1) for p in v]
    face(v,0x625647,name,uv,190)
def border(x0,z0,x1,z1,y,name):
    pad(x0,z0,x1,z1,y+.012,name+' soil');pts=[V(x0,y,z0),V(x1,y,z0),V(x1,y,z1),V(x0,y,z1),V(x0,y,z0)]
    for j, (a,b) in enumerate(zip(pts,pts[1:])):
        tang=unit(b-a);r=unit(np.cross(tang,UP));top=.061;w=.055
        v=[a-r*w,a+r*w,b+r*w,b-r*w]
        face([q+UP*top for q in v],0x777169,name+' old low stone edge',[(0,0),(0,.055),(float(np.linalg.norm(b-a)),.055),(float(np.linalg.norm(b-a)),0)],191)
        for a1,b1 in ((v[0],v[3]),(v[1],v[2])):
            face([a1,b1,b1+UP*top,a1+UP*top],0x777169,name+' old low stone edge',[(0,0),(float(np.linalg.norm(b1-a1)),0),(float(np.linalg.norm(b1-a1)),top),(0,top)],191)
def main():
    for i,c in enumerate(specs):tree(i,c)
    bg.rng=random.Random(3243)
    # Entire side beds (Japanese family planters) physical low borders and compact planting around a walkable passage.
    for a in [(-5.55,-27.18,-3.96,-24.50,.036,'Western station-side family soil strip'),(4.18,-27.19,6.21,-24.46,.036,'Eastern workshop-facing garden soil strip'),(1.94,-42.48,3.91,-38.12,.052,'Rear apartment planted private soil strip'),(-12.8,-40.21,-11.2,-37.79,.014,'West home rear garden bed'),(10.47,-38.14,11.22,-33.64,.10,'Workshop side narrow private border'),(-9.55,29.10,-6.81,32.95,.018,'Mizunoki west enclosed planted side yard'),(3.17,29.10,7.29,33.07,.018,'Mizunoki eastern enclosed private planting'),(15.42,29.10,18.47,34.0,.018,'South east residential planted side yard')]:border(*a)
    for i,(x,z,y,H) in enumerate([(-5.26,-26.61,.052,.61),(-4.89,-24.79,.052,.56),(-4.16,-26.84,.052,.45),(5.78,-26.62,.052,.54),(5.51,-24.83,.052,.70),(4.48,-26.62,.052,.48),(2.66,-38.55,.065,1.02),(3.48,-40.01,.065,.76),(2.26,-41.94,.065,.77),(-11.85,-39.69,.028,.96),(-11.76,-38.22,.028,1.12),(10.89,-34.02,.116,.78),(10.84,-36.74,.116,.86),(12.14,-35.02,.11,1.10),(12.62,-35.77,.11,1.13),(12.19,-37.28,.11,.92),(11.91,-38.34,.11,1.13),(12.44,-40.65,.11,1.08),(13.23,-41.96,.11,1.23),(14.51,-42.75,.11,1.28),(-8.96,29.42,.034,.88),(-9.15,31.78,.034,.93),(-7.11,29.52,.034,.67),(3.53,29.72,.034,.74),(6.61,29.51,.034,.64),(6.68,32.37,.034,.98),(15.89,29.68,.034,.90),(17.89,30.22,.034,.94),(17.87,32.90,.034,1.06)]):aucuba(x,z,y,H,i)
    for i,(x,z,y,H) in enumerate([(-5.30,-25.02,.05,.62),(-4.32,-27.01,.05,.43),(4.43,-24.75,.05,.63),(5.77,-27.01,.05,.61),(3.65,-38.33,.065,.83),(2.62,-40.03,.065,.73),(3.55,-42.16,.065,.73),(-12.2,-38.98,.03,.84),(10.87,-35.4,.116,.68),(12.11,-36.18,.126,.92),(12.62,-39.45,.13,.94),(13.83,-41.52,.13,.92),(-8.99,30.60,.034,.86),(-7.16,32.28,.034,.95),(3.78,31.66,.034,.72),(6.82,30.73,.034,.92),(15.87,32.71,.034,.88),(17.65,29.64,.034,.66)]):fatsia(x,z,y,H,i)
    rm=['Back garden supported context silhouette.001','Back garden supported context silhouette.002','Back garden supported context silhouette.003']+[f'R15 real fork {i} role {r}'for i in range(3) for r in (11,54)]
    rm+=['R17 mature east trunk','R17 mature scaffold','R17 mature 3D foliage','R17 buttress roots','R17 garden twigs','R17 shrubs and low stems','R17 individual low garden leaves']
    cols={}
    for j in [180,181,182,183,184,185,187]:
        a=Image.open(P/'materials'/f'{j}-base.png');rgb=[round(v)for v in ImageStat.Stat(a.convert('RGB'),mask=a.getchannel('A')).mean];cols[j]=rgb[0]<<16|rgb[1]<<8|rgb[2]
    for q in G:
        if q[5] in cols:q[2]=cols[q[5]]
    mats={187:{'name':'Japanese green summer Acer palmatum twiglets','color':cols[187],'roughness':.54,'metallic':0,'metresPerRepeat':1,'uv':'top-left local UV for each 2x2 variant, v=0 upper row','alphaCutoff':128/255,'cutoff':128/255,'layer':6,'twoSided':True,'translucency':.24,'transmission':.24,'texture':{'baseColor':'materials/187-base.png','normal':'materials/187-normal.png','roughness':'materials/187-roughness.png','alpha':'materials/187-alpha.png'}},190:{'name':'compacted planted garden soil','roughness':.89,'metallic':0,'metresPerRepeat':1.1,'texture':{'baseColor':'scans/brown_mud_03_diff.jpg','normal':'scans/brown_mud_03_nor_gl.jpg','orm':'scans/brown_mud_03_arm.jpg'}},191:{'name':'low weathered mineral garden edge','roughness':.88,'metallic':0,'metresPerRepeat':1.,'texture':{'baseColor':'scans/concrete_floor_02_diff.jpg','normal':'scans/concrete_floor_02_nor_gl.jpg','orm':'scans/concrete_floor_02_arm.jpg'}}}
    data={'schema':'Yomichi render faces 1','units':'metres, Y-up','geo':G,'cut':cut,'removeObjects':rm,'removeCuts':[],'materials':mats,'plantRoots':newroots,'plantFaceCount':info,'uv':'normalized UV; role 187 alpha v=0 top; soil/stone physical tile UV'}
    (P/'rail-gardens.json').write_text(json.dumps(data,separators=(',',':')))
    print('Far tree and court faces',len(G),'by tree',info)
if __name__=='__main__':main()
