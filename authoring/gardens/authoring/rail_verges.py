"""Curved rail service line natural verge, planted station containers, field-supported small trees.
All mesh placements rest on the actual rail-service or landscape triangles. Far LOD retains useful
silhouette and physically cut-out sho​​ots while dropping invisible close-range micro-twigs.
"""
from pathlib import Path
import numpy as np,math as m,random,json,hashlib,collections
from PIL import Image,ImageStat
import build_gardens as bg
import rail_gardens as rg
from rail_verge_ground import xz,pose,hits,BR
from fused_wood import shell
P=Path(__file__).resolve().parent.parent
G=bg.G;F=bg.face;V=bg.V;UP=bg.UP;unit=bg.unit;move=bg.move;curve=bg.curve;tube=bg.tube;blade=rg.blade
ROOT=[];boxes=[];summary=collections.Counter();rng=random.Random(1492979)
rnd=lambda a,b:rng.uniform(a,b)
grassrole=192
trackpts=np.array([pose(s)[0] for s in np.arange(-185,185.001,.5)]);TA=trackpts[:-1];D=trackpts[1:]-TA;DD=(D*D).sum(1)
def dist(q):
 t=np.clip(((q-TA)*D).sum(1)/DD,0,1);p=TA+t[:,None]*D;dd=np.linalg.norm(q-p,axis=1);i=int(np.argmin(dd));return float(dd[i]),p[i]
def gp(s,q,typ=('Far land','Higashi soil'),slope=.5):
    pos=xz(s,q);h=hits(pos)
    if not h:return None
    y,n,up=h[0]
    if not n.startswith(typ) or up<slope:return None
    return V(pos[0],y,pos[1]),n,up
def ground(x,z,typ,slope=.46):
    h=hits([x,z])
    if not h:return None
    y,n,up=h[0]
    if not n.startswith(typ) or up<slope:return None
    return y,n,up
def fit(p,side):
    p=p.copy();d,q=dist(p[[0,2]])
    safe=2.78 if p[1]<4.2 else 3.28
    if d<safe and d>.01:p[[0,2]]=q+(p[[0,2]]-q)*safe/d
    return p
