"""Original interpretive installations based on public passenger photographs, not scanning."""
from inside.core import *
from inside.counters import poster,hanging,ribbon
from inside.structure import carpet,CARPET
from inside.people import row,guest,potted
from inside.board import INK,YEL
BONE=mat('eadcc1',.514,.02,.119)
PALE=mat('fff6dd',.49,.061,.096)
IVORY2=mat('c9b894',.49,.03,.1)
def tapered(m,path,radii,col,sides=9):
    coords=np.array(path,dtype=float)
    if isinstance(radii,(int,float)):radii=[radii]*len(path)
    tangent=np.gradient(coords,axis=0)
    tangent/=np.maximum(np.linalg.norm(tangent,axis=1)[:,None],.00001)
    axis=np.asarray([0.,1.,0.])
    if abs(axis@tangent[0])>.79:axis=np.asarray([0.,0.,1.])
    vertices=[];normals=[];faces=[]
    for i,dp in enumerate(tangent):
        n=norm2(np.cross(axis,dp))
        axis=np.cross(dp,n)
        for j in range(sides):
            v=n*cos(tau*j/sides)+axis*sin(tau*j/sides)
            vertices.append(coords[i]+radii[i]*v)
            normals.append(v)
            if i==0:continue
            a=(i-1)*sides+j;b=(i-1)*sides+(j+1)%sides
            faces.extend([(a,b,b+sides),(a,b+sides,a+sides)])
    m.explicit(vertices,normals,None,col,faces)
    for i in [0,-1]:
        start=i*sides
        for j in range(sides):
            p=vertices[start+j];q=vertices[start+(j+1)%sides]
            m.tri(coords[i],q if i==0 else p,p if i==0 else q,col)
