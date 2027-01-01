"""T1 / T2 check-in halls. The transverse site axis flips from T1 to T2."""
from inside.core import *
from inside.counters import hanging,flights,mounted,ribbon,poster
from inside.board import INK,WHITE0,AZURE,YEL
from inside.structure import *
from inside.mobility import slide,escalator,glassrail,lift,sealed
from inside.retail import washroom,shop,service,island
from inside.people import *
from kerbside import entrances
ZONE='ABCDEFGHJKLM'
T1_D=entrances('T1');T2_D=entrances('T2')
def hall_area(t):
    if t=='T1':
        g=merged([box(-231.,1213.,-103.,1615.),box(-286.6,1215.,-230.77,1604.),box(-323.5,725.7,-286.5,2099.7)])
        for no,y in T1_D:g=g.union(box(-103.15,y-4.167,-96.31,y+4.167))
    else:
        g=merged([box(353.5,1207.,491.5,1621.),box(491.417,1256.39,564.,1561.5),t2pier()])
        for no,y in T2_D:g=g.union(box(346.82,y-4.167,353.67,y+4.167))
    return g
def t2pier():
    return merged([box(563.86,693.4,604.86,2097.4),box(551.76,693.9,616.96,804.9),box(551.76,1985.9,616.96,2096.9)])
def new_departures():
    a=Deck('T13','T1 3F · 出发层',12.10,hall_area('T1'),'T1',4.563)
    b=Deck('T23','T2 3F · 出发层',13.00,hall_area('T2'),'T2',5.369)
    # Trim the boarding-deck asphalt tongues under the existing kerb and roof end trims.
    for d in [a,b]:
        t=d.city
        if t=='T2':
            keep=box(344,790.84,621,1999.9)
            d.slabs=d.slabs.intersection(keep)
            d.area=d.slabs
        d.info=dict(terminal=t,gates='1–32' if t=='T1' else 'D58–90')
        f=d.area
        d.area=f.buffer(-.43,join_style=2)
        if t=='T1':
            d.area=d.area.difference(merged([box(-232,1211,-102,1216.4),box(-232,1611.8,-102,1616)]))
            d.zone(box(-207.99,1213,-92,1615),'值机大厅')
            d.zone(box(-286.2,1440,-208,1615),'国内出发')
            d.zone(box(-286.2,1213,-208,1440),'国际及地区出发')
        else:
            d.area=d.area.difference(merged([box(352.,1206.,491.5,1208.27),box(352,1619.37,491.5,1624)]))
            d.zone(box(343.,1207,469,1622),'值机大厅')
            d.zone(box(469,1472,563.83,1562),'国内出发')
            d.zone(box(469,1256.,563.83,1472),'国际及地区出发')
    return a,b
def doorway(d,n,cy):
    west=d.city=='T1'
    a=90 if west else -90
    f=d.frame(-103. if west else 353.5,cy,a)
    m=d.use('m','Wall')
    slide(d,f.shift(0,-4.011),4.333,2.86)
    slide(d,f.shift(0,.048),4.34,3.06)
    for k in [-1,1]:
        f.box(d.use('glass','Wall'),3.233*k,0,2.01,2.17,.044,4.044,GLAZE)
        d.block(f.shape(3.217*k,-.049,2.184,.17),'entry glazing',True)
        d.block(f.shape(3.217*k,-4.04,2.184,.17),'vestibule',True)
        d.block(f.shape(3.25*k,-6.16,2.096,.29),'bollard',True)
        f.box(m,3.24*k,.011,1.337,2.126,.072,.107,SKY)
        for u in [-3.86,-2.229]:f.box(m,k*abs(u),0.,2.234,.086,.103,4.488,MIST)
    f.box(m,0,.018,3.784,8.744,.418,1.421,STEEL)
    f.box(m,0,.254,3.739,8.617,.149,1.244,BLUE)
    f.sign(d,0,.337,3.743,8.538,1.211,'%d 号门    出发'%n,'Door  %02d      Departures'%n,180,ico='exit',px=131)
    f.sign(d,0,-.196,3.743,8.538,1.211,'欢迎来到上海浦东国际机场','SHANGHAI PUDONG INTERNATIONAL AIRPORT',0,px=112)
    f.rect(d.use('carpet','Lounge'),0,-1.894,.026,4.79,3.803,mat('414c56',.9))
    f.rect(d.use('carpet','Lounge'),0,1.768,.026,6.466,3.337,mat('35465f',.9))
    f.rect(m,0,3.463,.031,6.465,.045,STEEL)
    d.reserve(f.shape(0,3.5,6.929,7.105))
    d.spot(*f.xy(0,-2.3),3.498,6.7,.84)
    d.mark(d.city+'door'+str(n),'%s · %d 号出发门'%(d.city,n),*f.xy(0,-5.51),-a,'door')
    if n in ([1,7,15] if west else [20,24,29]):
        tactile(d,f.xy(0,3.57),f.xy(0,9.412))
