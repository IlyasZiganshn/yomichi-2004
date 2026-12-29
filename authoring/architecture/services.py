# Additional explicitly requested gameplay fixtures. Executed in build_street author's namespace.
def services():
    lot('E3 Hinata laundry',3.12,-7.055,1)
    L,R,F,BK,H=3.16,4.025,.58,1.25,1.84;c=(L+R)/2
    box('vending concrete levelling kerb',L-.045,F-.035,.06,R+.045,BK+.035,.135,139,True)
    # Stainless plinth, bent powder-coated steel shell with 25 mm rolled corners,
    # recessed selection shelf, physical product samples and dispensing hatch. No contemporary touch screen.
    box('vending recessed kickplate',L+.045,F+.018,.135,R-.045,BK-.014,.224,142)
    points=[(L+.030,F),(R-.030,F),(R-.009,F+.008),(R,F+.030),(R,BK-.026),(R-.022,BK),(L+.022,BK),(L,BK-.026),(L,F+.030),(L+.009,F+.008)]
    for j in range(len(points)):
        x,y=points[j];X,Y=points[(j+1)%len(points)]
        if j==0:continue # front face is pierced by the recessed physical bays below
        quad('bent enamel vending body',(x,y,.216),(X,Y,.216),(X,Y,H),(x,y,H),163)
    for j in range(1,len(points)-1):face('rolled metal cabinet cap',[(points[0][0],points[0][1],H),(points[j][0],points[j][1],H),(points[j+1][0],points[j+1][1],H)],163)
    box('vending frame left',L+.02,F,.219,L+.075,F+.178,H,163);box('vending frame right',R-.19,F,.219,R-.02,F+.178,H,163)
    box('vending deep slotted top',L+.075,F,1.696,R-.19,F+.16,H,140)
    box('vending cash door',L+.075,F,.218,R-.19,F+.06,.62,163)
    box('vending display liner',L+.064,F+.150,.620,R-.187,F+.18,1.698,140)
    box('vending dispensing hatch recess',L+.160,F-.005,.321,R-.246,F+.01,.49,142)
    box('vending hinged retrieval flap',L+.17,F-.013,.389,R-.256,F+.004,.478,138)
    for i,h in enumerate([.673,1.004,1.335]):
        box('selection shelf',L+.07,F+.012,h-.036,R-.18,F+.162,h,140)
        box('pushbutton rail',L+.072,F-.006,h-.065,R-.181,F+.015,h-.04,135)
        for j in range(5):
            u=L+.123+.106*j
            cylinder('round vend button',(u,F-.008,h-.052),(u,F-.015,h-.052),.014,143,8)
            if (i+j)%3:
                cylinder('aluminium selected drink',(u,F+.086,h+.001),(u,F+.086,h+.155),.033,(145,151,152,160,140)[(i*2+j)%5],10)
                cylinder('rolled can ring',(u,F+.086,h+.155),(u,F+.086,h+.159),.032,137,10)
            else:
                cylinder('tea bottle body',(u,F+.087,h+.001),(u,F+.087,h+.145),.031,145,10)
                cylinder('bottle shoulder',(u,F+.087,h+.145),(u,F+.087,h+.176),.031,143,10,.015,False)
                cylinder('bottle screwcap',(u,F+.087,h+.176),(u,F+.087,h+.191),.016,145,10)
    p='clear machine cover';quad(p,(L+.074,F+.008,.621),(R-.19,F+.008,.621),(R-.19,F+.008,1.697),(L+.074,F+.008,1.697),136);panes.append(B+' | '+p)
    box('vending coin recess',R-.165,F-.008,.815,R-.055,F+.018,.990,135)
    box('vertical coin slot',R-.114,F-.014,.896,R-.105,F-.006,.961,142)
    for j in range(8):box('compressor grille slot',R-.155,F-.007,.31+.025*j,R-.065,F+.004,.32+.025*j,142)
    collide('vending machine body',L,F,.135,R,BK,H)
    p=list(W((c,F-.03,1.13)));actions.append({'pos':p,'placeId':'vending','action':'vend','label':'Выбрать напиток','text':'Холодный ячменный чай','range':1.45,'front':[-1,0,0]})
    lot('E1 Hoshino Shashinkan',3.62,7.30,1)
    # Blade toward +u, on blank upper side return of the actual photo-lab processing wall.
    u=4.13;v=2.41;h=2.09
    box('wall condenser masonry brackets',u-.03,v-.31,h-.04,u+.34,v-.265,h+.015,138)
    box('wall condenser masonry brackets',u-.03,v+.263,h-.04,u+.34,v+.31,h+.015,138)
    box('wall condenser rounded-edge housing',u+.045,v-.36,h+.009,u+.335,v+.366,h+.521,143)
    cylinder('condenser fan shroud',(u+.336,v-.063,h+.264),(u+.345,v-.063,h+.264),.213,142,22)
    for i in range(5):
        A=2*pi*i/5;T=A+.64;V=v-.063;H=h+.264
        quad('cambered impeller blade',(u+.35,V+.045*cos(A),H+.045*sin(A)),(u+.351,V+.175*cos(A+.18),H+.175*sin(A+.18)),(u+.348,V+.166*cos(T),H+.166*sin(T)),(u+.347,V+.059*cos(T+.15),H+.059*sin(T+.15)),138)
    for r in [.075,.122,.167,.201]:
        for j in range(18):
            A=j*2*pi/18;C=(j+1)*2*pi/18
            rail('condenser concentric wire grille',(u+.355,v-.063+r*cos(A),h+.264+r*sin(A)),(u+.355,v-.063+r*cos(C),h+.264+r*sin(C)),.0038,143)
    for j in range(5):
        A=j*pi/5
        rail('fan guard radial brace',(u+.357,v-.063-.205*cos(A),h+.264-.205*sin(A)),(u+.357,v-.063+.205*cos(A),h+.264+.205*sin(A)),.004,143)
    rail('insulated refrigerant pair',(u+.12,v+.366,h+.11),(u+.12,v+.56,h+.11),.023,143)
    rail('insulated refrigerant pair',(u+.12,v+.56,h+.11),(u-.09,v+.56,h+.11),.023,143)
