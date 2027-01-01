"""Road vehicles: curved, swept profiles. Longitudinal axis +Y, tyre patches at z=0.
The same asset generators feed the curb lanes and the open parking decks."""
from geometry import *
tyre=mat('171b1e',.84)
rub=mat('262a2c',.62,.04)
plastic=mat('30363a',.42,.09)
silver=mat('cad1d4',.28,.76)
steel=mat('6b7479',.36,.68)
glass=mat('263f4b',.145,.56)
lights=mat('eaf4ff',.24,.27,2.21)
tail=mat('ee2922',.25,.27,1.16)
darktail=mat('8f181e',.28,.33,.85)
amber=mat('f6b634',.28,.18,1.05)
def smooth(m,rings,col,closed=True,flip=False):
    # A right-handed surface with averaged rings. Normals remain smooth on curved panels.
    a=np.array(rings,float)
    v=np.gradient(a,axis=0)
    u=np.roll(a,-1,axis=1)-np.roll(a,1,axis=1) if closed else np.gradient(a,axis=1)
    n=np.cross(u,v)
    n/=np.maximum(np.linalg.norm(n,axis=2)[:,:,None],1.e-8)
    nt=np.arange(len(a)*a.shape[1]).reshape(a.shape[:2])
    x=nt[:-1];y=np.roll(x,-1,axis=1)
    r=nt[1:];z=np.roll(r,-1,axis=1)
    indices=np.stack((x,y,z,x,z,r),axis=2)
    if not closed:indices=indices[:,:-1,:]
    if flip:
        indices=indices.reshape(-1,3)[:,::-1]
        n*=-1
    m.explicit(a.reshape(-1,3),n.reshape(-1,3),None,col,indices.reshape(-1,3))