def tree(idx,s,q,H,rad,first,sp,arms):
    global rng
    g=gp(s,q,('Far land',),.86)
    if not g:raise ValueError(('unsupported large woody plant',s,q))
    r,src,sl=g;root=r.copy();root[1]-=.024;name=f'Rail {"east" if s>0 else "west"} planted {sp} {idx:02d}';start=len(G)
    ROOT.append({'name':name,'s':s,'q':q,'world':r.tolist(),'source':src,'normalY':sl,'type':'tree','radius_m':rad})
    rng=random.Random(94325+idx*30869);bg.rng=random.Random(658420+idx*641)
    spind=[root,root+V(.01,.27,-.027),root+UP*(first*.53)+V(rnd(-.12,.15),0,rnd(-.14,.15)),root+UP*first+V(rnd(-.23,.23),0,rnd(-.23,.23)),root+UP*(first+.61)+V(rnd(-.17,.28),0,rnd(-.23,.31)),root+UP*(first+.95)]
    bark=name+' | bark';fol=name+' | foliate shoots';role={'sakura':180,'keyaki':182,'momiji':187}[sp]
    tube(spind,[rad*1.22,rad*.96,rad*.84,rad*.63,rad*.34,rad*.054],8,bark)
    for j in range(4):
        phi=j*1.58+rnd(-.14,.15);dir=V(m.cos(phi),0,m.sin(phi));end=root+dir*rad*rnd(1.83,2.33)
        gg=ground(end[0],end[2],('Far land',),.72)
        if gg:end[1]=gg[0]-.018
        tube(curve(root+dir*.20*rad+UP*.23,end,UP*.03,3),[rad*.34,rad*.18,.007],5,bark)
    # Genuine reduced-distance canopy. Each blade is a folded terminal shoot with masked, paired leaves.
    far=abs(s)>91
    sec=3 if far else 4
    tier=2 if far else 3
    for j,(ang,spread,ht) in enumerate(arms):
        a=m.radians(ang);side=1 if q>=0 else -1;dir=V(m.cos(a),0,m.sin(a));cross=V(-dir[2],0,dir[0]);origin=move(spind,.50+.076*j)
        end=root+dir*spread+UP*H*ht
        arm=curve(origin,end,cross*rnd(-.37,.38)+dir*(.31 if sp=='momiji' else -.13 if sp=='keyaki' else .28)+UP*rnd(-.22,.18),5)
        rad0=rad*(.45-.023*j);tube([fit(p,side)for p in arm],[rad0,rad0*.75,rad0*.53,rad0*.28,rad0*.063],7,bark)
        for si in range(sec):
            t=(.32,.56,.77,.95)[si]+rnd(-.035,.03);pa=move(arm,t);phi=a+(1 if si%2 else -1)*rnd(.61,1.38)
            d=V(m.cos(phi),0,m.sin(phi));ca=V(-d[2],0,d[0]);lg=rnd(.63,1.19);z=(.19,.64) if sp=='momiji' else (.37,1.02)
            pe=pa+d*lg+UP*rnd(*z);segment=curve(pa,pe,ca*rnd(-.16,.16)+UP*.078,3);sr=rad*.155
            tube([fit(p,side)for p in segment],[sr,sr*.57,.004],4,bark)
            for k in range(tier):
                t=(.45,.73,.95)[k];ta=move(segment,t);tangent=unit(d*.57+ca*(1 if k%2 else -1)*rnd(.63,1.02)+UP*rnd(-.31,.38));te=ta+tangent*rnd(.42,.73)
                twig=curve(ta,te,UP*.048,3);tube([fit(p,side)for p in twig],[.0094,.0054,.0028],3,bark)
                for f in range(4):
                    w=(f+.45)/4.25;pp=move(twig,w);crossT=unit(np.cross(tangent,UP));dd=unit(tangent*.52+crossT*(-1 if f%2 else 1)*rnd(.61,1.13)+UP*rnd(-.38,.43))
                    size=rnd(.6,.89) if far else rnd(.56,.78);a0=fit(pp,side);a1=fit(pp+dd*size,side);d0=a1-a0
                    blade(a0,d0,float(np.linalg.norm(d0)),size*rnd(.77,1.02),rnd(.06,.21),role,fol,roll=rnd(-.65,.68))
    for vv,uv in shell(bg.FUSED,step=.052 if far else .038,budget=340 if far else 520,ground=root[1]-.025):F(vv,0x877b69,bark,uv,186)
    bg.FUSED.clear();summary['tree_faces']+=len(G)-start
def grass(s,q,H,width,typ,idx):
    global rng
    g=gp(s,q,typ,.42)
    if not g:return False
    root,src,sl=g;side=1 if q>=0 else -1;rng=random.Random(861092+idx*313);bg.rng=random.Random(2498+idx*313)
    name=f'Rail {"east" if s>0 else "west"} wild susuki tuft {idx:03d}'
    ROOT.append({'name':name,'s':s,'q':q,'world':root.tolist(),'source':src,'normalY':sl,'type':'grass','radius_m':width*.14})
    start=len(G);N=13 if abs(s)<78 else 9;co=(0x60753d,0x76864c,0x506530,0x79874c,0x607140,0x8b9255,0x546936)
    for j in range(N):
        phi=j*2.4+rnd(-.28,.23);d=V(m.cos(phi),0,m.sin(phi));cr=V(-d[2],0,d[0]);sroot=root+d*rnd(.01,width*.13)
        g=ground(sroot[0],sroot[2],typ,.39)
        if not g:continue
        sroot[1]=g[0]-.008
        lg=H*rnd(.53,1.18);xx=width*rnd(.43,1.28)
        w=rnd(.012,.031)*(1.28 if abs(s)>110 else 1.);mid=V(*sroot);col=rng.choice(co)
        steps=(0,.36,.72,1.)
        def vert(t,u):
            h=lg*(1.65*t-1.06*t*t);l=xx*(t*t*.89+.08*t)
            W=w*(1-.88*t)*max(.035,1.-max(0,t-.74)*3.7);off=cr*(u-.5)*W;ridge=UP*(.1*W*(1-abs(u-.5)*2))
            return fit(sroot+UP*h+d*l+off+ridge,side)
        # Prune complete blades at an abrupt retaining face; on natural banks the blade bends
        # up along the slope, staying entirely outside the actual substrate.
        verts={};keep=True
        for t in sorted(set(steps)|{(a+b)*.5 for a,b in zip(steps,steps[1:])}):
            for u in [0.,1.]:
                v=vert(t,u);h=hits(v[[0,2]])
                if not h:continue
                gh,kind,_=h[0];dy=gh-v[1]
                if dy>.035:
                    if not kind.startswith(typ) or dy>.38:
                        keep=False;break
                    v[1]=gh+.013
                verts[t,u]=v
            if not keep:break
        if not keep:continue
        for ta,tb in zip(steps,steps[1:]):
            if not all(k in verts for k in [(ta,0),(ta,1),(tb,0),(tb,1)]):continue
            F([verts[ta,0],verts[ta,1],verts[tb,1],verts[tb,0]],col,name+' | narrow leaf blade',[(0,ta),(1,ta),(1,tb),(0,tb)],grassrole)
    if len(G)==start: ROOT.pop();return False
    summary['grass_faces']+=len(G)-start
    return True