def marker(d,f,letter,west,k):
    m=d.use('m','Signs')
    face=BLUE if west else mat('132b5b',.34,.11)
    # Four-sided blue pylons on T1. Suspended long fabric banners in the T2 hall.
    for side in [-1,1]:
        u=0;v=side*(16.431 if west else 18.342)
        pp=f.shift(u,v)
        if west:
            pp.box(m,0,0,2.731,1.237,1.407,5.457,face)
            pp.box(m,0,0,.126,1.42,1.59,.229,STEEL)
            pp.box(m,0,0,4.661,1.673,1.706,1.826,face)
            pp.box(m,0,0,5.628,1.698,1.729,.095,MIST)
            d.block(pp.shape(0,0,1.38,1.52),'Check-in ID')
            for off in [0,90,180,270]:
                p=pp.shift(a=off)
                p.sign(d,0,-.86,4.683,1.632,1.749,letter,'值机',style='zone',px=142,power=1.36)
            pp.sign(d,0,.714*side,2.067,1.116,2.446,letter+' 岛','CHECK-IN',180 if side>0 else 0,style='flight',idx=k%3,px=452)
        if not west or side==-1:
            if west:pp=pp.shift(0,-4.35)
            pp=pp.shift(a=-pp.a)
            h=(9.49 if west else 10.939)
            top=(t1top(pp.x,pp.y) if west else t2top(pp.x,pp.y))-d.z-1.394
            w=2.21 if west else 2.417
            length=min(6.65 if west else 8.83,top-h+3.7)
            if length<2.61:continue
            mid=h-3.7+length/2
            pp.box(m,0,0,mid,w,.102,length,face)
            for s in [-1,1]:
                pp.sign(d,0,.054*s,mid,w-.031,length-.017,letter,'CHECK-IN',180 if s>0 else 0,style='banner',hi=WHITE0 if west else YEL,px=309,power=.983)
            pp.box(m,0,0,mid+length/2,w+.11,.14,.094,STEEL)
            for s in [-1,1]:
                pp.pole(m,s*w*.402,0,mid+length*.5,max(.1,top-mid-length/2+.136),.029,STEEL,7)
