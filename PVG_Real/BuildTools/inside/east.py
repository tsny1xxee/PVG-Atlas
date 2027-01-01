"""T2 domestic and international arrivals, public transfer areas and C pier."""
from inside.core import *
from inside.board import INK,AZURE,YEL
from inside import gates
from inside.arrivals import PASSAGES
from inside.structure import *
from inside.people import *
from inside.counters import flights,hanging,mounted,poster,ribbon
from inside.mobility import walkway,glassrail,lift,escalator,sealed
from inside.retail import island,washroom,service,shop
def mf_envelope():
    # Narrow perimeter walk with west-facing gate arms and a lower headroom at the transfer island.
    main=box(592.183,797.13,604.75,1993.64)
    arms=[box(563.943,gates.CONTACT[j]['anchor'][1]-3.793,592.35,gates.CONTACT[j]['anchor'][1]+3.793) for j in (58,60,62,64,80,82,84,86,88)]
    apron=box(466.32,1273.34,593.23,1354.631).difference(box(547.35,1306.32,592.29,1342.113))
    wings=merged([box(582.67,y-10.84,592.24,y+10.84) for y in (1033.,1584.)])
    pads=[box(563.985,y-3.75,593.,y+3.756) for y in (800.929,)]
    return merged([main,apron,wings,*arms,*pads])
def mezzanine(m):
    g=mf_envelope()
    apron=g.intersection(box(466.,1273.34,592.2,1354.631))
    mf=Deck('T2M','T2 MF · 国际到达',9.47,g,'T2',2.963)
    mf.area=g.buffer(-.389,join_style=2)
    outside(mf,g,3.206,MIST,skip=box(604.63,796.,606.,1998.),thin=.139)
    for y in [1310.72,1339.753]:
        escalator(m,mf,468.16,y,-90,'MF  国际到达','2F  行李提取','International Arrivals','Baggage Claim',run=8.164)
        lift(m,mf,474.219,y-6.51,-90,'MF  国际到达','2F  行李提取','International Arrivals','Baggage Claim')
        hanging(mf,482.461,y,2.42,5.997,.566,'行李提取  /  出口','Baggage Claim    Exit',90,ico='bag',arrow='down')
        mf.mark('T2Mdrop'+str(int(y)),'下行 · 行李提取',483.16,y-1.09,-90,'transfer',-5.86)
    # The international arrivals flow stays distinct from the domestic holdroom below.
    mf.zone(apron,'入境与转机')
    service(mf,596.719,1367.473,90.,4,w=7.701,l=3.11,fit=True)
    mf.reserve(bounds(597.876,1159.839,10.24,7.921))
    for j,cy in enumerate((1294.,1332.)):
        hanging(mf,544.829,cy,2.481,8.17,.563,'入境检查  /  行李提取','Immigration   Baggage Claim',90,ico='bag',arrow='up')
        for k in range(10):mf.add('EGate0',541.096,cy+(k-4.5)*2.271,90)
        for k in range(3):
            u=(k-1)*8.2
            mf.add('ArrivalPod',522.637,cy+u,90)
            mf.add('Dispatch0',521.537,cy+u,-90,fit=True)
            hanging(mf,522.626,cy+u,2.519,3.19,.533,'入境','Immigration',90,ico='info')
        hanging(mf,502.881,cy,2.537,5.64,.474,'行李提取','Baggage Claim',90,ico='bag',arrow='up')
        auto_paths(mf,(491.743,cy+2.17),(587.7,cy+2.17),31.5)
    for j,v in enumerate([1033.,1584.]):
        washroom(mf,589.89,v,90,10.991,5.821,'shower')
        mf.mark('T2shower'+str(j),'淋浴间 · '+('83' if j==0 else '69')+' 号口',594.62,v,-90,'service',1.036)
    for j,y in enumerate([1279.74,1347.35]):
        service(mf,569.12,y,180 if j==0 else 0,6,9.64,fit=True)
        waiting(mf,509.12,y,0 if j==0 else 180,cols=3,rows=2,n=1,chance=.247)
    for j,no in enumerate(gates.DNUM):
        x,y=gates.CONTACT[no]['anchor'];right0=x>580.
        if no in [59,89,90]:y={59:1988.21,89:802.65,90:800.94}[no]
        p=mf.frame(604.448 if right0 else 564.296,y,-90 if right0 else 90)
        sealed(mf,p,3.481,2.181,'抵达','Arrivals',tint0=MIST)
        mounted(mf,*p.xy(0,-.268),2.452,4.127,.486,'国际到达   '+str(no),'International Arrivals',p.a,ico='land')
        mf.mark('T2in'+str(no),'D'+str(no)+' 到达',*p.xy(0,-2.517),180-p.a,'arrivegate')
    for k,y in enumerate(np.arange(816.,1974.,52.128)):
        if 1273<y<1355:continue
        heading=0 if y<1299 else 180
        hanging(mf,598.594,y,2.446,5.779,.585,'行李提取  /  转机','Baggage Claim   Transfer',heading,ico='bag',arrow='up')
        if k%2:mf.add('Recycle0',593.4,y+3.3,-90,fit=True)
        if k%4==1:mf.add('Drinking',593.4,y+5.685,-90,fit=True)
        if k%3==2:poster(mf,592.344,y,1.596,3.913,1.866,90,k%5)
    for a,b in [(812.,1272.),(1359.,1980.)]:
        for v in np.arange(a+32.,b-27.,69.774):walkway(mf,598.583,v,0 if v<1300 else 180,41.36,sides=1)
        auto_paths(mf,(596.733,a),(596.733,b),52.91)
    civic(mf,g,2.982,(5.952,6.241),panels=True)
    picture(mf,25,'国际到达 · 夹层',(596.222,1561.866,1.645),(597.425,1536.025,1.828))
    return mf