def evergreen(s,q,H,idx,typ=('Far land',)):
    g=gp(s,q,typ,.75)
    if not g:return False
    r,src,sl=g;ROOT.append({'name':f'Aoki rail boundary {idx}', 's':s,'q':q,'world':r.tolist(),'source':src,'normalY':sl,'type':'shrub','radius_m':.14})
    start=len(G);bg.rng=random.Random(812832+idx*975);rg.aucuba(r[0],r[2],r[1]-.012,H,1000+idx)
    # Give grouped shrubs useful context name, without changing texture or geometry.
    for z in G[start:]:z[3]=f'Rail {"east" if s>0 else "west"} aoki boundary {idx:03d} | '+z[3].split(' | ')[-1]
    summary['shrub_faces']+=len(G)-start
    return True
def quad(ps,col,name,r):
    ps=[np.asarray(a,dtype=float) for a in ps];n=np.cross(ps[1]-ps[0],ps[3]-ps[0]);h=np.argmax(abs(n));uv=[(a[2],a[1]) if h==0 else (a[0],a[2]) if h==1 else (a[0],a[1]) for a in ps]
    F(ps,col,name,uv,r)
def crate(s,q,len_,wid,H,idx):
    center=xz(s,q);c=hits(center)
    if not c or not c[0][1].startswith('West goods loading terrace'):return False
    y=c[0][0]+.006;_,d=pose(s);e=np.array([-d[1],d[0]]);L=len_*.5;W=wid*.5;R=.064
    name=f'West receiving yard raised wooden planter {idx}'
    def v(a,b,h):p=center+a*d+b*e;return V(p[0],y+h,p[1])
    # Ensure all corners/centre lie on the working terrace, not on depot roof or parapet.
    for a in [-L,0,L]:
        for b in [-W,0,W]:
            p=v(a,b,0);h=hits(p[[0,2]])
            if not h or not h[0][1].startswith('West goods loading terrace') or abs(h[0][0]-y)>.045:return False
    start=len(G)
    # slatted load-bearing wooden crate; floor visibly supported on 4 blocks, soil and wall top inside.
    for a in [-L+R,L-R]:
        for b in [-W+R,W-R]:
            vs=[v(a+x,b+z,0) for x,z in [(-.07,-.055),(.07,-.055),(.07,.055),(-.07,.055)]]
            for j,(ma,mb) in enumerate(zip(vs,vs[1:]+vs[:1])):quad([ma,mb,mb+UP*.09,ma+UP*.09],0x715a46,name+' | support feet',193)
    corners=[(-L,-W),(L,-W),(L,W),(-L,W)]
    for i,(a,b) in enumerate(corners):
        c,d0=corners[(i+1)%4]
        # horizontal plank courses with tiny non-painted physical gaps
        for j in range(3):
            y0=.075+j*(H-.075)/3.;y1=.075+(j+1)*(H-.075)/3.-.005
            quad([v(a,b,y0),v(c,d0,y0),v(c,d0,y1),v(a,b,y1)],0x72604b,name+' | weathered timber',193)
        inner=[(a*(1-R/L),b*(1-R/W)),(c*(1-R/L),d0*(1-R/W))]
        quad([v(a,b,H),v(c,d0,H),v(*inner[1],H),v(*inner[0],H)],0x75624e,name+' | rim timber',193)
        quad([v(*inner[0],.07),v(*inner[1],.07),v(*inner[1],H),v(*inner[0],H)],0x66523e,name+' | inner wall',193)
    soil=H-.058
    quad([v(a*(1-R/L),b*(1-R/W),soil) for a,b in corners],0x514737,name+' | dark maintained soil',190)
    for j,aa in enumerate([-L*.51,L*.46]):
        p=v(aa,0,soil-.008);bg.rng=random.Random(783928+idx*37+j);rg.aucuba(p[0],p[2],p[1],.56+(.07 if j%2 else 0),1500+idx*2+j)
    boxes.append({'name':name,'s':s,'q':q,'ground':y-.006,'source':'West goods loading terrace','length':len_,'width':wid,'height':H})
    summary['crate_faces']+=len(G)-start
    return True