def checkrow(d,y,k):
    west=d.city=='T1'
    f=d.frame(-158.81 if west else 422.09,y,90 if west else -90)
    letter=ZONE[k]
    domestic=k<3 if west else k>=9
    m=d.use('m','CheckIn');l=d.use('lamp','CheckIn')
    count=13 if west else 15
    length=count*2.147
    marker(d,f,letter,west,k)
    # Central spine is solid behind the check-in desks. It has no walkable back-of-house.
    f.box(m,0,0,1.173,.827,length+1.17,2.343,MIST)
    f.box(m,0,0,2.344,.882,length+1.25,.122,STEEL)
    f.box(m,0,0,3.442,5.693,length+1.439,.19,MIST)
    f.box(m,0,0,3.589,5.449,length+1.193,.247,IVORY)
    f.box(m,0,0,3.745,3.226,length+.906,.131,BASE)
    if not west:
        for n in range(6):
            f.box(m,-1.817+n*.721,0,3.826,.172,length+.914,.096,STEEL)
    for s in [-1,1]:
        f.box(l,s*2.71,0,3.36,.164,length+.969,.04,LED)
        f.box(m,s*2.779,0,3.537,.193,length+1.419,.118,BLUE if west else BRASS)
        f.box(m,s*.443,0,2.534,.171,length+1.127,1.715,IVORY)
        line=f.shift(2.13*s,a=90*s)
        for j in range(count):
            # q.f towards counter zone. The sign faces outwards.
            u=(j-(count-1)/2)*2.147
            p=line.shift(u)
            style=1 if k in (0,1,7,10) and j>=4 else 2 if j==0 or k==9 else 3 if j in (1,5) else 0
            d.at(p,'Check'+str(style),collide=False)
            if rng.random()<.345 and style!=1:
                d.at(p,'Dispatch'+str(j%2),-.328,.947,180,collide=False)
            if rng.random()<.128:
                d.at(p,'Case'+str((k+j)%8),.59,-.322,dz=.238,collide=False)
            number=letter+str(1+j+(count if s>0 else 0)).zfill(2)
            p.box(m,.599,0,2.951,.586,.162,.414,NAVY)
            p.sign(d,.599,-.092,2.953,.573,.397,number,style='single',px=59,power=1.114)
            p.box(m,.599,0,3.235,.043,.051,.319,STEEL)
            if rng.random()<.103:guest(d,p,-.13,-1.948,bag=False,fit=False,rot=13)
        for sign in (-1,1):
            line.pole(m,sign*(length*.5+.155),0,0.,3.447,.136,MIST,12)
        # Two broad switchback runs, interrupted along the central pedestrian aisle.
        for j in range(4):
            from0=-length*.44+(2.04 if j%2 else 0.)
            to0=length*.44-(2.09 if not j%2 else 0.)
            if j==3:to0-=1.012
            v=-3.218-j*1.764
            ribbon(d,line.xy(from0,v),line.xy(to0,v),0 if s==1 else 1)
            if j<3:
                k0=from0 if j%2==0 else to0
                ribbon(d,line.xy(k0,v),line.xy(k0,v-1.741),0 if s==1 else 1,False)
        for j in range(rng.randint(1,7)):
            v=rng.choice([-4.08,-5.86,-7.63])
            u=rng.uniform(-9.352,9.351)
            guest(d,line,u,v,bag=rng.random()<.531,rot=-82 if v==-5.86 else 82)
        for v in (-10,0,10):d.spot(*f.xy(5.11*s,v),4.694,10.357,1.426)
    d.block(f.shape(0,0,6.274,length+.624),'check-in '+letter)
    d.reserve(f.shape(0,0,21.88,length+1.237))
    # Island-end row of self check machines faces the doorways.
    iy=-20.55 if west else -23.63
    for n in [-4,-3,-2,2,3,4]:
        u=n*1.215
        d.at(f,'Kiosk'+str((k+n)%2),u,iy,check=True)
        if rng.random()<.263:guest(d,f,u,iy-1.25,bag=False,rot=rng.randrange(-16,16))
    info='国内值机' if domestic else '国际及地区值机'
    eng='Domestic check-in' if domestic else 'International check-in'
    for u in [-3.644,3.644]:
        hanging(d,*f.xy(u,iy+.354),3.046,3.485,.659,'自助值机','Self Check-in',f.a,top=-1.,back=True)
        for side in [-1,1]:f.pole(m,u+side*1.705,iy+.378,0.,3.08,.053,STEEL)
    hanging(d,*f.xy(0,iy+2.288),5.095,6.479,.982,letter+'   '+info,eng,f.a,top=(t1top if west else t2top)(*f.xy(0,iy+2.288))-d.z-1.449,back=(letter+'   '+info,eng,'air',''),ico='air')
    d.mark(d.city+letter,d.city+' · '+letter+' 岛',*f.xy(-.454,iy-7.71),-f.a,'island',6.71)
    d.zone(f.shape(0,0,22.94,length+9.),letter+' 岛 · '+info)