def domestic(m,b):
    m.parts='EastTransfer'
    for cy in (1506.73,1530.37):
        escalator(m,b,534.673,cy,90,'3F  国内出发','2F  国内候机','Domestic Departures','Domestic Gates',run=13.67)
        lift(m,b,530.036,cy+6.629,90,'3F  国内出发','2F  国内候机','Domestic Departures','Domestic Gates')
        b.mark('Cdown'+str(int(cy)),'前往国内候机区',514.62,cy+1.09,90,'transfer',-6.207)
        m.mark('Cup'+str(int(cy)),'前往国内出发层',539.532,cy-1.09,-90,'transfer',1.34)
        for x in [544.,561.]:
            hanging(m,x,cy,3.643,7.063,.891,'C50 – C98  登机口','Domestic Gates',-90,back=('行李提取','Baggage Claim','bag','up'),arrow='up',ico='air')
    partitions(m,491.43,1256.41,1561.35,[(1273.33,1354.64),(1486.,1516.17)],5.823,.241)
    partitions(m,491.43,1273.32,1354.65,[],3.244,.241)
    partitions(m,1431.781,491.42,530.14,[],5.457,.336,axis=0)
    partitions(m,530.,1256.643,1431.782,[(1344.,1353.)],3.211,.219)
    # Avoid forming a connected shortcut through the baggage hall. Public transfer desks face the pier.
    for j,y in enumerate((1367.,1392.,1417.,1475.,1552.)):
        service(m,536.,y,90 if y<1431 else -90,6 if j%2 else 7,9.234,fit=True)
    for y in (1269.,1322.,1384.,1456.,1551.):
        if y in (1269.,1322.):continue
        shop(m,556.363,y,90,14.629,6.04,n=8 if y>1400 else 2,fit=True)
    island(m,555.526,1485.187,90,3,fit=True)
    # Flight information island and passenger galleries to Wuzhou North, Middle and South.
    island(m,376.422,1409.6,-90,1)
    island(m,387.88,1324.814,-90,2)
    m.mark('T2visit','一站式综合服务 · 2A',378.576,1324.116,87.1,'service',4.9)
    m.mark('T2visit2','T2 到达问讯',365.14,1408.3,87.1,'service',3.5)
    for y,n in [(1314.,0),(1349.,2),(1369.,3),(1387.,16),(1464.,7),(1551.,11),(1598.,13)]:
        service(m,403.,y,-90,n,8.219,3.741,fit=True)
    for i,y in enumerate([1218.,1251.,1284.,1412.,1431.,1482.,1536.,1574.,1607.]):
        if i in [0,8,4]:washroom(m,399.516,y,-90,fit=True)
        else:shop(m,399.766,y,-90,w=14.,l=7.886,n=[0,2,0,1,8,6,11,4,2][i],fit=True)
    for j,y in enumerate(PASSAGES):
        tag=['五洲南路','五洲中路','五洲北路'][j]
        hanging(m,355.333,y,3.5,7.621,.932,'T2 到达  /  出发','Arrivals   Departures',-90,back=(tag+' · T1','Ground Transport   Terminal 1','train','up'),ico='air',arrow='up')
        m.mark('T2walk'+str(j),'T2 · '+tag,362.177,y,-90,'transit',2.59)
    for j,y in enumerate(np.arange(1221.,1611.,9.01)):
        for x in (372.96,389.857):
            waiting(m,x,y,-90 if j%3 else 90,cols=2,rows=2,n=2 if j%3 else 0,chance=.471,spacing=1.912,pairing=True)
            if j%5==1:m.add('Recycle1',x-2.413,y,90,fit=True)
        if j%2==0 and m.can(bounds(381.,y,1.546,1.546),2.43):column(m,381.206,y,5.658,.582)
        if j%3==1:trolleys(m,394.236,y,180)
        if j%9==0:flights(m,385.989,y,3.775,0,3 if y<1420 else 2,5.847,2.4,5.28,arrival=True)
        if j%3==0:guest(m,m.frame(369.,y,-90),rot=rng.randrange(-43,53))
    for x in [365.2,384.21,396.678,504.3,560.78]:auto_paths(m,(x,1262.),(x,1559.),35.72)
    picture(m,24,'T2 · 迎客厅',(395.595,1332.86,1.663),(408.01,1331.991,2.453))
