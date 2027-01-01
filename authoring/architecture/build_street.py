"""Yomichi: original architectural reconstruction. Plan units metres. Blender source in world coordinates.
No web photograph is drawn or projected onto the buildings. Geometry and opening layouts are authored here.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt
import collections,json,math,struct,gzip,os
ROOT=Path(__file__).resolve().parent
SRC=ROOT.parents[1]/'sources/r21-scene.json.gz'
G=[];cut=[];actions=[];panes=[];materials={}; axes={}; objects=[]
def mat(i,name,hexc,rough=.7,metal=0,scan=None,span=1.,**kw):
    materials[i]=dict(name=name,uvUnits='repeat',color=int(hexc,16),roughness=rough,metallic=metal,metresPerRepeat=span,**kw)
    if scan:
        materials[i]['texture']={k:f'scans/{scan}_{v}.jpg' for k,v in [('baseColor','diff'),('normal','nor_gl'),('orm','arm')]}
mat(130,'weathered sugi cladding','625148',.78,0,'japanese_wooden_wall',1.8)
mat(131,'oiled Japanese cedar joinery','9a7251',.58,0,'japanese_cedar_planks',1.45)
mat(132,'sand lime plaster','d2c9b2',.82,0,'beige_wall_001',3.0)
mat(133,'fired tile','454844',.52,0,'grey_roof_tiles',3.0)
mat(134,'aged indigo painted wood','38504c',.58);mat(135,'bronze anodised extruded aluminium','5a5146',.34,.62)
mat(136,'window dielectric','d2e4e0',.075,0,transmission=.94,ior=1.52)
mat(137,'brushed light alloy','a4a69d',.34,.69);mat(138,'galvanised grey iron','7f837e',.54,.60)
mat(139,'cement plinth','9a9990',.85,0,'beige_wall_001',2.35)
mat(140,'warm white interior enamel','c9c6af',.81)
mat(141,'weathered burgundy cotton','80534a',.91);mat(142,'iron rubber seals','373b39',.86)
mat(143,'powder-coated cream','d0cbac',.43);mat(144,'biscuit ceramic','b5ad93',.45)
mat(145,'glazed ceramic celadon','7f9891',.31);mat(146,'cyan painted fascia','5d8887',.58)
mat(147,'linen canvas awning','aaad8d',.88);mat(148,'tea green stripe fabric','647d70',.92)
mat(149,'red oxidised standing seam','7d5750',.55,.08);mat(150,'black polystyrene','3f4542',.52)
mat(151,'film pack warm printed card','bd9360',.77);mat(152,'film pack blue printed card','6f9296',.75)
mat(153,'chrome plated brass','b9b6a4',.25,.81);mat(154,'natural birch','bd9b6e',.72,0,'japanese_cedar_planks',1.2)
mat(155,'glass interior reflector','a6a9a2',.32,.17);mat(156,'dull zinc roof','697875',.66,.23)
mat(157,'off-white linen','d9d7bc',.95)
mat(158,'sage woven curtain','939c8b',.94);mat(159,'copper patina','59716b',.64,.48)
mat(160,'dark glazed broth bowl','5a665e',.43)
mat(161,'existing foundation clay','98806a',.85,0,'beige_wall_001',2.5)
mat(162,'gentle ochre plaster','bbb198',.86,0,'beige_wall_001',3.0)
mat(163,'minilab red enamel','945349',.60)
mat(164,'ceramic tile grout','99958a',.8)
# Sign paintings (planar colour, no premade lighting or highlights).
for role,name in [(166,'Hoshino photo lettering'),(167,'Kikuya ramen lettering'),(168,'Laundry posting'),(169,'Sliding shop hours'),(170,'Film services blade'),(171,'Noren shop name')]:
    mat(role,name,'ffffff',.75);materials[role]['texture']={'baseColor':f'signs/{role}.png'};materials[role]['uvMode']='unit'
def norm(v):return sum(q*q for q in v)**.5
def dot(x,y):return sum(a*b for a,b in zip(x,y))
def sub(a,b):return tuple(i-j for i,j in zip(a,b))
def plus(a,b):return tuple(i+j for i,j in zip(a,b))
def mm(a,k):return tuple(x*k for x in a)
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(v):return tuple(x/norm(v) for x in v)
# Local space: u along frontage to observer's right, v extends inward, h world up.
# Observer faces east at E lots, west at W lots, +u is +Z at E and -Z at W.
def lot(name,x,z,sgn):
    global B,O,Z,S
    B,O,Z,S=name,x,z,sgn;axes[B]=[x,z,sgn]
def W(p):
    u,v,h=p;return (O+v*S,h,Z+u*S)
# d(global)/d(local) determinant +1 (Z,X,Y), no mirrored winding.
def face(name,p,m,uv=None):
    w=[W(q) for q in p]
    n=cross(sub(w[1],w[0]),sub(w[2],w[0]))
    if norm(n)<1e-9:return
    n=unit(n)
    if uv is None:
        # Metric tangent UV aligned to construction (long timber grain physically follows face axes).
        ln=cross(sub(p[1],p[0]),sub(p[2],p[0]));a=max(range(3),key=lambda j:abs(ln[j]));scale=materials[m]['metresPerRepeat']
        ij=[(1,2),(0,2),(0,1)][a]
        uv=[(q[ij[0]]/scale,q[ij[1]]/scale) for q in p]
    if len(p)==3:w.append(w[-1]);uv=list(uv)+[uv[-1]]
    def fmt(x):return round(x,5)
    G.append([[[fmt(x) for x in q] for q in w],list(map(fmt,n)),materials[m]['color'],B+' | '+name,[[fmt(x) for x in t] for t in uv],m])
def box(n,u0,v0,h0,u1,v1,h1,m,coll=False):
    if min(u1-u0,v1-v0,h1-h0)<=0:return
    p=[(u0,v0,h0),(u1,v0,h0),(u1,v1,h0),(u0,v1,h0),(u0,v0,h1),(u1,v0,h1),(u1,v1,h1),(u0,v1,h1)]
    for seq in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:face(n,[p[i] for i in seq],m)
    if coll:collide(n,u0,v0,h0,u1,v1,h1)
def collide(n,u0,v0,h0,u1,v1,h1):
    p=W(((u0+u1)/2,(v0+v1)/2,0));cut.append([round(p[0],5),round(p[2],5),round(v1-v0,5),round(u1-u0,5),h1,h0,B+' | '+n])
def quad(n,a,b,c,d,m):face(n,[a,b,c,d],m)
def cylinder(n,a,b,r,m,segments=12,r2=None,caps=True):
    e=unit(sub(b,a));s0=unit(cross((0,0,1) if abs(e[2])<.94 else (1,0,0),e));s1=cross(e,s0)
    ring=[plus(mm(s0,cos(i*2*pi/segments)),mm(s1,sin(i*2*pi/segments))) for i in range(segments)]
    r2=r if r2 is None else r2
    for i in range(segments):
        j=(i+1)%segments;x=plus(a,mm(ring[i],r));y=plus(a,mm(ring[j],r));z=plus(b,mm(ring[j],r2));t=plus(b,mm(ring[i],r2))
        quad(n,x,y,z,t,m)
        if caps:face(n,[a,y,x],m);face(n,[b,t,z],m)
def rail(n,a,b,r,m):cylinder(n,a,b,r,m,8)
def fascia(n,u0,v,h0,u1,h1,m):
    p=[(u0,v,h0),(u1,v,h0),(u1,v,h1),(u0,v,h1)];face(n,p,m,[(0,0),(1,0),(1,1),(0,1)])
def plaque(n,center,v,z,w,h,m):
    box(n+' edged substrate',center-w/2-.025,v+.010,z-h/2-.03,center+w/2+.025,v+.075,z+h/2+.03,135)
    fascia(n,center-w/2,v,z-h/2,center+w/2,z+h/2,m)
def room(n,a,b,v0,v1,floor,h,wm,fm):
    box(n+' floor',a,v0,.065,b,v1,floor,fm)
    box(n+' left end',a,v0,floor,a+.14,v1,h,wm,True)
    box(n+' right end',b-.14,v0,floor,b,v1,h,wm,True)
    box(n+' rear',a+.14,v1-.15,floor,b-.14,v1,h,wm,True)
    box(n+' ceiling',a,v0,h-.10,b,v1,h,wm)
def casing(n,l,r,v,h0,h1,m=135,th=.042):
    box(n+' head',l,v-.01,h1-th,r,v+.08,h1,m)
    box(n+' sill',l,v-.028,h0,r,v+.102,h0+th,m)
    for u in [l,r-th]:box(n+' jamb',u,v-.012,h0+th,u+th,v+.08,h1-th,m)
def window(n,l,r,v,h0,h1,count=2,m=135,screen=False):
    casing(n,l,r,v,h0,h1,m,.06);w=(r-l-.12)/count
    for i in range(count):
        L=l+.06+i*w;R=L+w;V=v+.038+.026*(i%2);A=h0+.065;H=h1-.059
        casing(n+' sliding sash',L,R,V,A,H,m,.026)
        if screen:
            for j in range(1,4):box(n+' small lattice',L+(R-L)*j/4-.009,V-.01,A,L+(R-L)*j/4+.009,V+.012,H,m)
            box(n+' transom rail',L,V-.012,A+(H-A)*.58,R,V+.012,A+(H-A)*.58+.018,m)
        pane=n+' pane '+str(i+1)
        pts=[(L+.025,V+.055,A+.026),(R-.025,V+.055,A+.026),(R-.025,V+.055,H-.026),(L+.025,V+.055,H-.026)]
        face(pane,pts,136);panes.append(B+' | '+pane)
def opening(n,l,r,v,h0,h1,m=135):
    box(n+' threshold',l,v-.06,h0-.025,r,v+.16,h0,137);box(n+' head track',l,v,h1-.04,r,v+.10,h1,m)
    for u in [l,r-.055]:box(n+' jamb',u,v-.012,h0,u+.055,v+.11,h1,m)
def signblade(n,u,v,h,w,height,mat):
    box(n+' enamel bracket',u-.055,v,h-.03,u+.055,v+.46,h+.03,138)
    box(n+' stiffened light box',u-.075,v-w,h-height,u+.075,v,h,143)
    for x,rev in [(u-.079,True),(u+.079,False)]:
        pts=[(x,v-w,h-height),(x,v,h-height),(x,v,h),(x,v-w,h)]
        if rev:pts=pts[::-1]
        face(n,pts,mat,[(0,0),(1,0),(1,1),(0,1)])
def action(label,txt,pos):
    actions.append({'pos':list(W(pos)),'action':'read','label':label,'text':txt,'range':1.65,'front':[-S,0,0]})
def gutter(n,l,r,v,h,to):
    rail(n+' eaves half-round', (l,v,h),(r,v,h),.043,138)
    e=(to,.025,h-.22)
    rail(n+' spigot',(to,v,h),(to,v,h-.10),.034,138);rail(n+' swept return',(to,v,h-.10),e,.035,138)
    rail(n+' leader',e,(to,.025,.25),.033,138)
    for t in (.52,1.7,h-.42):
        if t>0:box(n+' standoff',to-.052,-.007,t-.018,to+.052,.064,t+.018,135)
def awning(n,l,r,v,h,extension,fall,m,m2=None):
    N=max(1,round((r-l)/.24));d=extension
    for i in range(N):
        L=l+(r-l)*i/N;R=l+(r-l)*(i+1)/N;M=m if m2 is None or i%4 else m2
        quad(n+' top',(L,v-d,h-fall),(R,v-d,h-fall),(R,v,h),(L,v,h),M)
        quad(n+' valance',(L,v-d,h-fall-.138),(R,v-d,h-fall-.138),(R,v-d,h-fall),(L,v-d,h-fall),M)
    for u in [l+.09,(l+r)/2,r-.09]:
        rail(n+' arm',(u,v,h-.61),(u,v-d+.04,h-fall-.02),.016,137)
    rail(n+' tubular nose',(l,v-d+.027,h-fall-.03),(r,v-d+.027,h-fall-.03),.025,137)
def roof(n,l,r,f,b,h,pitch,mat,ridge=.48):
    c=f+(b-f)*ridge;top=h+min(c-f,b-c)*pitch
    for v0,h0,v1,h1 in [(f,h,c,top),(c,top,b,h)]:
        quad(n+' sloping plane',(l,v0,h0),(r,v0,h0),(r,v1,h1),(l,v1,h1),mat)
        quad(n+' underside',(l,v1,h1-.095),(r,v1,h1-.095),(r,v0,h0-.095),(l,v0,h0-.095),131)
        for u in [l,r]:
            quad(n+' edge barge',(u,v0,h0-.095),(u,v1,h1-.095),(u,v1,h1),(u,v0,h0),130)
    for v in [f,b]:box(n+' fascia',l,v-.028,h-.112,r,v+.028,h+.005,130)
    # actual end infill between rafter/plate, not sky holes behind fascia
    for u in [l+.30,r-.30]:face(n+' gable infil',[(u,f+.34,h-.10),(u,b-.32,h-.10),(u,c,top-.12)],132)
    rail(n+' capped ridge',(l-.045,c,top+.035),(r+.045,c,top+.035),.084,mat)
    if mat!=133:
        for i in range(1,math.ceil((r-l)/.43)):
            u=l+i*.43
            for v0,h0,v1,h1 in [(f,h,c,top),(c,top,b,h)]:
                rail(n+' folded standing seam',(u,v0,h0+.01),(u,v1,h1+.01),.014,mat)
    else:
        # exposed scallop faces at eave; main roof has real square-metric tile scan
        for i in range(int((r-l)/.26)):
            u=l+.12+i*.26
            for j in range(6):
                a=j*pi/6;t=(j+1)*pi/6
                quad(n+' wave tile nosing',(u+.075*cos(a),f-.045,h+.015+.05*sin(a)),(u+.075*cos(t),f-.045,h+.015+.05*sin(t)),(u+.075*cos(t),f+.055,h+.065+.05*sin(t)),(u+.075*cos(a),f+.055,h+.065+.05*sin(a)),133)
def curtain(n,l,r,v,bot,top,m,panels=2):
    for i in range(panels):
        x0=l+(r-l)*(i+.015)/panels;x1=l+(r-l)*(i+.985)/panels
        for j in range(8):
            k=j+1;a=x0+(x1-x0)*j/8;b=x0+(x1-x0)*k/8
            y0=v+.038*cos(j*pi/2);y1=v+.038*cos(k*pi/2)
            quad(n+' folded textile',(a,y0,bot+.008*sin(j)),(b,y1,bot+.008*sin(k)),(b,y1,top),(a,y0,top),m)
    rail(n+' rod',(l-.045,v,top+.025),(r+.045,v,top+.025),.016,135)
def counter(n,l,r,f,b,h,top=154):
    box(n+' recessed kick',l+.055,f+.055,.17,r-.055,b-.055,.30,142)
    box(n+' casework',l,f,.29,r,b,h-.04,140,True)
    box(n+' edge trimmed top',l-.04,f-.055,h-.04,r+.04,b+.04,h,top)
def plate(n,u,v,h,r,m):
    cylinder(n,(u,v,h),(u,v,h+.019),r*.77,m,14,r,False)
    cylinder(n+' well',(u,v,h+.005),(u,v,h+.020),r*.4,m,14,r*.925,True)
def lamp(n,u,v,h,drop):
    rail(n+' cord',(u,v,h),(u,v,h-drop+.12),.008,142)
    cylinder(n+' spun shade',(u,v,h-drop),(u,v,h-drop+.16),.18,143,16,.05,False)
def machine(n,u,v,baseH):
    # round glazed doors with thick stepped seal, stamped front, coin slot and actual drum behind glass.
    box(n+' cabinet',u-.36,v,.16+baseH,u+.36,v+.66,1.06+baseH,143,True)
    box(n+' fascia',u-.347,v-.02,.83+baseH,u+.347,v+.012,1.04+baseH,146)
    h=.558+baseH
    def drum(name,y0,y1,rad,r2,m):cylinder(n+name,(u,y0,h),(u,y1,h),rad,m,20,r2)
    drum(' pressed rim',v-.032,v-.055,.256,.244,137); drum(' seal',v-.056,v-.060,.221,.212,142);drum(' recessed dish',v-.061,v-.066,.178,.165,155)
    for k in range(3):
        a=k*2*pi/3;end=(u+.071*cos(a),v-.075,h+.071*sin(a));rail(n+' drum paddle',(u+.12*cos(a),v-.075,h+.12*sin(a)),end,.014,137)
    box(n+' coin slot',u+.14,v-.024,.9+baseH,u+.245,v-.019,.917+baseH,150)
    cylinder(n+' timer',(u-.20,v-.019,.934+baseH),(u-.20,v-.044,.934+baseH),.054,137,12)
def photo():
    lot('E1 Hoshino Shashinkan',3.62,7.30,1)
    a,b=-4.12,4.12;f=.04;back=5.82
    box('terrazzo public room',a,f,.065,b,back,.145,144);box('ceiling panels',a,f,3.15,b,back,3.28,140)
    box('west end party wall',a,f,.145,a+.17,back,3.20,132,True)
    box('rear darkroom wall',a+.145,back-.20,.145,b,back,3.20,140,True)
    # Open corner: photosensitive-paper shop floor visible from street from both faces.
    box('side plinth',b-.17,f,.145,b,1.72,.52,139,True)
    box('right short side jamb',b-.17,f,.52,b,.16,3.18,135,True)
    box('side soffit over glass',b-.165,f,2.55,b,1.72,3.20,132,True)
    box('darkroom return',b-.17,1.72,.145,b,back,3.20,132,True)
    for j in range(2):
        y=f+.14+j*.77
        name='north side return glass '+str(j)
        quad(name,(b-.08,y,.53),(b-.08,y+.74,.53),(b-.08,y+.74,2.55),(b-.08,y,2.55),136);panes.append(B+' | '+name)
        box('return mullion',b-.125,y-.032,.52,b-.035,y+.01,2.55,135)
    # Horizontal pediment wrapping forward shutter bay, shallow barrel canopy over the entrance.
    box('fascia, street side',a,-.045,2.57,b,.27,3.62,146);box('narrow canopy top',a,-.152,3.59,b,.34,3.66,137)
    box('upper parapet in return',b-.21,-.05,3.18,b,back-.21,3.55,146)
    box('analog film lab end pilaster',a+.12,f,.14,-3.61,.37,2.61,132,True)
    box('fixed photo shop display sill',-3.61,f,.145,.55,.30,.46,132,True)
    window('shopfront glass',-3.61,.55,.12,.462,2.55,3,135);collide('fixed display',-3.61,.10,.46,.55,.17,2.55)
    box('entry pilaster',.55,f,.145,.80,.35,2.59,132,True)
    opening('working entrance',.80,2.13,.31,.146,2.55); # door leaf slid entirely behind neighbouring bay
    box('jamb separating fixed sash',2.13,.05,.145,2.24,.29,2.59,135,True)
    box('side display sill',2.24,.06,.145,b-.13,.30,.46,132,True)
    window('deep corner display',2.24,b-.13,.12,.46,2.55,1);collide('corner display',2.24,.10,.46,b-.13,.17,2.55)
    window('open door parked behind corner display',2.25,3.41,.25,.16,2.50,1,135)
    box('shoe rail beneath fixed sash',2.25,.249,.14,3.41,.30,.165,137)
    plaque('family name and photo services',.0,-.083,3.08,5.93,.64,166)
    signblade('double-sided processing sign',1.32,-.17,3.47,.60,1.08,170)
    awning('woven retractable awning',a+.14,2.15,-.05,2.64,.78,.28,147,148)
    roof('standing seam shop roof',a+.10,b-.13,.18,back-.03,3.31,.095,156,.61)
    # Upstairs addition set into back, not a repeated rectangular second storey on every lot.
    box('rear stair enclosure',a+.36,3.66,3.30,a+2.24,back-.32,4.29,132)
    roof('rear service cap',a+.28,a+2.32,3.55,back-.22,4.31,.14,156)
    # Photofinishing counter, open display, a CRT with conical housing, enlarger and processing machine.
    counter('photofinishing counter',-3.61,-.88,1.29,1.91,1.06,154)
    for y,h in [(2.0,.24),(2.0,.83),(2.0,1.42),(2.0,1.98)]:
        box('behind counter stock shelves',-3.72,3.48,h,-.53,3.83,h+.05,154)
    for u in [-3.72,-2.15,-.56]:box('actual plywood uprights',u,3.47,.16,u+.055,3.86,2.11,131)
    for row,h in enumerate([.295,.885,1.475]):
        for i in range(10):
            if (i+row*3)%7==0:continue
            x=-3.6+i*.304;shift=.018*(i%3)
            for k in range(1+(i+row)%3):
                box('assorted boxed 35mm film',x,3.53+shift,h+k*.114,x+.24,3.71+shift,h+(k+1)*.114-.004,151 if (i+row)%3 else 152)
    box('lab processor steel pedestal',.32,3.70,.14,1.84,4.87,1.20,143,True)
    box('lab processor red tray',.36,3.57,.9,1.80,3.76,1.01,163)
    box('scanner body',.46,3.9,1.20,1.3,4.43,1.45,150)
    box('CRT stand',-1.70,1.52,1.06,-1.35,1.76,1.13,142)
    box('CRT case',-1.79,1.48,1.13,-1.24,1.84,1.55,143)
    box('phosphor behind dark glass',-1.72,1.461,1.18,-1.31,1.48,1.48,150)
    for u in (-2.8,-.40,2.0):
        box('ceiling twin tube fixture',u,1.72,3.072,u+.21,2.83,3.15,137)
        for j in range(2):rail('unlit white fluorescent tube',(u+.06+.08*j,1.76,3.067),(u+.06+.08*j,2.79,3.067),.018,157)
    counter('window display case',2.33,3.73,.53,1.18,.68,154)

    # the back room has a partition and a real door-sized opening into it.
    box('partition to processing room',-1.12,4.10,.145,.58,4.20,3.16,140,True)
    plaque('opening hours',.68,.017,1.55,.18,.36,169)
    action('Забрать отпечатки','Под стеклом подписаны бумажные конверты с августовскими плёнками.',(-2.26,1.20,1.02))
    gutter('rear gutter',a+.08,b-.10,back+.02,3.22,b-.16)
def ramen():
    lot('W2 Kikuya ramen',-3.42,-2.425,-1)
    a,b=-3.17,3.17;back=5.30
    room('wood frame shop',a,b,.17,back,.145,2.69,132,139)
    # Tamari-coloured open shop with a genkan recessed behind the engawa: two unequal bays.
    box('left tied timber pier',a,-.015,.14,a+.17,.34,2.98,130,True)
    box('right tied timber pier',b-.17,-.015,.14,b,.34,2.98,130,True)
    box('long mortised head',a,-.004,2.30,b,.32,2.61,131)
    box('entry recessed apron',a+.17,-.125,.06,-.60,.48,.145,139)
    opening('noren open passage',-2.71,-1.35,.28,.145,2.32,131)
    box('low cedar wainscot',-.93,.22,.145,b-.17,.36,.80,130,True)
    window('raised counter sash',-.93,b-.17,.29,.80,2.30,3,135)
    collide('counter sash',-.93,.28,.8,b-.17,.40,2.30)
    box('heavy door pocket',a+.14,.20,.145,-2.72,.37,2.32,130,True)
    box('heavy post separating bays',-1.32,.15,.145,-1.15,.42,2.62,131,True)
    box('sash side post',-1.16,.24,.145,-.93,.39,2.32,130,True)
    for u in [-.63,-.04,.55,1.14,1.73,2.32,2.86]:
        box('lower board joints',u,.204,.18,u+.033,.222,.77,131)
    # Hipped-looking layered low balcony and front roof; residential upper storey with real recessed paired windows.
    roof('low tiled canopy',a-.17,b+.18,-.66,.98,2.51,.25,133,.92)
    gutter('street copper-toned gutter',a-.12,b+.10,-.64,2.49,a+.19)
    room('upstairs quarters',a+.07,b-.11,.67,back-.02,2.82,4.69,132,131)
    box('second storey apron',a+.13,.68,2.80,b-.14,.89,3.23,130)
    box('second storey tie beam',a+.13,.65,4.40,b-.14,.86,4.73,131)
    for u in [a+.11,-.84,.1,b-.28]:box('upper plaster-and-beam division',u,.67,3.21,u+.13,.91,4.44,131)
    box('solid divider plaster upstairs',-.71,.70,3.23,.10,.90,4.44,132)
    window('upstairs sliding room sash',a+.27,-.84,.76,3.23,4.42,2,131,True);window('street workroom sash',.25,b-.25,.76,3.23,4.42,3,131)
    curtain('behind upper window',a+.30,-.85,1.02,3.24,4.39,157);curtain('upper workroom textile',.27,b-.27,1.22,3.23,4.40,158)
    roof('heavy wave tile long ridge',a-.22,b+.16,.12,back+.24,4.78,.43,133)
    # Real suspended noren textile with fold depth. Opening stays clear below the hem.
    curtain('split cotton noren',-2.76,-1.25,.015,1.69,2.23,141,3)
    plaque('painted wood trade sign',1.12,-.185,2.70,2.64,.36,167)
    counter('single run counter',-.65,2.72,1.07,1.65,.98,131)
    for u in [-.36,.48,1.34,2.16]:
        cylinder('stool foot',(u,.72,.15),(u,.72,.19),.14,135,14)
        cylinder('stool stem',(u,.72,.19),(u,.72,.57),.032,137,10)
        cylinder('worn round seat',(u,.72,.57),(u,.72,.62),.16,131,18)
    for i in range(3):plate('stacked dishes',1.72,1.31,1+i*.029,.113,145)
    for z in [.59,1.38,1.84]:box('back wall display rack',.07,4.58,z,2.81,4.85,z+.052,131)
    for j in range(3):
        for i in range(4):
            for k in range(2+i%2):plate('slip glazed rice bowls',.38+j*.94+i*.147,4.62,1.432+k*.018,.068,160 if j%2 else 144)
    box('tile cook line',a+.24,3.55,.14,-.30,4.78,1.09,137,True)
    for u in [-2.46,-1.71,-.94]:
        cylinder('hob',(u,3.92,1.09),(u,3.92,1.13),.18,150,14)
        cylinder('stockpot stainless',(u,3.92,1.13),(u,3.92,1.43),.148,137,18,.152)
    box('cooktop extraction canopy',a+.25,3.40,2.06,-.28,4.79,2.20,137)
    for u in [-2.22,.47,2.21]:lamp('steel pendant',u,1.46,2.58,.39)
    action('Прочесть обеденное меню','У стойки мелом написано: сёю-рамен и холодный ячменный чай.',(-.39,1.00,.98))
def timberhouse():
    lot('W1 Imai house',-4.09,7.115,-1)
    a,b=-4.46,4.49;back=4.75
    # One wing sits deep in its garden while a former joinery workspace reaches the lane.
    room('residence interior',a+.05,b-.12,1.36,back,.24,3.10,162,131)
    box('long plinth under porch',a+.05,.94,.065,b-.13,1.46,.236,139)
    box('recessed rear facade left',a+.08,1.36,.24,-2.82,1.54,3.04,162,True)
    box('window wainscot',-2.82,1.36,.24,.06,1.54,.86,130,True)
    window('living room deep shoji',-2.82,.06,1.45,.86,2.54,4,131,True);curtain('translucent woven screens',-2.78,.02,1.68,.88,2.51,157,3)
    box('midwall plaster',.07,1.36,.24,2.08,1.55,3.04,162,True)
    opening('residential recessed entrance',2.08,3.15,1.43,.24,2.49,131)
    box('closed slatted entry',2.16,1.52,.24,3.06,1.60,2.43,130,True)
    for i in range(8):box('fine entry cedar slat',2.18+.114*i,1.50,.37,2.205+.114*i,1.53,2.29,131)
    box('return wall at hidden genkan',3.15,1.36,.24,b-.13,1.54,3.04,162,True)
    box('upper plaster band',a+.08,1.36,2.54,b-.13,1.54,3.05,162)
    for u in [-2.82,.08,2.08,b-.22]:
        box('exposed porch posts',u,.56,.23,u+.115,.68,3.04,131);box('post shoes',u-.026,.54,.08,u+.147,.70,.24,139)
    roof('lower engawa shed',a-.17,b+.12,.23,3.52,3.03,.23,156,.88)
    room('setback upstairs',a+.53,b-1.75,2.02,back-.09,3.22,4.92,162,130)
    box('bedroom wood spandrel',a+.61,2.01,3.21,b-1.80,2.18,3.61,130)
    box('bedroom lintel',a+.61,2.01,4.62,b-1.80,2.18,4.95,131)
    for lo,hi in [(a+.61,-2.97),(-.48,.04),(1.71,b-1.80)]:box('upper plaster patch',lo,2.03,3.60,hi,2.18,4.63,162)
    for lo,hi in [(-2.97,-.48),(.04,1.71)]:
        window('small upstairs bedchamber',lo,hi,2.08,3.60,4.62,2,135);curtain('bedroom gauze',lo+.06,hi-.06,2.32,3.62,4.60,157)
    roof('setback tiled upper volume',a+.21,b-1.36,1.57,back+.25,5.02,.49,133)
    gutter('garden eaves',a-.06,b+.09,.22,3.02,b-.23)
    # Old timber workshop annex on north end, offset in plan, split vertically lit workshop windows.
    room('joinery workshop',a-.03,-2.94,-.025,1.43,.195,2.59,130,139)
    box('workshop lower infill',a+.045,-.017,.19,-3.01,.08,1.08,130,True)
    window('workshop tilt-sash',a+.07,-3.02,.015,1.08,2.35,2,131,True)
    box('joinery lintel',a+.03,-.03,2.35,-2.95,.10,2.60,131)
    roof('workshop standing seam',a-.16,-2.68,-.26,1.62,2.65,.22,149,.75)
    # A low interrupted fence and inset gate, *not* a continuous rail across the whole street shot.
    for l,r in [(a+.15,-2.90),(-1.74,.34),(3.27,b-.12)]:
        box('garden boundary stone curb',l,-.12,.07,r,.02,.31,139,True)
        for k in range(int((r-l)/.145)):
            u=l+.045+k*.145;box('garden timber paling',u,-.067,.31,u+.082,-.016,.87+.037*cos(k*1.8),130)
        for h in [.41,.74]:box('garden timber rail',l,-.002,h,r,.062,h+.042,131)
    action('Осмотреть мастерскую','В старом столярном пристрое открыта фрамуга; внутри пахнет стружкой.',(-3.8,-.3,1.25))
def laundry():
    lot('E3 Hinata laundry',3.12,-7.055,1)
    a,b=-3.02,3.02;back=4.90;f=.46
    room('laundry hall',a,b,f,back,.145,2.94,140,144)
    for u in [a+.10,b-.39]:box('outer concrete cheek',u,-.07,.065,u+.29,f+.14,3.12,139,True)
    box('enamel fascia',a-.055,-.085,2.47,b+.055,.24,3.14,146)
    box('thin alloy crown',a-.08,-.12,3.12,b+.08,.29,3.17,137)
    box('shop display dado',a+.2,f,.145,-.42,f+.13,.59,164,True);box('shop display dado',1.04,f,.145,b-.19,f+.13,.59,164,True)
    for lo,hi in [(a+.19,-.42),(1.04,b-.18)]:
        window('alloy fixed lights',lo,hi,f+.02,.59,2.44,2,137);collide('sealed fixed sash',lo,f,.59,hi,f+.12,2.44)
    opening('recessed open doorway',-.42,1.04,f,.145,2.45,137)
    window('pocketed glazed sliding panel',1.12,2.48,f+.16,.15,2.44,1,137)
    plaque('laundry painted fascia',-.05,-.125,2.80,4.49,.48,168)
    roof('low service metal roof',a-.12,b+.10,.04,back+.12,3.08,.14,156,.62)
    for u in [-2.15,-1.36,-.57,.22,.99,1.76,2.48]:machine('coin washing machines',u,2.68,.0)
    for u in [-2.12,-1.30]:machine('stacked commercial dryers',u,2.68,.915)
    box('laundry folded bench',1.19,.99,.57,2.62,1.43,.64,154,True)
    for u in [1.26,2.43]:box('bench steel foot',u,1.04,.145,u+.065,1.39,.57,137)
    for x in [-1.03,1.01]:box('ceiling tubes',x,1.18,2.80,x+.19,2.38,2.85,157)
    signblade('projected shop sign',b-.16,.16,3.08,.42,.86,168)
    action('Прочесть объявление','На стене прачечной: последняя стирка начинается в восемь вечера.',(-1.47,1.04,1.20))
def make_signs():
    from PIL import Image,ImageDraw,ImageFont
    out=ROOT/'signs';out.mkdir(exist_ok=True)
    fonts='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
    regular='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
    data={166:(1024,128,'375854','e5d7ae','星野写真館','HOSHINO  •  PHOTO SERVICE   /   現 像 ・ プ リ ン ト'),167:(768,108,'514438','e5d7b5','中華そば　菊 屋','自 家 製 麺'),168:(768,96,'d5d5b7','486b66','ひなた コインランドリー','COIN  LAUNDRY'),169:(128,256,'e1ddc1','45524b','営業中','九 時 至 六 時'),170:(160,384,'bcb39b','384e4b','写真','現 像'),171:(768,256,'bfbeab','414e4c','35mm  フィルム','カ ラ ー 現 像  ・  証 明 写 真')}
    for m,(w,h,bg,ink,title,subt) in data.items():
        im=Image.new('RGB',(w,h),'#'+bg);d=ImageDraw.Draw(im)
        if w>h:
            # Sign type built from real glyph outlines, not faux-Asian fantasy type.
            d.rectangle([0,0,w-1,h-1],outline='#'+ink,width=2);size=int(h*(.76 if m==166 else .64));fo=ImageFont.truetype(fonts,size)
            while d.textlength(title,font=fo)>w*.91:size-=1;fo=ImageFont.truetype(fonts,size)
            d.text((w*.5,h*(.43 if m==166 else .37)),title,font=fo,fill='#'+ink,anchor='mm')
            d.text((w*.5,h*.83),subt,font=ImageFont.truetype(regular,int(h*.18)),fill='#'+ink,anchor='mm')
        else:
            for j,ch in enumerate(title):
                d.text((w*.5,.13*h+j*.22*h),ch,font=ImageFont.truetype(fonts,int(w*.62)),fill='#'+ink,anchor='mm')
            d.rectangle([w*.12,h*.70,w*.88,h*.715],fill='#'+ink)
            d.text((w*.5,h*.82),subt,font=ImageFont.truetype(regular,int(w*.15)),fill='#'+ink,anchor='mm')
        im.save(out/f'{m}.png',optimize=True)
        # Signed scene vertex carries the *actual* artwork mean for the native ray tracer and
        # shader t.rgb/mean compensation; this is not a self-illuminating white rectangle.
        rr,gg,bb=im.resize((1,1),Image.Resampling.BOX).getpixel((0,0))
        materials[m]['color']=(rr<<16)|(gg<<8)|bb
        for q in G:
            if q[5]==m:q[2]=materials[m]['color']
def build():
    photo();ramen();timberhouse();laundry();services();street_v2();make_signs()
    # Either the sealed original build or the authoring source in the public release can supply object IDs.
    override=os.environ.get('YOMICHI_R21_SCENE')
    archived=Path(override) if override else next((p for p in [ROOT.parent/'r21-scene.json.gz',ROOT.parent/'sources/r21-scene.json.gz',ROOT.parent.parent/'sources/r21-scene.json.gz',ROOT.parent/'branch/sources/r21-scene.json.gz'] if p.is_file()),None)
    if archived:
        old=json.load(gzip.open(archived,'rt') if archived.suffix=='.gz' else open(archived))
    else:
        old=json.load(gzip.open(SRC, 'rt'))
    oldnames=sorted({r[3] for r in old['geo'] if r[3].startswith(('E1 ','E3 ','W1 ','W2 ','Original shop interior display counter','Counter top, inset real depth','Shop service back partition','Thick original produce tray placeholder'))})
    removedcuts=[r[6] for r in old['cut'] if r[6].startswith(('E1 ','E3 ','W1 ','W2 ','Original shop interior display counter'))]
    result={'schema':'yomichi-street-geometry-v1','units':'metres','uv':'already scaled; 1.0 = one complete texture repeat','geo':G,'cut':cut,'acts':actions,'removeObjects':sorted(set(oldnames+removedcuts)),'removeCuts':removedcuts,'materials':materials,'glassObjects':panes,'origins':axes}
    (ROOT/'street.json').write_text(json.dumps(result,separators=(',',':'),ensure_ascii=False))
    print('faces',len(G),'removed previous objects',len(oldnames),'collisions',len(cut),'glass',len(panes))
exec((ROOT/'services.py').read_text(),globals())
exec((ROOT/'photo_frontage.py').read_text(),globals())
if __name__=='__main__':build()