def main():
    trees=[
      (38.6,-9.4,4.5,.138,1.56,'momiji',[(23,1.7,.76),(98,1.17,.87),(164,1.31,.83),(242,1.21,.94),(321,.90,1.05)]),
      (50.8,11.75,5.7,.196,2.03,'keyaki',[(12,1.65,.9),(85,1.45,.86),(164,1.45,.96),(229,1.51,.82),(302,1.04,1.03)]),
      (60.3,-11.9,5.4,.184,1.85,'sakura',[(32,1.44,.76),(114,1.61,.82),(186,1.46,.83),(256,1.35,.94),(323,1.02,1.0)]),
      (82.1,12.3,4.5,.14,1.46,'momiji',[(34,1.5,.8),(114,1.26,.83),(177,1.42,.72),(250,1.18,.94),(319,.83,1.07)]),
      (104.3,-13.6,6.8,.244,2.2,'keyaki',[(15,1.72,.9),(94,1.81,.95),(175,1.9,.84),(238,1.45,.79),(319,1.3,1.03)]),
      (133.7,14.2,5.45,.205,1.94,'sakura',[(25,1.81,.78),(106,1.65,.91),(167,1.73,.80),(256,1.26,.85),(325,.94,1.02)]),
      (164.6,-14.7,6.4,.237,2.2,'keyaki',[(13,1.75,.91),(85,1.6,.97),(169,1.87,.82),(238,1.66,.9),(301,1.05,1.02)]),
      (-40.5,9.1,4.9,.165,1.39,'momiji',[(21,1.52,.74),(79,1.38,.86),(159,1.32,.88),(233,1.45,.81),(315,1.04,1.02)]),
      (-54.8,-8.5,5.2,.171,1.67,'sakura',[(14,1.61,.78),(102,1.46,.89),(165,1.61,.72),(241,1.35,.90),(316,1.02,1.0)]),
      (-64.5,10.9,5.8,.185,2.05,'keyaki',[(3,1.69,.85),(86,1.61,.9),(163,1.58,.95),(234,1.6,.80),(309,1.10,.99)]),
      (-86.8,-12.4,4.64,.166,1.6,'momiji',[(17,1.46,.85),(81,1.28,.78),(172,1.63,.87),(250,1.04,.95),(316,.89,1.1)]),
      (-121.1,13.7,6.6,.212,2.22,'keyaki',[(12,1.78,.94),(89,1.72,.88),(161,1.76,.82),(243,1.32,.92),(307,1.13,1.04)]),
      (-153.0,-13.5,5.43,.185,1.69,'sakura',[(27,1.53,.78),(102,1.52,.92),(179,1.48,.8),(252,1.47,.93),(318,.8,1.02)]),
    ]
    for i,entry in enumerate(trees):tree(i,*entry)
    patches=[(39.4,4.45,4.2,1.25,0),(48.6,-4.35,4.5,1.15,0),(58.4,6.08,3.6,1.25,1),(57.3,-5.90,4.4,1.4,1),
     (65.9,6.90,5.3,1.1,1),(75.5,-5.42,4.5,.65,1),(90.3,6.35,5.6,1.2,1),(102.7,-6.22,6.5,.71,1),(123.4,7.15,5.9,1.1,1),(141.6,-5.78,6.4,.75,1),(158.2,6.83,7.1,1.1,1),(175.2,-6.31,5.2,.71,1),
     (-40.7,-4.68,4.2,1.24,0),(-49.2,4.78,4.20,.90,0),(-61.5,-4.26,3.8,.8,0),(-68.7,5.8,3.4,1.24,0),(-80.6,-5.45,5.15,.95,0),(-99.3,5.65,4.6,.8,0),(-124.0,-5.82,6.2,1.08,0),(-140.8,5.54,5.4,1.2,0),(-166.8,-6.9,5.8,1.05,0)]
    rng2=random.Random(17899);ix=0
    for s,q,w,d,t in patches:
        for n in range(6 if abs(s)<78 else 7):
            ss=s+w*(n/(5 if abs(s)<78 else 6)-.5)+rng2.uniform(-.28,.28);qq=q+rng2.uniform(-d*.43,d*.43)
            if abs(qq)<3.65:qq=3.65*(1 if qq>0 else -1)
            grass(ss,qq,rng2.uniform(.64,1.11) if t else rng2.uniform(.38,.87),rng2.uniform(.22,.42),('Higashi soil',) if t else ('Far land',),ix);ix+=1
    # Two short inhabited garden boundaries stand back from the line on planted natural earth.
    garden=[(38.3,-7.3),(39.1,-7.45),(40.,-7.62),(40.91,-7.75),(42.5,-7.61),(43.35,-7.63),(44.19,-7.88),
            (51.75,11.45),(52.55,11.32),(53.3,11.51),(54.16,11.38),(55.04,11.62),
            (-43.4,7.6),(-44.2,7.55),(-45.1,7.72),(-45.99,7.62),(-47.1,7.69),
            (-58.8,-7.62),(-59.7,-7.40),(-60.64,-7.28),(-61.58,-7.43)]
    for i,(s,q) in enumerate(garden):evergreen(s,q,.68+rng2.uniform(-.16,.17),i)
    # Station staff/maintenance boxes sit on occupied concrete platform away from existing depot buildings.
    for i,(s,q,L,W,H) in enumerate([(-77.0,1.96,1.66,.64,.37),(-121.5,-1.85,1.63,.63,.35),(-119.0,1.75,1.55,.66,.38)]):
       assert crate(s,q,L,W,H,i),('bad crate support',s,q)
    cols={}
    for j in [180,181,182,183,184,185,187]:
        a=Image.open(P/'materials'/f'{j}-base.png');rgb=[round(v)for v in ImageStat.Stat(a.convert('RGB'),mask=a.getchannel('A')).mean];cols[j]=rgb[0]<<16|rgb[1]<<8|rgb[2]
    for q in G:
        if q[5] in cols:q[2]=cols[q[5]]
    mats={
      192:{'name':'Summer susuki / Miscanthus narrow living lamina','color':0x657644,'roughness':.69,'metallic':0,'metresPerRepeat':1,'twoSided':True,'translucency':.21,'uv':'geometric lamina; 3 actual folded segments and thin tapered blades, no texture billboard'},
      193:{'name':'Weathered Japanese wooden rails of raised station planters','color':0x72604b,'roughness':.82,'metallic':0,'metresPerRepeat':1,'texture':{'baseColor':'scans/japanese_wooden_wall_diff.jpg','normal':'scans/japanese_wooden_wall_nor_gl.jpg','orm':'scans/japanese_wooden_wall_arm.jpg'}}
    }
    out={'schema':'Yomichi render faces 1','units':'metres, Y-up','geo':G,'cut':[],'removeObjects':[],'materials':mats,'roots':ROOT,'planters':boxes,'counts':dict(summary),'trainCurveSource':'train/shared/rail-pose.mjs; see verified source hashes','sourceGeometrySHA256':{k:hashlib.sha256((BR/k).read_bytes()).hexdigest()for k in ['rail-service.json','northlane.json']}}
    (P/'rail-verges.json').write_text(json.dumps(out,separators=(',',':')))
    print(len(G),'faces',dict(summary),collections.Counter(r['type']for r in ROOT),'placed boxes',len(boxes))
if __name__=='__main__':main()