def whale(d):
    """24 m fin whale exhibit along the inland edge of C75, at passenger scale."""
    f=d.frame(564.797,1324.119,90)
    save=d.parts;d.parts='Whale'
    m=d.m;l=d.use('lamp');bone=d.use('flat')
    f.box(m,0,.121,.193,27.77,4.53,.333,IVORY)
    f.box(m,0,.125,.394,27.58,4.35,.116,WHITE)
    f.box(m,0,2.345,2.942,27.813,.269,5.896,GRAPH)
    wallface(d.use('ocean'),f.xy(-13.802,2.194),f.xy(13.802,2.194),d.z+.125,5.616,mat('0873bd',.4,0,.63))
    for u in np.linspace(-13.75,13.75,17):
        f.box(m,u,2.141,2.858,.038,.116,5.653,BASE)
        f.box(l,u,2.016,.585,.081,.151,.253,mat('28caff',.37,.2,6.46))
        f.box(m,u,1.185,5.456,.29,.316,.233,DARK)
        f.box(l,u,1.191,5.319,.214,.266,.051,COOL)
    for s in [-1,1]:
        f.box(m,13.771*s,.211,2.817,.292,4.682,5.639,NAVY)
        for j in range(4):f.box(l,13.614*s,-1.47+j*.978,2.813,.039,.062,5.325,COOL)
    # Vertebrae diminish toward the flukes. A separate rod takes the weight of the skeleton.
    def body(u):
        t=np.clip((u+6.)/18.,0,1)
        return .189+.334*sin(t*tau),3.681+.438*sin(5.014*t)-1.112*t**2+.264*sin(8.981*t+.26)
    def p(u,s=0,h=0):
        y,z=body(u);return f.pt(u,y+s,z+h)
    tapered(m,[p(t,0,-.138) for t in np.linspace(-6.,12.,93)],.027,DARK,7)
    for u in (-7.,-5.73,-3.176,1.877,6.63,10.643):
        v,z=body(u)
        f.pole(m,u,v,.45,z-.526,.032,GRAPH,9)
        f.pole(m,u,v,.41,.169,.12,STEEL,11)
    for i in range(60):
        t=i/59;u=-6.+18.*(1.267*t-.267*t*t)
        r=(.139+.066*sin(t*pi))*(1.-.674*t**3)
        span=.27*(1.-.43*t)
        tapered(bone,[p(u+span*v) for v in (-.54,-.375,0,.415,.54)],[r*.886,r,r*.785,r,r*.949],BONE,11)
        height=.238+.393*(.52+.48*sin(t*pi*3.-1.16))*(1-t)
        tapered(bone,[p(u-.054,0,r*.7),p(u+.012,0,r+.095),p(u+.103,0,r+height*.626),p(u+.157,0,r+height)],
            [r*.638,r*.568,r*.359,r*.261],PALE,7)
        for s in (-1,1):
            length=(.36+.117*sin(t*pi*2.661))*(1-t*.676)
            tapered(bone,[p(u,0),p(u+.041,s*length*.49,.157),p(u+.09,s*length,.058)],[r*.764,.056*(1-.57*t),.073*(1.-.659*t)],BONE,7)
        if i>36:
            tapered(bone,[p(u,0,-r*.6),p(u+.093,0,-r-.192),p(u+.209,0,-r-.26)],[.048,.036,.013],IVORY2)
    for i in range(15):
        u=-5.137+i*.405
        for s in [-1,1]:
            path=[];radii=[]
            width=(.956+.254*sin(i*pi/14))*(.88+.12*i/14)
            for t in np.linspace(.113,2.399-.551*i/14,13):
                path.append(p(u+.299*sin(t)+.415*(i/14)*t, s*width*sin(t+.076),1.145*(cos(t)-.91)-.215))
                radii.append(.049-.017*t/2.36)
            tapered(bone,path,radii,PALE,8)
    # Skull with distinct maxilla, elongated mandibles and blade-like flippers.
    for s in [-1,1]:
        tapered(bone,[p(-12.03,0,.379),p(-10.653,s*.11,.457),p(-8.947,s*.277,.491),p(-7.085,s*.465,.361),p(-6.423,s*.625,.168),p(-5.958,.236*s,.045)],
                [.027,.071,.124,.222,.273,.15],BONE,14)
        tapered(bone,[p(-12.,.006*s,.26),p(-11.276,s*.406,.159),p(-9.385,s*.928,-.026),p(-7.869,s*1.176,-.259),p(-6.921,s*1.015,-.352),p(-6.411,s*.873,-.117),p(-6.266,s*.74,.057)],
                [.063,.104,.113,.162,.176,.179,.101],PALE,12)
        tapered(bone,[p(-8.99,.124*s,.419),p(-8.371,.636*s,.306),p(-7.256,.98*s,.238),p(-6.489,.977*s,.076)],[.064,.103,.168,.176],BONE,12)
        tapered(bone,[p(-6.16,s*.348,.01),p(-6.941,s*.706,.43),p(-7.661,s*.698,.444)],[.281,.331,.109],IVORY2,13)
        tapered(bone,[p(-4.241,s*.744,-.894),p(-3.769,s*1.12,-1.199),p(-3.141,s*1.374,-1.531)],[.157,.174,.095],BONE,11)
        for j in range(4):
            tapered(bone,[p(-3.166,s*1.363,-1.531),p(-2.474,s*(1.219+j*.055),-1.797+j*.12),p(-1.893+j*.186,s*(1.275+j*.057),-1.889+j*.126)],[.052,.037,.016],PALE,8)
    # Close-reading surface with individual labels and a curved lit base.
    f.box(m,0,-2.45,.584,27.624,1.087,1.179,WHITE)
    f.box(l,0,-2.994,.236,27.46,.02,.031,COOL)
    for i,(t,e) in enumerate([('须鲸的世界','Baleen whales'),('长须鲸','Fin whale'),('呼吸与潜行','Diving'),('巨大的骨骼','Skeleton'),('迁徙之旅','Migration'),('海洋与我们','Our ocean')]):
        u=(i-2.5)*4.27
        f.line(m,(u,-2.948,1.175),(u,-1.968,1.535),3.83,.098,PAPER)
        f.sign(d,u,-2.493,1.41,3.593,.939,t,e,style='header',tilt=70.,bg='#10519e',px=105)
    f.box(m,0,1.041,5.438,27.701,2.14,.278,MIST)
    f.sign(d,0,-.046,5.28,12.34,.572,'长须鲸      FIN WHALE     /     Balaenoptera physalus',style='single',bg='#123752',px=82)
    d.block(f.shape(0,-.267,27.891,5.608),'fin whale',check=True)
    d.reserve(f.shape(0,-1.88,28.539,9.024))
    for y in np.linspace(-12.29,12.29,6):d.spot(*f.xy(y,-.75),4.911,7.,1.364,'a3e3ff')
    for u in (-7.41,-2.45,2.225,4.776,9.289):guest(d,f,u,-4.128,False,False,rng.uniform(-31.,31.))
    d.mark('Whale','C75 · 长须鲸展',*f.xy(-5.86,-8.932),-56.4,'landmark',11.3,0,86)
    picture(d,30,'C75 · 长须鲸展',f.pt(-11.521,-6.14,1.814)[:2]+(1.814,),(*f.xy(-3.,0),3.042),88)
    d.zone(f.shape(0,-2.964,30.,15.),'C75 · 长须鲸展')
    d.parts=save