def portal(d,x,y,a,w,intl,domestic=False,secondary=False,code=''):
    f=d.frame(x,y,a)
    m=d.use('m','Screening');l=d.use('lamp','Screening')
    name='国内出发' if not intl else '国际及港澳台出发'
    en='Domestic Departures' if not intl else 'International Departures'
    p=round(w/4.33)
    pitch=(w-1.197)/p
    h=min(4.207,d.clear-.359)
    f.box(m,0,0,h-.04,w+.641,5.214,.581,IVORY)
    for v in [-2.427,2.427]:f.box(l,0,v,h-.345,w,.167,.093,COOL)
    for s in [-1,1]:
        f.box(m,s*(w*.5-.157),0,h*.5,.364,5.14,h,MIST)
        d.block(f.shape(s*(w*.5-.157),0,.364,5.144),'portal pier')
    for j in range(p):
        u=pitch*(j-(p-1)*.5)
        # The route represents a passenger who has completed airport formalities.
        # Only the public appearance of a generic checkpoint is modelled.
        f.box(m,u-.537,.02,1.315,1.587,.887,2.756,IVORY)
        f.box(m,u-.54,.017,1.273,1.281,.94,2.547,mat('1b3648',.28,.201))
        f.box(m,u-.55,0,.538,1.089,5.84,1.061,MIST)
        f.box(m,u-.55,0,1.083,1.097,5.86,.094,GRAPH)
        for v in [-1.46,1.647]:
            for z in range(4):f.box(m,u-.55,v,1.181+z*.052,.64,.82,.041,mat('76899b' if z%2 else '96a5b7',.37,.174))
        e=u+pitch*.241
        for side in (-1,1):
            f.box(m,e+.813*side,0,1.211,.127,.636,2.463,MIST)
            f.box(m,e+.812*side,-.325,1.362,.074,.036,1.819,SKY)
            d.block(f.shape(e+.813*side,0,.158,.678),'portal')
        f.box(m,e,0,2.442,1.764,.693,.178,STEEL)
        f.box(l,e,-.36,2.443,.835,.035,.074,mat('70ffbd',.34,0,1.97))
        f.box(m,e,-1.677,3.064,1.771,.186,.826,NAVY)
        f.box(m,e,-1.677,3.686,.066,.087,.523,STEEL)
        f.sign(d,e,-1.772,3.059,1.737,.801,str(j+1).zfill(2),'安检  Security',style='zone',hi=WHITE0,px=88)
        d.block(f.shape(u-.538,.017,1.093,5.856),'screen desk')
        d.block(f.shape(u-.538,.017,1.589,.91),'screen desk')
        for v in [-1.439,1.968]:d.spot(*f.xy(u,v),3.641,5.84,.625)
        if j%2==0 and j>0:
            d.at(f,'Dispatch0',u-1.485,1.679,172.,fit=True,gap=.086)
        if not secondary:
            u0=e-.913
            ribbon(d,f.xy(u0,-3.047),f.xy(u0,-8.977),j%2)
            if j%2==0 and j!=p//2:guest(d,f,e,-4.853,bag=False,rot=5.)
    headings=[('安全检查','Security Check','air'),(name,en,'air'),('旅客通道','Passengers','')]
    for k,(t,e,i) in enumerate(headings):
        if k==1 and secondary:t,e='出境检查','International Departures'
        u=(k-1)*w*.316
        f.box(m,u,-2.6,h-.057,w*.313,.345,1.244,BLUE)
        f.sign(d,u,-2.779,h-.057,w*.313-.051,1.201,t,e,ico=i,arrow='up',px=129)
        f.sign(d,u,2.629,h-.05,w*.313-.05,.656,'请携带随身物品','Take your belongings with you',180,px=81)
    d.reserve(f.shape(0,-1.83,w+1.,18.))
    d.mark(code,'国内出发通道' if not intl else '国际出发通道' if not secondary else '出境联检厅',*f.xy(.124,-10.044),-a,'process',3.04)
