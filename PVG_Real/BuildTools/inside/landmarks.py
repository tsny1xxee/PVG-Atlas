"""Passenger museums, public displays and activity areas. Models are illustrative."""
from inside.core import *
from inside.counters import hanging
from inside.people import guest
from inside.structure import carpet
from random import Random

def porcelain(d,f,j):
    """Lathed, hollow glazing, inlaid lines and cobalt arabesques."""
    m=d.use('m','Ceramics')
    ivory,celadon,cobalt,red=mat('faf4e9',.142,.087,.14),mat('8ac7b8',.144,.171,.12),mat('183684',.22,.11),mat('972725',.21,.14)
    enamel=(ivory,celadon,ivory,red,ivory)[j%5]
    shape=[
        [(.00,.131),(.031,.137),(.052,.213),(.107,.263),(.295,.305),(.461,.275),(.527,.208),(.608,.108),(.717,.082),(.887,.094),(.917,.138)],
        [(.00,.14),(.026,.134),(.076,.159),(.231,.229),(.442,.258),(.539,.194),(.657,.096),(.761,.104),(.795,.159)],
        [(.00,.137),(.026,.138),(.049,.185),(.091,.278),(.142,.352),(.214,.395),(.245,.423)],
        [(.00,.174),(.044,.177),(.116,.19),(.38,.294),(.613,.283),(.709,.235),(.795,.138),(.854,.13),(.873,.156)],
        [(.00,.182),(.032,.186),(.06,.233),(.14,.277),(.31,.284),(.481,.258),(.519,.235),(.552,.174),(.581,.18)]][j%5]
    sc=(.81,.73,1.,.913,.888)[(j//3)%4]
    v=[(*f.pt(0,0,z*sc),r*sc,r*sc) for z,r in shape]
    mouth=v[-1]
    v.extend([(mouth[0],mouth[1],mouth[2],mouth[3]-.014,mouth[4]-.014),(*f.pt(0,0,shape[-2][0]*sc),shape[-2][1]*sc-.014,shape[-2][1]*sc-.014),
        (*f.pt(0,0,shape[-2][0]*sc-.027),.01,.01)])
    form(m,v,enamel,32)
    for k in [1,-3,-1]:
        z,r=shape[k]
        rail(m,arcpts(f.x,f.y,r*sc+.002,0,360,33),f.z+z*sc,.006,BRASS if k==-1 else cobalt if enamel==ivory else BRASS,6)
    if j%5==4:
        f.pole(m,0,0,.578*sc,.032*sc,.19*sc,ivory,32,.206*sc)
        f.pole(m,0,0,.61*sc,.096*sc,.206*sc,ivory,32,.069*sc)
        f.pole(m,0,0,.706*sc,.058*sc,.054*sc,BRASS,24,.071*sc)
    if j%5 not in (0,1,3,4):return
    z,r=shape[4]
    # Incised lotus petals sit directly on the outer profile.
    for u in np.arange(0,2*pi,pi/6):
        def bead(delta,h):
            c,s=cos(u+delta),sin(u+delta)
            rho=np.interp(z+h,*np.array(shape).T)*sc+.003
            return (f.x+c*rho,f.y+s*rho,f.z+(z+h)*sc)
        for a in [-1,1]:
            outline=[bead(0,-.087),bead(a*.122,-.028),bead(a*.094,.039),bead(0,.108)]
            for p,q in zip(outline,outline[1:]):m.tube(p,q,.0061,cobalt if enamel==ivory else BRASS,5)
    CTR['Porcelain']+=1

def museum(d):
    # D90 is at the south tip, above the glass balustrade looking onto C98.
    f=d.frame(582.017,796.914,180)
    w=19.34;deep=9.66;h=4.374
    bounds0=f.shape(0,0,w+.142,deep+.147)
    assert d.can(bounds0,.179)
    d.parts='Museum'
    wine=mat('69232c',.504,.111);basalt=mat('363437',.421,.196)
    m=d.m;l=d.use('lamp');glass=d.use('glass')
    d.reserve(f.shape(0,0,w+.46,deep+.451))
    f.rect(d.use('carpet'),0,0,.035,w,deep,basalt)
    f.box(m,0,0,h,w+.295,deep+.21,.198,RUBBER)
    def panel(p,span,v=.0):
        p.box(m,0,v,h*.5,span,.211,h,wine)
        for dz,col in [(.141,DARK),(.241,BRASS),(h-.27,BRASS)]:
            p.box(m,0,v,dz,span,.271,.084 if col==DARK else .018,col)
        d.block(p.shape(0,v,span,.29),'Museum lining')
    panel(f,w,4.711)
    for side in [-1,1]:
        p=f.shift(side*(w/2-.118),0,a=-90*side)
        panel(p,deep)
        p.box(m,0,.126,2.11,deep-.42,.108,3.32,basalt)
        p.sign(d,0,.19,2.115,deep-1.14,2.86,'浦东机场博物馆','PUDONG AIRPORT MUSEUM',a=180,bg='#272832',px=248)
        q=f.shift(side*6.072,-4.695)
        panel(q,7.203)
        q.box(m,0,-.138,2.014,6.865,.102,3.357,basalt)
        q.sign(d,0,-.192,2.014,6.664,3.203,'瓷  ·  韵' if side<0 else '器  ·  物',
            'PORCELAIN' if side<0 else 'FORM AND COLOUR',px=374,bg='#752637' if side<0 else '#185e65',fg='#ffefc7')
        q.box(l,0,-.215,.401,6.529,.032,.039,LED)
        q.box(m,-side*3.56,-.127,1.661,.105,.194,3.302,BRASS)
    f.box(m,0,-4.741,3.828,w+.08,.424,1.081,GRAPH)
    f.sign(d,0,-4.957,3.83,12.71,.945,'浦东机场博物馆','PUDONG AIRPORT MUSEUM',bg='#24262e',fg='#fff5e3',px=195)
    f.sign(d,0,-4.523,3.853,6.74,.72,'出口    D90','Exit  /  Boarding Gates',180,arrow='up')
    f.box(l,0,-4.937,3.313,w+.048,.045,.044,LED)
    f.sign(d,0,4.593,2.802,7.433,1.461,'瓷  ·  韵','PORCELAIN     /     SHANGHAI',bg='#762533',fg='#f3dab1',px=199)
    for x,y in [(u,v) for u in (-7.677,-4.174,-.313,4.174,7.677) for v in (-3.232,-.1,3.232)]:
        f.pole(m,x,y,h-.184,.102,.124,RUBBER,12)
        f.pole(l,x,y,h-.195,.034,.094,LED,12)
    for j in range(4):
        p=f.shift(0,3.514) if j<2 else f.shift((-1 if j==2 else 1)*8.175,0,a=90 if j==2 else -90)
        if j<2:p=p.shift(-5.264 if not j else 5.264)
        p.box(m,0,0,.458,5.153,1.316,.859,DARK)
        p.box(m,0,.546,1.664,5.13,.143,1.884,wine)
        p.box(m,0,0,.91,5.171,1.363,.073,IVORY)
        p.box(m,0,0,2.636,5.216,1.401,.152,BASE)
        for side in (-1,1):
            p.box(m,side*2.512,0,1.733,.096,1.29,1.741,BRASS)
            p.box(l,side*2.419,-.112,1.77,.038,.061,1.477,LED)
        p.box(glass,0,-.656,1.743,5.053,.013,1.672,GLAZE)
        p.box(l,0,-.339,2.55,4.73,.085,.045,LED)
        d.block(p.shape(0,0,5.212,1.444),'Glass showcase')
        for i in range(4):
            q=p.shift((i-1.5)*1.187,-.025,.968)
            q.box(m,0,0,.106 if i%2 else .038,.918,.818,.212 if i%2 else .076,DARK)
            porcelain(d,q.shift(h=.211 if i%2 else .075),j*4+i)
            q.sign(d,0,-.672,-.18,.908,.217,['白瓷','青釉','青花','色釉','盖罐'][(j*4+i)%5],['White glaze','Celadon','Blue and white','Glaze','Lidded jar'][(j*4+i)%5],bg='#46342d',px=68)
        d.spot(*p.xy(0,-.616),2.44,3.368,1.826,'ffe7c4')
    for j,side in enumerate([-1,1]):
        p=f.shift(side*4.21,-.857)
        for i in [-1,1]:
            q=p.shift(i*.937)
            q.box(m,0,0,.51,1.442,1.427,.989,wine)
            q.box(m,0,0,1.025,1.466,1.453,.063,BRASS)
            for a in [0,90,180,270]:
                k=q.shift(a=a)
                k.box(glass,0,-.704,1.661,1.416,.014,1.186,GLAZE)
                k.box(m,-.702,-.702,1.677,.023,.023,1.264,STEEL)
            q.box(glass,0,0,2.271,1.42,1.421,.011,GLAZE)
            q.box(l,0,-.68,1.079,1.294,.032,.032,LED)
            porcelain(d,q.shift(h=1.058),16+2*j+int(i>0))
            d.block(q.shape(0,0,1.492,1.461),'Freestanding case')
        d.spot(*p.xy(0,-.11),3.742,5.624,2.151,'fff0d1')
    d.zone(f.shape(0,0,w,deep),'D90  浦东机场博物馆')
    d.mark('Museum','D90 · 浦东机场博物馆',*f.xy(2.128,-13.358),-f.a-9.,'landmark',2.71,0,85)
    d.mark('Porcelain','浦东机场博物馆 · 陶瓷展',*f.xy(-1.871,-3.481),-f.a-31.,'landmark',-1.,0,88)
    CTR['Museum display cases']+=8

def trunk_jet(d,f,sc=.1055):
    # A scaled presentation of the C919 from this project's apron aircraft.
    import struct
    data=(OUT/'Geometry/Fleet/AC_C919_MU.pvg').read_bytes()
    magic,n,t=struct.unpack_from('<4sII',data)
    assert magic==b'PVGM'
    src=np.frombuffer(data,dtype='<f4',offset=12,count=n*14).reshape(n,14)
    ix=np.frombuffer(data,dtype='<u4',offset=12+n*56).reshape(t,3)
    basis=np.array([[*f.r,0.],[*f.f,0.],[0.,0.,1.]])
    theta=radians(6.1)
    flex=np.array([[1.,0.,0.],[0.,cos(theta),sin(theta)],[0.,-sin(theta),cos(theta)]])
    mat3=flex@basis
    v=src[:,:3]@mat3*sc+f.pt(0,0,0)
    color=src[:,8:].copy()
    color[:,3]*=.74
    color[:,5]=np.maximum(.056,color[:,5]*.133)
    d.use('m','C919').explicit(v,src[:,3:6]@mat3,src[:,6:8],color,ix)

def regional(d,f):
    """Original tabletop model of a rear-engine regional jet, longitudinal local +Y."""
    m=d.use('m','Regional')
    shell=mat('f5fafc',.157,.197,.115)
    dark=mat('202d48',.16,.4)
    blue=mat('1562a0',.19,.219)
    cyan=mat('30ada2',.157,.217)
    # Round nose, tubular cabin, tapered tail and aft nacelles.
    path=[(-1.776,.013,.093),(-1.697,.031,.083),(-1.471,.085,.046),(-1.144,.154,.019),(-.892,.18,.003),(.95,.18,0.),(1.268,.178,-.007),(1.443,.151,-.024),(1.592,.122,-.055),(1.711,.065,-.079),(1.742,.027,-.084),(1.747,.002,-.084)]
    for (v,r,z),(w,t,g) in zip(path,path[1:]):
        f.tube(m,(0,v,z),(0,w,g),r,shell,32,t)
    def wing(coords,w0,w1,c,sg):
        def surface(i,j):
            x,y,z=coords[i];return f.pt(x*sg,y,z+(w0 if i in (0,3) else w1)*j)
        for j in (-1,1):
            pts=[surface(i,j) for i in range(4)]
            if j*sg<0:pts.reverse()
            m.quad(*pts,c)
        for i in range(4):
            p=(i+1)%4
            m.quad(surface(i,-1),surface(p,-1),surface(p,1),surface(i,1),c)
    for sg in [-1,1]:
        wing([(.075,-.508,-.085),(1.382,-.818,.029),(1.382,-.644,.041),(.075,.242,-.063)],.036,.009,MIST,sg)
        wing([(1.361,-.815,.031),(1.414,-.825,.156),(1.414,-.773,.161),(1.361,-.641,.051)],.007,.006,cyan,sg)
        wing([(.023,-1.662,.597),(.592,-1.849,.662),(.592,-1.703,.661),(.023,-1.228,.607)],.015,.009,shell,sg)
        f.line(m,(.102*sg,-.982,.04),(.321*sg,-1.056,.061),.131,.041,MIST)
        xx=.304*sg
        for a,b,r0,r1,c in [(-1.315,-1.216,.053,.091,GRAPH),(-1.216,-.963,.092,.115,shell),(-.963,-.826,.115,.114,blue),(-.826,-.773,.114,.106,STEEL),(-.774,-.768,.09,.09,dark)]:
            f.tube(m,(xx,a,.068),(xx,b,.068),r0,c,24,r1)
        f.tube(m,(xx,-.767,.068),(xx,-.739,.068),.026,CHROME,12,.004)
        for t in np.arange(0.,2*pi,pi/11.):
            f.tube(m,(xx+.026*cos(t),-.763,.068+.026*sin(t)),(xx+.089*cos(t+.201),-.76,.068+.089*sin(t+.201)),.0037,STEEL,5,.006)
        f.tube(d.use('lamp','ARJ21'),(sg*1.405,-.816,.143),(sg*1.405,-.777,.143),.009,
            mat('ff4031' if sg<0 else '65ff98',.21,0.,3.42),9)
        for i in range(28):
            f.box(m,.178*sg,-.799+i*.066,.023,.012,.029,.043,dark)
        f.line(m,(sg*.177,-.895,-.012),(sg*.177,1.202,-.019),.008,.023,cyan)
        for v in (-.889,1.123):
            f.box(m,.178*sg,v,.004,.009,.091,.178,BASE)
            f.box(m,.183*sg,v,.003,.007,.081,.173,shell)
            f.box(m,.187*sg,v,.027,.005,.031,.035,dark)
        m.quad(*[f.pt(sg*x,y,z) for x,y,z in [(.149,1.401,.036),(.097,1.568,.027),(.098,1.477,.084),(.139,1.371,.073)]],dark)
        m.quad(*[f.pt(sg*x,y,z) for x,y,z in [(.098,1.568,.027),(.009,1.627,.017),(.01,1.548,.076),(.098,1.477,.084)]],dark)
    for sg in (-1,1):
        pts=[f.pt(sg*.018,y,z) for y,z in [(-1.616,.127),(-1.019,.109),(-1.426,.613),(-1.688,.613)]]
        if sg<0:pts.reverse()
        m.quad(*pts,blue)
        m.quad(*[f.pt(sg*.019,y,z) for y,z in [(-1.635,.319),(-1.286,.419),(-1.321,.466),(-1.648,.369)]],cyan)
    for y0,z0,y1,z1 in [(-1.616,.127,-1.688,.613),(-1.019,.109,-1.426,.613),(-1.426,.613,-1.688,.613)]:f.line(m,(0,y0,z0),(0,y1,z1),.039,.014,blue)

def aircraft_gallery(d):
    """Wuzhou North, landside display facing the moving walkway."""
    f=d.frame(28.,1547.76,180)
    g=f.shape(0,0,16.34,4.3)
    assert d.can(g,.053)
    d.parts='Aviation'
    m=d.m;l=d.use('lamp');glass=d.use('glass')
    f.rect(d.use('carpet'),0,0,.031,16.52,4.456,BLUE)
    f.box(m,0,1.97,2.534,16.413,.159,5.047,NAVY)
    f.box(m,0,.0,4.74,16.417,4.103,.229,BLUE)
    f.box(m,0,-1.962,4.391,16.49,.267,.831,BLUE)
    f.sign(d,0,-2.099,4.393,12.05,.767,'浦东机场大飞机展示区','AIRCRAFT EXHIBITION     /     PUDONG',px=164,bg='#0a2864')
    f.box(l,0,-2.009,3.961,16.382,.079,.04,COOL)
    f.box(l,0,1.372,4.607,16.382,.063,.043,COOL)
    rng=Random(127)
    for k in [-1,1]:
        f.box(m,k*8.097,0,2.366,.24,4.157,4.732,IVORY)
        f.box(l,k*8.094,-2.101,2.16,.08,.045,3.973,COOL)
        for i in range(12):
            h=rng.uniform(.18,1.074);xx=k*(.261+i*.656)
            f.box(m,xx,1.547,h/2+.114,.63,.512,h,SKY)
            for j in range(1,8):
                if h>j*.121:f.box(l,xx,1.28,j*.115+.089,.358,.024,.012,COOL)
        for i in range(92):
            f.pole(l,k*rng.uniform(.1,7.965),1.826,rng.uniform(.964,4.462),.034,rng.uniform(.007,.022),COOL,7)
        col=mat('197f9d' if k>0 else '1462b7',.24,.32)
        u=3.84*k
        p=f.shift(u)
        p.pole(m,0,0,.044,.293,1.685,GRAPH,48,1.504)
        p.pole(l,0,0,.337,.076,1.521,COOL,48)
        p.pole(m,0,0,.413,.178,1.537,IVORY,48,1.681)
        p.pole(m,0,0,.592,.022,1.543,col,48)
        for r in (.464,1.04,1.474):rail(l,arcpts(p.x,p.y,r,0,360,49),p.z+.621,.009,COOL,6)
        p.pole(m,0,0,.64,1.172,.127,CHROME,16,.074)
        for sg in (-1,1):
            p.tube(m,(0,0,.871),(sg*.39,0,1.611),.034,CHROME,12)
        if k<0:
            trunk_jet(d,p.shift(0,-.117,1.348,121.5),.0975)
            name='C919';tag='干线客机'
        else:
            regional(d,p.shift(0,-.024,1.911,-121.5))
            name='ARJ21';tag='支线客机'
        p.box(m,0,1.833,3.873,5.388,.086,.966,NAVY)
        p.sign(d,0,1.785,3.873,5.313,.887,name,style='single',bg='#132542',px=132)
        p.box(m,0,-1.726,.558,2.786,.374,1.084,BASE)
        p.box(m,0,-1.962,.711,2.827,.138,.737,col)
        p.sign(d,0,-2.036,.711,2.74,.695,tag,name,bg='#0d458e',px=114)
        for offset in [-1.876,1.876]:p.pole(l,offset,0,4.581,.044,.132,LED,12)
        d.spot(*p.xy(0,-.218),3.799,6.82,2.416,'eaf6ff')
    for u in np.linspace(-7.946,7.946,9):f.pole(m,u,-2.041,.01,1.189,.029,CHROME,9)
    f.box(glass,0,-2.045,.65,15.98,.024,1.038,GLAZE)
    f.tube(m,(-8.,-2.047,1.183),(8.,-2.047,1.183),.032,CHROME,10)
    d.block(g,'Aircraft exhibit')
    d.zone(f.shape(0,-1.22,16.52,7.1),'五洲北路 · 大飞机展示区')
    d.mark('Aviation','五洲北路 · 大飞机展示区',*f.xy(-6.443,-3.527),-f.a+50.1,'landmark',6.49,0,95)
    d.mark('Regional','五洲北路 · 支线客机模型',*f.xy(6.617,-3.661),-f.a-46.2,'landmark',5.175,0,93)
    CTR['Aircraft exhibit']+=1