def pod_kit():
    q=kit('SleepPod',112);m=q.m
    # Rounded shell with a recessed portal and fabric lining.
    for i in range(34):
        t0=tau*i/34;t1=tau*(i+1)/34
        def p(t,y,scale):return (cos(t)*1.25*scale,y,1.057+sin(t)*1.041*scale)
        for a,b,c,k in [(-.86,.93,1.,WHITE),(-.872,.871,.914,NAVY)]:
            pts=[p(t0,a,c),p(t0,b,c),p(t1,b,c),p(t1,a,c)]
            m.quad(*(pts if c==1. else pts[::-1]),k)
        m.quad(p(t0,-.86,1.),p(t1,-.86,1.),p(t1,-.88,.913),p(t0,-.88,.913),MIST)
        m.tri((0,.926,1.057),p(t1,.926,1.),p(t0,.926,1.),WHITE)
        m.tri((0,.918,1.057),p(t0,.918,.922),p(t1,.918,.922),mat('435070'))
    bevel(m,0,.092,.392,1.992,1.452,.266,.226,IVORY)
    bevel(m,-.645,.059,.594,.511,.884,.153,.132,mat('f7f5ed'))
    m.box(0,.81,.991,1.593,.112,.044,mat('646abc',.23,0,1.71))
    m.box(0,-.662,.179,1.588,.426,.261,STEEL)
    q.block(0,0,2.523,1.894,r=.189)
def pods(d,x,y,a,k,caption,n=4):
    f=d.frame(x,y,a)
    g=f.shape(0,0,3.035*n+3.741,7.93,r=.89)
    if not d.can(g,.076):return False
    carpet(d,g,k)
    for i in range(n):
        u=(i-(n-1)*.5)*3.047
        d.at(f,'SleepPod',u,1.674,dz=.014)
        f.sign(d,u,.789,.201,.524,.187,str(i+1).zfill(2),style='single',px=42)
    f.box(d.use('wood','Pods'),.392,-3.137,.395,3.044*n-.964,.518,.778,OAK)
    d.block(f.shape(.392,-3.137,3.044*n-.964,.518),'pod planter')
    for u in np.linspace(-1.483*n+1.384,1.483*n-.525,n*3):
        d.at(f,'Ficus'+str(rng.randrange(3)),u,-3.137,dz=.673,scale=.273,collide=False)
    q=f.shift(-1.49*n-.84,-2.883)
    q.box(d.use('m','Pods'),0,0,1.145,1.8,.169,2.28,BLUE)
    q.sign(d,0,-.092,1.387,1.735,1.287,'综合休息区','Multi-Service Rest Area',bg='#182660',px=201)
    q.sign(d,0,-.092,.46,1.728,.524,'安静休息  ·  轻声交谈','Quiet Zone',bg='#1f367e',px=104)
    d.block(q.shape(0,0,1.8,.19),'Rest area')
    d.reserve(g);d.zone(g,'综合休息区')
    d.mark('rest'+caption,caption+'  综合休息',*f.xy(-1.492*n-.817,-1.397),-a+64.,'service',-6.,fov=89)
    return True

def play(d,x,y,a):
    f=d.frame(x,y,a)
    g=f.shape(0,0,15.7,9.16,r=2.)
    carpet(d,g,8,False)
    m=d.use('flat','Family');l=d.use('lamp','Family')
    f.box(d.use('panel','Family'),0,4.366,1.867,15.814,.25,3.731,mat('88cdbc',.523))
    d.block(f.shape(0,4.366,15.814,.29),'family wall')
    f.sign(d,0,4.187,2.56,9.471,1.019,'云朵乐园    儿童活动区','Kids Play Area',bg='#006c82',px=137)
    for i,u in enumerate(np.arange(-6.55,6.81,1.815)):
        f.pole(m,u,-3.072,.022,.397,.492,[SKY,GOLD,RED,TEAL][i%4],16)
        d.block(f.shape(u,-3.072,.969,.969,r=.453),'soft play seats')
    for s in [-1,1]:
        for j in range(4):
            v=(-1.821+j*1.24)
            f.box(m,s*6.64,v,.302,.931,1.184,.548,[SKY,GOLD,RED,TEAL][(j+s)%4])
            d.block(f.shape(s*6.64,v,.931,1.184),'soft blocks')
    # A climb-on toy jet with stubby wings and a blue canopy.
    f.pole(m,0,0,.017,.541,1.391,SKY,27)
    tapered(m,[f.pt(t,0,.957+.031*t) for t in (-2.613,-2.41,-1.632,.427,1.864,2.514)],[.063,.316,.51,.46,.237,.069],WHITE,14)
    f.tube(m,(1.728,0,1.031),(2.514,0,2.013),.211,TEAL,9,.097)
    f.tube(m,(-2.192,0,1.161),(-1.311,0,1.243),.266,SKY,13,.311)
    for s in [-1,1]:
        f.line(m,(-.44,0,.803),(.561,s*2.02,.966),.811,.172,WHITE)
        for u in (-.651,-.274,.101,.476,.851,1.226):f.box(m,u,s*(.442 if u<.6 else .317),1.146,.182,.075,.149,SKY)
    d.block(f.shape(0,0,5.288,4.161,r=1.853),'play jet')
    d.mark('C79play','C79 · 儿童活动区',*f.xy(-.54,-6.811),-f.a,'landmark',1.44)
    d.reserve(g);d.zone(g,'儿童活动区')