def barrier_zone(d):
    west=d.city=='T1'
    x=-208. if west else 469.
    a=90 if west else -90.
    data=[(1519.,42.,False),(1324.,48.,True)] if west else [(1518.,38.,False),(1349.,55.,True)]
    top=t1top if west else t2top
    wallheight=6.877 if west else 6.01
    partitions(d,x,1214 if west else 1208,1614 if west else 1620,[(y-w*.5,y+w*.5) for y,w,i in data],wallheight,.364)
    # Glass clerestory above the controlled boundary and opaque returns on the passenger side.
    start,end=(1215,1614) if west else (1208,1620)
    rim(d,(x,start),(x,end),3.093,3.41,.113,STEEL,True,.03,wallheight,False)
    for y,w,intl in data:
        portal(d,x,y,a,w,intl,code=d.city+('Int' if intl else 'Dom'))
        f=d.frame(x,y,a)
        for s in (-1,1):
            u=s*(w*.5+3.917)
            d.at(f,'Totem0',u,-2.669,fit=True)
            f.box(d.use('m','Signs'),u,-.339,3.325,6.26,.225,3.117,DARK)
            f.sign(d,u,-.459,3.325,6.12,2.987,'航班出发','DEPARTURES',style='flight',idx=1 if intl else 0,px=464)
        for v in [-14.583,-23.915]:
            if west and v<-20. and intl:continue
            px=f.xy(0,v)
            hanging(d,*px,5.55,9.61,1.51,'国际及港澳台' if intl else '国内出发','International Departures' if intl else 'Domestic Departures',
                    a,top=top(*px)-d.z-1.414,back=('值机大厅','Check-in Hall','exit','up'),ico='air',arrow='up',px=152)
    if west:
        partitions(d,1440.,-323.56,-208.,[],5.633,.318,axis=0,detail=True)
        d.barrier((-323.5,1440.),(-286.5,1440.),11.64,.259,IVORY,'panel',trim=False)
        # Lower continuous T1 extension and immigration hall.
        partitions(d,-243.21,1215.,1440.,[(1306.,1342.)],4.79,.261,detail=True)
        portal(d,-243.21,1324.,90,36.,True,secondary=True,code='T1IntlHall')
        for j,y in enumerate([1236,1261,1386,1421]):
            shop(d,-279.11,y,90,w=19.,l=7.04,n=[7,6,1,5][j])
            shop(d,-251.934,y,-90,w=16.,l=6.643,n=[3,2,8,10][j])
        for j,y in enumerate([1461.,1484.,1551.,1581.]):
            shop(d,-251.3,y,-90,w=17.8,l=7.,n=[0,2,1,8][j])
        for j,y in enumerate([1257,1406,1468,1572]):
            washroom(d,-236.797 if j<2 else -226.77,y,90)
        for y in [1245.,1287.,1361.,1415.,1457.,1570.,1591.]:
            if y not in (1245.,1570.):service(d,-214.21,y,-90,[3,12,6,7,8,11,15][[1245.,1287.,1361.,1415.,1457.,1570.,1591.].index(y)])
        for y,k in [(1285.,'16 – 32'),(1366.,'16 – 32'),(1483.,'1 – 15'),(1548.,'1 – 15')]:
            hanging(d,-269.,y,3.286,7.32,.939,k+'  登机口','Boarding Gates',90,ico='air',arrow='up',back=('中转服务','Transfer Services','info','up'))
        for y,title,en in [(1324.,'16 – 32    国际出发','International Gates'),(1519.,'1 – 15    国内出发','Domestic Gates')]:
            for j,x0 in enumerate([-220.52,-259.67,-282.65]):
                hanging(d,x0,y,3.666,7.,.911,title,en,90,top=4.628 if x0<-230 else t1top(x0)-d.z-1.444,ico='air',arrow='up',back=('值机大厅','Check-in Hall','exit','up'))
    else:
        partitions(d,1472.,469.,563.86,[],7.049,.356,axis=0,detail=True)
        d.barrier((563.719,1472.),(563.719,1562.),7.415,.321)
        partitions(d,505.8,1256.,1472.,[(1326.,1372.)],7.419,.298,detail=True)
        portal(d,505.8,1349.,-90,46.,True,secondary=True,code='T2IntlHall')
        for j,y in enumerate([1271.,1292.,1314.,1392.,1417.,1444.]):
            shop(d,514.24,y,90,w=18.,l=7.193,n=[7,0,4,5,1,6][j])
            if j%3!=2:shop(d,553.51,y,-90,w=18.24,l=8.363,n=[11,7,0,8,3,2][j])
        for y in (1316.,1447.):washroom(d,552.45,y,-90)
        washroom(d,547.,1492.,-90)
        for y in (1267.,1297.,1403.,1446.,1490.,1553.):service(d,478.4,y,90,6 if y>1400 else 12)
        for j,y in enumerate([1349.,1518.]):
            for u in (485.,522.,550.):
                if j and u>515:continue
                hanging(d,u,y,3.919,8.1,1.04,'D58 – D90    国际出发' if not j else 'C50 – C98    国内出发','International Gates' if not j else 'Domestic Gates',
                        -90,top=5.783 if u<490 or u>540 else 8.77,ico='air',arrow='up' if not j else 'down',back=('值机大厅','Check-in Hall','exit','up'))
    # Visible public sides of sealed rooms.
    for ylo,yhi in ((1218.,1288.),(1373.,1483.),(1551.,1610.)):
        for i,y in enumerate(np.arange(ylo+2.71,yhi-2.43,12.8)):
            f=d.frame(x,y,a).shift(0,-.26)
            if i%4==0:sealed(d,f)
            else:poster(d,*f.p,2.348,7.124,2.687,f.a,i%5)