def section(x,y,z,w,l,rx,ry=None,n=4):
    ry=ry if ry!=None else rx
    out=[]
    for i,(dx,dy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for a in np.linspace(i*pi*.5,(i+1)*pi*.5,n):
            out.append((x+dx*(w/2-rx)+cos(a)*rx,y+dy*(l/2-ry)+sin(a)*ry,z))
    return out
def cap(m,ring,col,flip=False):
    a=tuple(np.mean(ring,axis=0))
    for b,c in zip(ring,ring[1:]+ring[:1]):
        m.tri(a,c if flip else b,b if flip else c,col)
def wheel(m,x,y,r=.338,spokes=6):
    sign=1 if x>0 else -1
    def ends(t):return (x+sign*t*r,y,r)
    m.tube(ends(-.685),ends(.00),r,tyre,16)
    m.tube(ends(.0),ends(.060),r,tyre,16,.87*r,False)
    m.tube(ends(.061),ends(.08),.89*r,rub,16,.79*r)
    m.tube(ends(.0801),ends(.084),.692*r,silver,16)
    m.tube(ends(.084),ends(.092),.589*r,plastic,16)
    m.tube(ends(.091),ends(.117),.25*r,silver,12)
    m.tube(ends(.117),ends(.12),.114*r,steel,8)
    for j in range(spokes):
        a=j*tau/spokes
        def spoke(angle,v):return x+sign*r*.109,y+v*r*cos(angle),r+v*r*sin(angle)
        m.quad(spoke(a-.28,.23),spoke(a-.11,.62),spoke(a+.08,.62),spoke(a+.19,.23),silver)
def panel(m,p,q,c1,c2,z,z1,col):
    # A small, radiused head lamp or reflector.
    a,b=sorted([c1,c2])
    n=[(a+.047,p,z),(b-.045,q,z),(b,q,z+.041),(b-.018,q,z1-.022),(b-.069,q,z1),(a+.04,p,z1),(a,p,z1-.047),(a,p,z+.04)]
    cap(m,n,col,p<0)
def plate(m,y,z,electric):
    col=mat('4cbb89' if electric else '23608f',.45,.19,.18)
    sign=1 if y>0 else -1
    m.box(0,y,z,.480,.055,.155,tyre)
    m.box(0,y+sign*.03,z,.448,.014,.135,col)
    for i in range(7):
        x=(i-3)*.0565
        # Abstract registration strokes, no real registration number.
        h=.043+(i%3)*.008
        m.quad((x-.016,y+sign*.038,z-h*.49),(x+.016,y+sign*.038,z-h*.49),(x+.016,y+sign*.038,z+h*.42),(x-.016,y+sign*.038,z+h*.53),silver)
def passenger(m,idx,col):
    suv=idx in [1,3,5,8]; taxi=idx in [7,9]
    l,w,h=(4.69,1.878,1.727) if suv else (4.64,1.832,1.498)
    if idx==6:l-=.235
    tintcol=mat(col,.225,.372)
    light=tint(tintcol,1.15)
    sill=.961 if suv else .884
    g=mat('203340' if suv else '2c4450',.152,.48)
    deck=[(.157,.92,.926,.22),(.205,.961,.98,.187),(.365,.994,1.,.215),(.59,1.,.999,.221),
          (sill-.134,1.,.985,.255),(sill-.058,.988,.954,.235),(sill,.952,.887,.201)]
    shell=[section(0,0,z,w*wx,l*ly,r,r*1.44,5) for z,wx,ly,r in deck]
    smooth(m,shell,tintcol)
    cap(m,shell[-1],tintcol)
    cap(m,shell[0],rub,True)
    # Wraparound window ribbon and daylight opening with dark central pillars.
    lower=section(0,-.265,sill-.03,w*.959,l*(.776 if suv else .69),.202,.247,6)
    upper=section(0,-.473 if suv else -.318,h-.087,w*.821 if suv else w*.794,l*(.576 if suv else .406),.168,.216,6)
    middle=[np.mean((a,b),axis=0)*[1.021,1.,1.] for a,b in zip(lower,upper)]
    smooth(m,[lower,middle,upper],g)
    roof=[[(x*1.017,y*1.004,z-.027) for x,y,z in upper],[(x*1.003,y*.997,z+.018) for x,y,z in upper],
          [(x*.929,y*.958,z+.062) for x,y,z in upper],[(x*.785,y*.89,z+.079) for x,y,z in upper]]
    smooth(m,roof,tintcol)
    cap(m,roof[-1],light)
    for i in [0,5,6,11,12,17,18,23]:
        a,b,c=lower[i],middle[i],upper[i]
        m.beam(a,b,.071,.062,tintcol);m.beam(b,c,.076,.066,tintcol)
    for i in [4,13]:
        ids=[(i+j)%24 for j in range(4)]
        for f0,f1 in [(lower,middle),(middle,upper)]:m.ring([f0[j] for j in ids],[f1[j] for j in ids],tintcol,False)
    for side in [-1,1]:
        # Dark A/B pillars, bright belt mouldings, lower rocker panel and mirrors.
        s0=side*w
        m.beam((s0*.479,-.34,sill),(s0*.454,-.36,(h+sill)/2),.11,.064,rub)
        m.beam((s0*.454,-.36,(h+sill)/2),(s0*.401,-.38,h-.052),.10,.067,rub)
        if suv:
            m.beam((s0*.474,-1.327,sill),(s0*.413,-1.423,h-.061),.116,.053,rub)
            m.beam((s0*.31,-1.56,h+.021),(s0*.31,.53,h+.021),.068,.075,steel)
        m.box(s0*.482,-.265,sill-.016,.034,l*(.68 if suv else .582),.035,silver)
        m.box(s0*.486,-.05,.242,.061,2.19,.079,rub)
        for y in [-1.057,-.357,.845]:
            m.beam((s0*.485,y,.241),(s0*.502,y,.66),.009,.01,plastic)
            m.beam((s0*.502,y,.66),(s0*.49,y-.02,sill-.05),.009,.01,plastic)
        for yy in (-.93,-.18):
            m.box(s0*.499,yy,sill-.143,.045,.17,.036,silver)
        m.beam((s0*.456,.762,sill),(s0*.58,.755,sill+.13),.055,.055,rub)
        m.box(s0*.562,.73,sill+.14,.178,.146,.103,tintcol)
        m.box(s0*.564,.651,sill+.144,.164,.02,.084,steel)
        for front in [-1,1]:
            wy=l*(.302 if front>0 else -.295)
            radius=.376 if suv else .332
            wheel(m,side*(w/2+.012),wy,radius,5+idx%4)
            seq=[(s0*.498,wy+cos(a)*(radius+.029),radius+sin(a)*(radius+.029)) for a in np.linspace(-.21,pi+.21,13)]
            m.polyline(seq,0,.041,rub if suv else plastic)
    for sign in [-1,1]:
        y=sign*l*.5
        front=sign>0
        m.box(0,y*.987,.252,w*.77,.097,.102,plastic)
        if front:
            m.box(0,y+.01,.433,1.14,.043,.192,tyre)
            for j in range(3):m.box(0,y+.038,.371+.057*j,1.07,.018,.011,steel)
            m.box(0,y-.002,.611,1.22,.057,.083,steel)
        else:
            m.box(0,y-.015,.637,1.35,.034,.035,silver)
            m.box(0,y-.012,.708,.139,.026,.064,silver)
        plate(m,y+sign*.048,.435 if front else .545,idx in [0,3,5,9])
        for side in (-1,1):
            u,v=side*.443,side*.793
            panel(m,y+sign*.022,y-sign*.029,u,v,.651,.756,lights if front else tail)
            m.box(side*.712,y-sign*.048,.374,.142,.077,.055,lights if front else darktail)
            m.box(side*.843,y-sign*.238,.698,.064,.219,.073,amber if front else tail)
    if taxi:
        m.box(0,-.417,h+.034,.668,.283,.059,rub)
        m.cuboid(boxpts((0,-.419,h+.048),(.307,0,0),(0,.116,0)),boxpts((0,-.419,h+.238),(.243,0,0),(0,.061,0)),mat('bee6d4',.42,.05,1.52))
        for k in [-1,1]:
            m.quad((-.19,-.42+k*.102,h+.093),(.19,-.42+k*.102,h+.093),(.19,-.42+k*.078,h+.179),(-.19,-.42+k*.078,h+.179),'115558')
            for x in np.linspace(-.1,.1,4):m.box(x,-.42+k*.091,h+.134,.014,.028,.042,silver)
def shuttle(m,idx,col):
    w,l,h=2.53,11.85,3.25
    c=mat(col,.39,.23)
    body=[section(0,0,z,w*v,l*(.96+.04*v),.20,.24,5) for z,v in [(.16,.936),(.28,.988),(.90,1.),(1.24,.989),(2.95,.989),(3.15,.95),(3.22,.87)]]
    smooth(m,body,c);cap(m,body[-1],c);cap(m,body[0],rub,True)
    glass=[section(0,0,z,w*.997,l+.03,.202,.246,5) for z in (1.29,2.93)]
    smooth(m,glass,mat('233540',.18,.42))
    m.box(0,-.95,3.312,1.65,4.37,.215,'c8d0cf')
    for y in [-2.34,-1.4,-.46,.48]:
        m.pole(0,y,3.402,.04,.37,rub,12)
        m.pole(0,y,3.442,.025,.136,steel,8)
    for side in [-1,1]:
        m.box(side*1.26,-.11,1.033,.035,11.21,.26,'226583')
        for y in np.linspace(-5.55,5.55,9):m.box(side*1.27,y,2.13,.031,.086,1.67,plastic)
        for y in [-3.3,3.39]:wheel(m,side*1.28,y,.493,8)
        m.box(0,side*5.927,.475,2.32,.092,.16,plastic)
        plate(m,side*5.944,.781,True)
        for sx in [-1,1]:
            m.box(sx*.867,side*5.934,.808,.409,.053,.202,lights if side>0 else tail)
    for y in [-.26,4.84]:
        m.box(1.273,y,1.654,.048,1.29,2.64,rub)
        for a in [-1,1]:m.box(1.303,y+a*.311,1.71,.034,.539,2.129,'264352')
    m.box(0,5.962,2.62,1.61,.038,.394,rub)
    letters(m,'PVG',(0,5.99,2.642),(-.73,0,0),(0,0,.211),amber)
def vehicle(m,index,paint):
    if index>=10:shuttle(m,index,paint)
    else:passenger(m,index,paint)