def overnight(d,x,y,a,k,caption,n=4):
    """Soft green benches and reading lamps at the free overnight rest areas."""
    f=d.frame(x,y,a)
    w=n*3.034+2.371
    area=f.shape(0,0,w,7.676,r=.944)
    if not d.can(area,.097):return False
    m=d.use('m','Overnight');l=d.use('lamp','Overnight')
    matfloor=mat('91724e',.793,.043)
    patch(d.use('carpet','Overnight'),area,d.z+.023,matfloor)
    for end in (-1,1):
        fn=f.shift(0,end*2.164,a=0 if end==-1 else 180.)
        for j in range(n):
            u=(j-(n-1)*.5)*3.034
            g=fn.shift(u)
            for index,side in enumerate((-1,1)):
                color=mat('315d53' if (index+j)%2 else '5c8c78',.802)
                base=g.shift(.633*side)
                for counter,v in enumerate((-.285,.237,.883)):
                    base.box(m,0,v,.079,1.119,.447,.112,GRAPH)
                    bevel(m,*base.pt(0,v,.253),1.174,.625,.367,.126,color,a=base.a)
                base.line(m,(0,-.392,.378),(0,-.684,1.072),1.195,.216,color)
                base.line(m,(.13*side,-.148,.493),(.19*side,-.441,.893),.541,.211,mat('9abfb0' if j%2 else 'c6c790',.82))
                base.box(m,side*.583,-.143,.532,.113,.948,.252,color)
                for v in [-.262,.376]:base.box(m,0,v,.429,1.069,.016,.011,tint(color,.758))
            g.box(m,0,-.096,.487,.153,1.017,.287,OAK)
            d.block(g.shape(0,.218,2.524,2.038,r=.181),'Recliner')
            # Low side units have a warm recessed desk light and outlet panel.
            if j!=n-1:
                h=g.shift(1.517,-.11)
                h.box(m,0,0,.285,.453,1.051,.527,OAK)
                h.box(m,0,0,.579,.474,1.067,.059,WALNUT)
                h.box(m,0,.533,.391,.336,.053,.129,BASE)
                for du in [-.07,.07]:
                    h.box(m,du,.56,.39,.082,.014,.041,RUBBER)
                    h.box(l,du,.571,.419,.025,.01,.006,COOL)
                h.pole(m,0,-.345,.579,.682,.021,BRASS)
                l.pole(*h.pt(0,-.345,1.232),.174,.155,mat('ffddb3',.27,0,1.863),18,.103)
                d.block(h.shape(0,0,.481,1.072),'Charging point')
            if j%2==1 and end==1:
                d.at(g,'Reader'+str(2+(j%3)),.65,.07,0,dz=.004,collide=False)
                d.at(g,'CabinSpinner1',-.593,1.333,34,fit=True,gap=.043)
        for off in [-1,1]:potted(d,fn.xy(off*(w/2-.672),-.3))
    q=f.shift(-w/2+.395,-1.299)
    q.box(m,0,0,1.205,1.584,.168,2.391,NAVY)
    q.sign(d,0,-.095,1.653,1.556,1.389,'过夜休息区','Overnight Rest Area',bg='#15454b',px=186)
    q.sign(d,0,-.095,.571,1.556,.642,'轻声交谈','Quiet Please',bg='#236357',px=109)
    d.block(q.shape(0,0,1.593,.203),'Rest area sign')
    d.reserve(area);d.zone(area,'过夜休息区')
    d.mark('rest'+caption,caption+'  过夜休息区',*f.xy(w*.5-.432,-.051),-a-89.,'service',-7.,fov=91)
    CTR['Overnight lounge']+=1
    return True