def connect_front(d,lower):
    west=d.city=='T1'
    x=-110.51 if west else 367.53
    ys=[1277.,1428.,1575.] if west else [1271.17,1362.33,1522.68]
    a=90 if west else -90
    for i,y in enumerate(ys):
        f=lower.frame(x,y,a)
        r=escalator(lower,d,x,y,a,'3F  出发 / 值机','2F  到达 / 交通中心','Departures   Check-in','Arrivals   Ground Transport',run=12.158 if west else 13.794)
        lift(lower,d,*f.xy(6.48,r-4.1),a+180,'3F  出发大厅','2F  交通中心','Departures','Ground Transport')
        d.mark(d.city+'down'+str(i),'交通中心 · 下行扶梯',*f.xy(1.09,r+4.103),180-a,'transfer',-8.)
        lower.mark(d.city+'up'+str(i),'出发大厅 · 上行扶梯',*f.xy(-1.09,-3.9),-a,'transfer',2.)
        if i==1:picture(d,5 if west else 6,'出发层 · 扶梯',join(f.xy(-4.39,r+5.57),1.671),join(f.xy(0,r-2.73),0.82))

def mainhall(d):
    west=d.city=='T1';a=90 if west else -90
    end=-103. if west else 353.5
    xx=-194.45 if west else 458.80
    # Island axes run in opposite directions on the two terminals.
    yz=np.linspace(1585.,1243.,len(ZONE)) if west else np.linspace(1238.,1590.,len(ZONE))
    for k,y in enumerate(yz):checkrow(d,y,k)
    doors=dict(T1_D if west else T2_D)
    info=7 if west else 24
    fy=doors[info]
    f=d.frame(end,fy,a)
    island(d,*f.xy(0,17.193 if west else 21.3),a,kind=0)
    flights(d,*f.xy(0,16.387 if west else 20.5),8.101,a,0 if west else 3,10.91,3.574,(t1top if west else t2top)(*f.xy(0,16.387 if west else 20.5))-d.z-1.32)
    d.mark(d.city+'info','%s · %d 号门问讯处'%(d.city,info),*f.xy(-2.016,7.53 if west else 10.812),-a-8.,'service',5.81)
    for y0 in ([1575.,1512.,1494.,1464.,1369.,1333.,1236.,1606.,1400.] if west else [1219.,1262.,1295.,1344.,1377.,1434.,1461.,1489.,1544.,1594.]):
        d.reserve(d.frame(end,y0,a).shape(0,2.37,8.27,4.851))
    for n,y in doors.items():
        doorway(d,n,y)
        q=d.frame(end,y,a)
        for s in (-1,1):
            if (n+s)%4==0:trolleys(d,*q.xy(6.379*s,2.28),a-90*s)
            if (n+s)%3==0:d.at(q,'Recycle1',s*5.121,1.104,a=180,fit=True)
            potted(d,q.xy(s*5.1,2.858),0)
        if n!=info:
            d.at(q,'Totem2' if n%2 else 'Totem0',5.14,5.17,33,fit=True)
            d.at(q,'Totem0' if n%2 else 'Totem3',-5.14,5.17,-33,fit=True)
        for side in (-1,1):
            if n==info:continue
            if (n+side)%2==0:guest(d,q,side*3.72,5.48,rot=side*41)
    if west:
        front=[(1575.,1),(1512.,0),(1494.,7),(1464.,11),(1369.,19),(1333.,11),(1236.,1),(1606.,4),(1400.,16)]
        for y,n in front:
            service(d,-106.896,y,-90,n,w=6.438,l=3.137)
        washroom(d,-119.211,1605.42,0)
        washroom(d,-119.211,1222.79,180)
        service(d,-151.,1221.42,180,11,11.464)
        service(d,-150.,1607.,0,7,10.532)
        for i,y in enumerate([1258.,1321.,1384.,1448.,1510.,1573.]):
            for k in (-1,1):
                d.add('Totem0',-184.83,y+k*2.84,90,fit=True)
                potted(d,(-184.83,y+k*4.7))
        for j,y in enumerate([1262.,1351.,1491.,1561.]):
            flights(d,-128.501,y,7.473,90,j%2,9.11,3.629,t1top(-128.501)-d.z-1.46)
    else:
        for i,(y,n) in enumerate([(1219.,4),(1262.,1),(1319.8,11),(1344.,16),(1377.,3),(1434.,3),(1461.,7),(1489.,12),(1544.,1),(1594.,11)]):
            if y==1319.8:y=1295.
            service(d,357.205,y,90,n,w=7.128,l=3.237)
        service(d,416.128,1213.02,180,0,9.734)
        service(d,445.27,1213.05,180,3,8.851,fit=True)
        washroom(d,376.,1216.,180)
        washroom(d,377.,1612.,0)
        service(d,421.,1615.,0,11,11.49)
        for j,y in enumerate([1261.,1326.,1492.,1571.]):
            flights(d,381.,y,7.473,-90,2+j%2,9.61,3.212,t2top(381,y)-d.z-1.46)
        for y in [1244.,1283.,1332.,1399.,1453.,1518.,1572.]:
            potted(d,(446.697,y+3))
            d.add('Totem0',446.653,y,-90,fit=True)
    for i,y in enumerate(np.arange(1233.,1608.,42.53)):
        px=-131. if west else 388.461
        left=ZONE[min(11,int((y-1226.)/32.))]
        right=ZONE[max(0,11-int((y-1226.)/32.))]
        txt='A – C   国内值机' if west else 'J – M   国内值机'
        en='Domestic Check-in'
        btxt='D – M   国际值机' if west else 'A – J    国际值机'
        t=(t1top if west else t2top)(px,y)
        hanging(d,px,y,4.771,7.82,1.042,txt,en,0,t-d.z-1.406,back=(btxt,'International Check-in','air','up'),ico='air',arrow='up')
    # Floor joints, direction strips, glazed end walls and security-side service equipment.
    for u in ([7.5,21.52,32.37,76.11,90.] if west else [8.42,30.26,41.04,91.4,101.53]):
        pos=d.frame(end,1414,a)
        g=pos.shape(0,u,394,.207)
        patch(d.use('floor','Inlay'),g.difference(merged(d.holes)),d.z+.006,mat('827e74',.21,.074),48)
    for q in np.arange(1225.,1604.,8.1):
        f=d.frame(end,q,a)
        r=(q-1225.)/8.1
        for j in (0,1):
            u=13.811+5.94*j if west else 18.64+7.353*j
            if int(r)%4!=2:
                row(d,*f.xy(0,u),a+j*180,2 if west else 0,.49)
                row(d,*f.xy(3.623,u),a+j*180,2 if west else 0,.272)
                if j==1 and int(r)%3==0:potted(d,f.xy(-2.384,u))
            if j==0 and int(r)%2==1:
                d.at(f,'TravelTrolley0',1.164,u+1.173,20,fit=True,gap=.61)
                guest(d,f,2.104,u+2.073,rot=rng.randrange(-60,60))
        if int(r)%4==2:
            if not west:trolleys(d,*f.xy(-2.62,16.426),a)
            d.at(f,'Ficus3',-1.631,20.109,fit=True,gap=.774)
            d.at(f,'Recycle1',0,20.109,fit=True)
            d.at(f,'ATM',1.866,20.109,fit=True)
    for y in (1219.48,1609.14) if west else (1211.35,1616.83):
        for x in ([-173.,-191.] if west else [402.,444.]):
            waiting(d,x,y,0 if y<1410 else 180,n=1,rows=1,cols=3,chance=.621,carp=4)
    for x in ([-112.,-128.,-133.,-177.,-185.79,-199.453] if west else [361.,383.,393.,444.3,449.,455.]):
        auto_paths(d,(x,1221.),(x,1609.),30.,x in (-128.,383.,393.,-133.))
    for x in ([-126.41,-134.14,-178.296,-187.103,-202.3] if west else [381.62,394.94,444.3,450.6,463.4]):
        for i in range(23):
            y=rng.uniform(1223.,1602.)
            p=d.frame(x+rng.uniform(-.43,.43),y,rng.uniform(-172.,172.))
            if not d.can(p.shape(0,0,2.1,1.98),.36):continue
            guest(d,p)
            if i%2==0:guest(d,p,-1.,.22,bag=False,rot=-62.)
    for i,y in enumerate(yz):
        x1=-130. if west else 388.
        x2=-193. if west else 457.
        if i<11:auto_paths(d,(x1,(yz[i+1]+y)*.5),(x2,(yz[i+1]+y)*.5),39.)
    if west:
        d.mark('Start','T1 · 7 号门出发厅',-106.71,1447.573,-84.,'start',8.53,0,87)
        picture(d,1,'T1 · 值机大厅',(-127.318,1433.42,1.658),(-150.,1477.,8.106),84)
        picture(d,2,'T1 · 岛区',(-144.185,1444.811,1.645),(-160.,1429.68,2.912),80)
    else:
        d.mark('EastStart','T2 · 24 号门出发厅',357.385,1400.612,92.,'start',8.4,0,87)
        picture(d,3,'T2 · 值机大厅',(386.669,1385.842,1.646),(409.,1456.,8.112),83)
        picture(d,4,'T2 · 值机岛',(403.236,1415.061,1.647),(425.45,1399.36,3.611),79)
def assemble(d,lower):
    west=d.city=='T1';d.parts='Departures'
    hall_crown(d)
    connect_front(d,lower)
    barrier_zone(d)
    mainhall(d)
def ceiling(d):
    if d.city=='T1':civic(d,box(-286.741,1215.07,-230.662,1604.),4.673,(7.722,7.46),d.holes,align=(0,0),lampstyle='rail')
    else:civic(d,box(489.413,1256.46,563.889,1561.32),5.534,(7.828,7.731),d.holes,True,True,lampstyle='rail')