def ceiling(m,b,mf):
    # Recess lights below every upline slab. Existing apertures remain open to the escalators.
    low=mf.slabs
    upper=b.slabs.difference(merged(b.holes)).intersection(m.slabs)
    base=upper.difference(low)
    civic(m,base,5.594,(7.973,7.38),panels=True,warm=True)
    civic(m,low.difference(merged(mf.holes)),2.991,(5.921,6.472),panels=True,lampstyle='rail')
    for lo,hi in ((693.93,804.828),(1985.97,2096.89)):
        gates.roof(m,584.36,lo,hi,False,True)

def c_pier(m,b,mf):
    from inside.exhibits import overnight,whale,play
    m.parts='CPier'
    whale(m)
    play(m,569.624,1176.314,90)
    washroom(m,572.024,1244.616,90,11.874,5.911,'nursery')
    from inside.family import playmat
    m.mark('C77baby','C77 · 婴幼儿友好空间',572.376,1245.854,-103.27,'service',-6.28,0,93)
    playmat(m)
    m.parts='CPier'
    # South tip arrivals hall and north flared end. Move a few close-together podiums to
    # their side of the public departure area, maintaining the order seen at the windows.
    c_end={50:((565.6,2096.9),0),51:((591.2,2096.9),0),52:((551.76,2084.199),90),
        53:((603.37,2096.9),0),54:((551.76,2065.14),90),55:((616.96,2081.3),-90),
        59:((616.96,1991.95),-90),89:((616.96,798.88),-90),90:((551.76,798.86),90),
        93:((616.96,708.74),-90),94:((551.76,708.941),90),95:((606.56,693.92),180),
        96:((563.487,693.92),180),97:((593.117,693.92),180),98:((577.611,693.92),180)}
    for j in range(50,99):
        if j not in gates.CONTACT:continue
        compact=j<56 or j>92
        cap=3.11 if 58<=j<=90 else 4.342
        gates.gate(m,j,'C',override=c_end.get(j),compact=compact,cap=cap)
    # Long-stay and family areas are placed before the ordinary gate seating.
    for x,y,a,k,title in [(598.181,1472.14,-90,3,'C71'),(570.172,745.3,90,4,'C91-98'),(598.16,776.2,-90,3,'C91')]:
        if not overnight(m,x,y,a,k,title,4):print('Review overnight area',title)
    for xx,yy,aa in [(584.,739.,0),(581.942,2056.4,90)]:
        relax(m,xx,yy,aa,w=13.91,l=9.77,n=3,fit=True)
    for y,side in [(1138.,1),(1634.,-1),(1916.,1),(846.,1),(1115.,1),(1450.,1)]:
        if side==-1:
            washroom(m,572.335,y,90,11.037,6.49,fit=True)
        else:washroom(m,597.029,y,-90,11.037,6.49,fit=True)
    # Glazed end recliners look out over the apron. Carpet stops at the main through-aisle.
    gates.carpets(m,584.36,808.,1147.,20.22,3)
    for a0,b0 in [(808.,1147.),(1255.,1576.),(1577.,1983.)]:
        if a0>=1255:gates.carpets(m,584.36,a0,b0,20.22,3)
        gates.bands(m,584.36,a0,b0,(1,-1) if a0!=1255 else (1,),n=0,width=20.436,frequency=13.941,shops_ok=False)
    for y in (1202.71,1223.332):
        waiting(m,599.015,y,-90,cols=4,rows=3,n=0,chance=.377,carp=3)
    # Shops away from the low-ceiling zone under the arrival bridge fingers.
    for j,cy in enumerate((867.718,904.271,981.61,1073.142,1153.15,1415.52,1609.3,1703.715,1775.81,1841.51,1903.47,2027.37)):
        shop(m,572.597,cy,90,13.131,7.936,[2,0,3,8,1,6][j%6],fit=True)
    for a0,b0 in ((695.,790.),(1999.99,2095.8)):
        for j,y in enumerate(np.arange(a0+8.62,b0-5.,10.663)):
            for x in (561.,573.,596.04,608.66):
                waiting(m,x,y,90 if x<584 else -90,2,3,n=0,chance=.477,carp=3,pairing=False)
            potted(m,(590.626,y))
            if j%2:m.add('Totem0',578.,y,90,fit=True)
    # The main walk remains visible under the transverse MF sleeves. Use the low datum
    # only where the mezzanine is actually present.
    def ceiling(x,y):return 3.079 if mf.slabs.intersects(bounds(x,y,8.9,4.1)) else 5.641
    for y0,y1,n,s in [(800.,1154.,'C50 – C79','C80 – C98'),(1248.,1571.,'C50 – C73','C75 – C98'),(1571.,1989.,'C50 – C69','C71 – C98')]:
        gates.guided(m,584.34,y0,y1,n,s,ceiling,step=67.),
    for y in (1181.,1232.043):
        hanging(m,584.36,y,3.842,7.717,.967,'C50 – C77','Boarding Gates',0,5.597,back=('C79 – C98','Boarding Gates','air','up'),ico='air',arrow='up')
    picture(m,31,'C 区 · 候机长廊',(588.864,1648.991,1.645),(584.56,1627.,2.03))
    picture(m,32,'C79 · 儿童活动区',(578.17,1170.6,1.658),(568.,1176.96,1.831))

