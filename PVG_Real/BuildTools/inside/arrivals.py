"""Arrival streams, reclaim areas, landside meeting points and public floor links."""
from inside.core import *
from inside.structure import *
from inside.mobility import slide,escalator,glassrail,lift,sealed,walkway
from inside.retail import shop,service,washroom,island
from inside.people import *
from inside.counters import flights,poster,hanging,mounted,ribbon
from inside.board import INK,AZURE,WHITE0,YEL
from inside import halls,gates
from kerbside import entrances
PASSAGES=(1264.,1409.6,1554.)
def area_mid():
    west=merged([box(-154.63,1214.62,-102.934,1612.71),
        box(-323.48,725.83,-293.278,2099.57),box(-293.53,1215.15,-193.72,1603.8)])
    east=merged([box(353.454,1208.0,491.51,1620.2),box(491.42,1256.28,564.415,1561.57),halls.t2pier()])
    middle=[box(-103.1,y-7.37,353.63,y+7.37) for y in PASSAGES]
    middle.extend(box(-43.631,y-9.033,295.28,y+9.033) for y in PASSAGES)
    middle.extend([box(118.451,1216.,130.241,1595.18),box(134.77,1216.,148.64,1595.18)])
    middle.append(box(159.024,1263.,214.663,1555.))
    return merged([west,east,*middle])
def prepare():
    m=Deck('Mid','2F · 到达与换乘',5.91,area_mid(),'PVG',4.731)
    m.area=m.area.buffer(-.36,join_style=2)
    # The corner bridge shells project at oblique angles inside the flared glass.
    for u,v,w,h in [(551.68,701.,555.,709.),(553.,693.38,562.61,696.94),(607.36,693.38,614.,696.97),(613.667,697.,617.,703.53),
                      (551.68,2087.41,554.938,2095.),(554.195,2093.694,561.414,2097.4),(605.73,2093.792,612.,2097.414),(614.04,2084.43,617.,2092.97)]:
        m.block(box(u,v,w,h),'corner bridge',True)
    m.zone(box(-154.63,1214.62,-102.,1612.71),'T1  公共通道')
    m.zone(box(-323.5,725.,-193.68,2100.),'T1  到达与中转')
    m.zone(box(353.43,1207.,408.683,1621.),'T2  迎客厅')
    m.zone(box(408.63,1207.,491.52,1622.),'T2  行李提取')
    m.zone(box(491.52,1246.,563.86,1562.),'T2  到达与中转')
    m.zone(box(551.7,692.,620.,2098.),'T2  国内候机厅')
    a=Deck('T11','T1 1F · 到达层',.125,box(-229.21,1215.5,-103.057,1612.86),'T1',4.943)
    a.zone(box(-152.,1215.,-102.88,1615.),'迎客厅')
    a.zone(box(-230.,1215.,-152.,1615.),'行李提取')
    east=box(353.533,1209.32,403.314,1619.1)
    b=Deck('T21','T2 1F · 地面交通',.126,east,'T2',4.723)
    a.area=a.area.buffer(-.397,join_style=2);b.area=b.area.buffer(-.397,join_style=2)
    return a,m,b
def baggage_kit():
    for i in range(8):
        obj=ASSETS['Case'+str(i)]
        q=kit('TrackCase'+str(i),84)
        q.m.pts=[list(o) for o in obj.m.pts];q.m.cols=[list(o) for o in obj.m.cols]
    # LCD reclaim board on a central mast in the carousel well.
    for j in range(4):
        q=kit('Reclaim'+str(j),94)
        m=q.m
        m.box(0,0,1.386,2.17,.316,2.812,BASE)
        m.box(0,0,1.946,2.841,.436,1.668,DARK)
        for s in [-1,1]:
            q.sign(0,s*.226,1.939,2.762,1.588,'行李提取','Baggage Claim',180 if s>0 else 0,style='arrive',idx=j,px=246)
        q.use('lamp').box(0,0,2.819,2.784,.372,.067,COOL)
def belt(d,x,y,num,rot=0,length=31.,flipped=1,operator=0):
    from inside import schedule
    flight=schedule.arrive(num)
    assert operator==flight[1]
    # A closed racetrack in local +u with curved tracking of individual bags.
    m=d.use('m','Carousel');ink=d.use('roll','Carousel')
    f=d.frame(x,y,rot);r=2.41;straight=length*.5-r
    def line(rad,n=18):
        pts=arcpts(straight,0,rad,-90,90,n)+arcpts(-straight,0,rad,90,270,n)
        return [f.xy(*p) for p in pts+[pts[0]]]
    outside=line(r+.528)
    g=Polygon(outside)
    d.block(g,'belt '+str(num),check=True)
    m.extrude(g,d.z+.02,d.z+.378,STEEL,BASE)
    m.extrude(Polygon(line(r-.587)),d.z+.351,d.z+.66,STEEL,IVORY)
    for rt,z,w,c in [(r+.512,.326,.041,GRAPH),(r+.549,.149,.017,CHROME),(r-.508,.597,.029,CHROME)]:
        rail(m,line(rt),d.z+z,w,c,7)
    a=line(r+.489);b=line(r-.493)
    for k,(p,q) in enumerate(zip(a,a[1:])):
        z=d.z+.393
        m.quad(join(p,z),join(q,z),join(b[k+1],z),join(b[k],z),RUBBER)
        u=b[k];v=b[k+1]
        n=ceil(np.linalg.norm(p-q)/.193)
        for j in range(n):
            a1=j/n
            m.strip(join(p*(1-a1)+q*a1,z+.006),join(u*(1-a1)+v*a1,z+.006),.022,GRAPH)
    for s in (-1,1):
        u=straight*.661*s
        d.at(f,'Reclaim'+str(operator),u,0,dz=.667,collide=False)
        f.pole(m,u,0,.617,2.774,.151,BLUE)
        if s==flipped and num>=20:
            p=f.shift(straight*s,0,a=s*90)
            p.box(m,0,0,3.124,2.528,.687,5.075,mat('797975',.302,.46))
            for ht in [.857,1.481,3.215,4.813,5.28]:
                p.box(m,0,0,ht,2.541,.71,.033,GRAPH)
            for edge in [-1,1]:
                p.box(m,edge*1.229,0,3.147,.059,.749,5.147,STEEL)
                p.box(d.use('lamp','Carousel'),edge*1.181,0,4.027,.027,.714,1.454,LED)
            for side in [-1,1]:
                aa=180 if side>0 else 0
                p.sign(d,0,.353*side,4.015,2.226,1.492,str(num),style='single',hi=YEL,fg=YEL,bg='#48494c',a=aa,px=167)
                p.box(m,0,.386*side,2.024,2.117,.136,2.214,RUBBER)
                p.sign(d,0,.46*side,2.009,2.008,2.063,str(num),flight[0],a=aa,style='reclaim',idx=operator,px=293,power=1.36)
        elif s==flipped:
            p=f.shift(straight*s,0,a=s*90)
            p.box(m,0,0,2.424,1.987,.352,3.779,NAVY)
            for side in (-1,1):
                p.sign(d,0,.182*side,3.224,1.838,1.895,str(num),'行李提取',180 if side>0 else 0,style='zone',hi=YEL,px=169)
                p.sign(d,0,.19*side,1.376,1.639,.598,'请核对行李','Check your bag tag',180 if side>0 else 0,ico='bag',px=96)
            p.box(d.use('lamp','Carousel'),0,0,4.318,1.984,.362,.042,LED)
    f.box(m,0,0,1.067,length*.31,1.653,.833,MIST)
    f.box(m,0,0,1.486,length*.306,1.546,.107,IVORY)
    for j in [-1,0,1]:d.at(f,'Ficus'+str((j+1)%3),j*length*.078,0,dz=1.512,scale=.658,collide=False)
    track=LineString(line(r))
    path=[pair(p) for p in line(r)]
    total=9+num%7
    # Fixed phase and common speed ensure that bags on each belt retain their spacing.
    for i in range(total):
        t=(i+.25+rng.random()*.372)/total
        pt=track.interpolate(t,normalized=True)
        delta=track.interpolate((t+.001)%1.,normalized=True)
        yaw=-bearing(vec(delta.coords[0])-pt.coords[0])
        name='TrackCase'+str(rng.randrange(8));q=CTR[name]
        d.add(name,*pt.coords[0],yaw,.398,collide=False)
        ACTIVITY.append(dict(level=d.id,key=name,idx=q,u=path[0],v=path[1],t=round(t,5),s=.48,kind='bag',path=path))
    for side in [-1,1]:
        pos=f.xy(side*.362*length,0)
        d.spot(*pos,4.377,9.361,1.704,'ffeedb')
    for j in range(2+(num%6)):
        guest(d,f,rng.uniform(-straight,straight),rng.choice([-4.242,4.244]),rot=rng.choice([0,180]))
    d.zone(f.shape(0,0,length+4.,10.4),'行李提取 · '+str(num)+' 号转盘')
    d.mark('belt'+str(num),str(num)+' 号行李转盘',*f.xy(flipped*(straight+5.492),-2.374),-flipped*77.,'belt',2.29)
    CTR['Baggage carousels']+=1
def connection(d,m,west):
    # Staggered second set of steps links ground level and the public meeting gallery.
    a=90 if west else -90
    x=-109.933 if west else 359.794
    ys=(1241.1,1383.37,1513.67,1597.45) if west else (1242.07,1427.34,1565.06)
    upper='2F  交通中心' if west else '2F  到达 / 迎客'
    lower='1F  到达 / 迎客' if west else '1F  地面交通'
    for i,y in enumerate(ys):
        f=d.frame(x,y,a)
        r=escalator(d,m,x,y,a,upper,lower,'Ground Transport' if west else 'Arrivals','Arrivals' if west else 'Ground Transport',run=11.98)
        lift(d,m,*f.xy(-6.216,r-3.178),a+180,upper,lower,'Ground Transport' if west else 'Arrivals','Arrivals' if west else 'Ground Transport')
        m.mark(d.city+'meet'+str(i),'迎客厅与地面交通',*f.xy(1.091,r+3.91),180-a,'transfer',-6.6)
        d.mark(d.city+'rail'+str(i),'换乘通道',*f.xy(-1.09,-3.3),-a,'transfer',2.783)
def reclaim(d,west):
    d.parts='Reclaim'
    x=-152.01 if west else 408.64
    a=-90 if west else 90
    y0,y1=(1215.51,1612.12) if west else (1208.,1620.182)
    split=1441.22 if west else 1431.79
    yarr=[1325.,1515.03] if west else [1332.,1510.]
    partitions(d,x,y0,y1,[(v-6.34,v+6.34) for v in yarr],5.46,.238)
    partitions(d,split,*((-229.167,x) if west else (x,491.5)),[],5.14,.29,axis=0)
    for i,cy in enumerate(yarr):
        f=d.frame(x,cy,a)
        for s in (-1,1):
            g=f.shift(s*4.57)
            g.box(d.m,0,0,2.22,3.606,.268,4.44,MIST)
            g.sign(d,0,-.147,2.,2.96,1.4,'到达','Arrivals',ico='land')
            if not i:g.sign(d,0,.147,2.,2.96,1.4,'海关','Customs',180)
        d.block(f.shape(4.57,0,3.61,.27),'customs')
        d.block(f.shape(-4.57,0,3.61,.27),'customs')
        f.box(d.m,0,0,4.371,13.572,.691,1.24,BLUE)
        t=('国际及地区到达' if not i else '国内到达')
        label=('1' if west else '2')+('A' if not i else 'C')
        f.sign(d,0,.352,4.377,13.48,1.215,label+'   '+t,'International Arrivals' if not i else 'Domestic Arrivals',180,ico='land',px=137)
        f.sign(d,0,-.352,4.377,13.48,1.215,'到达出口   '+label,'Exit     Ground transport',ico='exit',arrow='up',px=137)
        slide(d,f,5.394,3.161)
        for side in (-1,1):
            for t0 in (1.6,5.2):
                if t0>2:
                    ribbon(d,f.xy(side*3.01,1.24),f.xy(side*3.01,7.11),0)
                    ribbon(d,f.xy(side*3.01,7.11),f.xy(side*10.801,7.11),0)
                    for z in (3.48,7.47,9.203):
                        guest(d,f,z*side,8.451,False,rot=180+side*16)
            d.at(f,'Ficus3',side*6.563,.954,fit=True)
            d.at(f,'BeltScreen',side*8.399,-2.181,fit=True)
        d.mark(('T1' if west else 'T2')+label,label+'  '+t,*f.xy(-1.04,12.4),180-a,'arrival',3.8)
        d.reserve(f.shape(0,3.5,18.,22.8))
        d.zone(f.shape(0,4.5,23.11,16.448),label+'  '+t)
    xx=-182.34 if west else 440.62
    nums=[(range(1,9),1595.,1457.3),(range(9,20),1425.,1231.)] if west else [(range(20,34),1225.,1415.5),(range(34,45),1448.,1603.)]
    for records,lo,hi in nums:
        for num,y in zip(records,np.linspace(lo,hi,len(records))):
            belt(d,xx,y,num,length=31.84 if west else 34.16,flipped=1 if west else -1,operator=(0 if west else 2)+int(y<split))
            trolleys(d,xx+(19.35 if west else -20.48),y+5.236,0,3)
            if num%2==0:d.add('Recycle1',xx+(-19.88 if west else 21.823),y,90,fit=True)
        d.zone(box(min(x,xx)-15, min(lo,hi)-7, max(x,xx)+15,max(lo,hi)+7),('国内' if lo>split else '国际')+'行李提取')
    # Passenger amenities along the two long flanks, with service access sealed.
    for y in ([1228.,1587.] if west else [1224.,1522.]):
        washroom(d,-222.013 if west else 481.62,y,90 if west else -90,mode='change',fit=True)
    for y in ([1271.,1555.] if west else [1254.,1586.]):
        washroom(d,-221.416 if west else 481.68,y,90 if west else -90,fit=True)
    for y in ([1302.,1492.,1430.] if west else [1308.,1416.,1473.]):
        service(d,-217.042 if west else 482.54,y,90 if west else -90,8,8.8,fit=True)
    aface=-90 if west else 90
    xx=-157.39 if west else 414.88
    for y in [1238.3,1293.1,1381.,1468.2,1567.4]:
        d.add('Totem1',xx,y,aface,fit=True)
        d.add('Drinking',xx,y+2.42,aface,fit=True)
        potted(d,(xx,y-2.36))
    for y in yarr:
        px=-208.04 if west else 472.6
        hanging(d,px,y,3.588,9.29,.966,'行李提取  /  出口','Baggage Claim   /   Exit',a,back=True,ico='bag',arrow='up')
        hanging(d,-160.2 if west else 416.62,y,3.531,8.567,.887,'到达出口','Exit     Ground transport',a,back=True,ico='exit',arrow='up')
    if not west:service(d,484.39,1270.18,-90,3,7.414,fit=True)
    pillars(d,west)
    for side in (-1,1):
        for start,stop in ((y0+3,split-4),(split+4,y1-3)):
            auto_paths(d,(-181.+side*21.054 if west else 440.+side*21.972,start),(-181.+side*21.054 if west else 440.+side*21.972,stop),39.)
    if west:picture(d,20,'T1 · 行李提取',(-161.396,1354.767,1.656),(-184.484,1347.471,1.818))
    else:picture(d,21,'T2 · 行李提取',(417.317,1351.44,1.645),(438.88,1340.45,1.993))

def curb(d,west):
    from inside.exhibits import overnight
    d.parts='Landside'
    x=-103.17 if west else 353.609
    a=-90 if west else 90
    for n,y in entrances('T1' if west else 'T2'):
        f=d.frame(x,y,a)
        f.box(d.m,0,-.13,3.975,8.373,.341,1.121,BLUE)
        f.sign(d,0,-.306,3.982,8.31,1.061,str(n)+' 号门   地面交通','Exit   Ground transport',ico='exit',px=122)
        # Exterior threshold beyond the interior map remains a glazed boundary.
        f.box(d.m,0,-.138,3.347,8.37,.394,.172,STEEL)
        for s in (-1,1):
            for u in (2.012,3.992):
                f.box(d.m,u*s,-.161,1.773,.114,.202,3.44,STEEL)
            f.box(d.m,2.03*s,-.168,1.32,3.974,.088,.089,SKY)
            f.box(d.m,2.03*s,-.166,1.41,3.974,.087,.023,STEEL)
            if n%3:potted(d,f.xy(5.082*s,-1.414))
        f.box(d.m,0,-.178,1.717,.081,.112,3.43,MIST)
        f.rect(d.use('carpet','Lounge'),0,-1.484,.016,7.743,2.927,CARPET[6])
        d.reserve(f.shape(0,-1.978,7.661,4.397))
        d.spot(*f.xy(0,-2.384),3.961,7.54,.768)
        d.mark(d.city+'exit'+str(n),str(n)+' 号门 · 地面交通',*f.xy(0,-4.52),180-a,'exit')
    x1=-121.38 if west else 374.0
    for y in np.arange(1221.,1608.,36.47):
        if d.can(bounds(x1,y,1.47,1.47),1.74):column(d,x1,y)
    if not west:
        assert overnight(d,382.861,1579.232,-90.,3,'T2 · 29 号门',4)
        partitions(d,403.17,1209.34,1619.1,[],4.98,.266,detail=True)
        for j,y in enumerate(np.arange(1226.,1612.,22.8)):
            if j%4==0:shop(d,396.51,y,-90,15.29,6.24,(j+2)%11,fit=True)
            elif j%5==2:washroom(d,396.76,y,-90,fit=True)
            else:service(d,398.267,y,-90,10 if j%2 else 11,9.741,fit=True)
        for y in (1270.,1398.,1531.):island(d,386.,y,-90,1 if y!=1398. else 2,fit=True)
        d.mark('T2bus','T2 · 地面交通',369.147,1394.418,78.16,'arrival',2.)
    if west:
        f=d.frame(-103.274,1449.,90)
        island(d,-123.47,1449.,90,1)
        island(d,-128.4,1366.731,90,2)
        d.mark('T1arrInfo','T1 · 问讯处',-114.327,1448.399,-86.72,'service',3.29)
        d.mark('T1arrLive','T1 · 综合服务',-114.4,1367.46,-93.,'service',2.49)
        for y,n in [(1459.,0),(1414.,2),(1503.,7),(1251.,11),(1268.,13),(1378.,3),(1542.,11)]:
            service(d,-146.748,y,90,n,w=8.438,l=3.568,fit=True)
        for i,y in enumerate([1234.,1297.,1355.,1394.,1433.,1480.,1558.,1575.,1597.]):
            if i in [0,8]:washroom(d,-145.63,y,90,l=5.52,fit=True)
            else:shop(d,-144.637,y,90,12.113,6.637,[4,0,3,9,1,2,8,0,4][i],fit=True)
        assert overnight(d,-126.237,1557.37,90.,0,'T1 · 2 号门',4)
    for x0 in ([-127.7,-136.58] if west else [374.6,385.62]):
        for i,y in enumerate(np.arange(1223.,1609.,8.123)):
            waiting(d,x0,y,90 if not west else -90,cols=2,rows=2,n=2 if i%4 else 1,chance=.512,spacing=1.876,pairing=True)
            if i%4==0:d.add('Recycle0',x0+1.917,y,90,fit=True)
            if i%5==0:d.add('Totem1',x0,y+1.59,a,fit=True)
    for j,y in enumerate([1228.,1302.,1353.,1438.,1493.,1574.]):
        x0=-130.04 if west else 381.06
        flights(d,x0,y,3.485,0,0 if west else 2,5.684,2.087,4.946,arrival=True)
        potted(d,(x0-1.07,y))
        label='磁浮  /  地铁  /  出租车' if west else '轨道交通  /  机场巴士'
        hanging(d,x0,y+1.3,3.251,6.708,.84,label,'Metro   Maglev   Taxi' if west else 'Metro   Airport Bus',180,ico='train',arrow='up')
    for xx in ((-114.13,-141.19) if west else (362.991,391.388)):auto_paths(d,(xx,1219.),(xx,1611.),33.451)
    for i,y in enumerate(np.arange(1223.,1608.,19.53)):
        xx=-118. if west else 370.411
        guest(d,d.frame(xx,y,a),rot=rng.randrange(-124,140))
        trolleys(d,xx,y+3.768,180,5)
    d.zone(d.area,'T1 到达厅' if west else 'T2 地面交通')
def west_transfer(m,a1):
    m.parts='WestArrival'
    # T1 separates the arrivals passage along the pier from the front public gallery.
    partitions(m,-154.509,1214.56,1612.75,[],5.583,.217)
    partitions(m,-193.91,1215.15,1603.8,[],5.672,.274,detail=True)
    partitions(m,-293.43,725.913,2099.4,[(1215.35,1603.64)],5.691,.263)
    partitions(m,1440.,-323.481,-193.919,[],5.81,.274,axis=0)
    for j,y in enumerate(PASSAGES):
        tag=['五洲南路','五洲中路','五洲北路'][j]
        f=m.frame(-103.,y,90)
        hanging(m,*f.xy(0,2.365),3.483,7.8,.915,'T1  到达  /  出发','Terminal 1   Arrivals  /  Departures',90,5.226,back=(tag+'  ·  T2','Ground Transport   Terminal 2','train','up'),ico='air',arrow='up')
        m.mark('T1walk'+str(j),'T1 · '+tag,*f.xy(.27,6.46),90,'transit',2.591)
        for s in [-1,1]:
            potted(m,f.xy(s*8.117,1.791))
            m.at(f,'Totem2',s*8.566,3.499,fit=True)
    for i,y in enumerate(np.arange(1228.,1606.,20.832)):
        if i%4==2:washroom(m,-147.464,y,90,w=12.3,l=5.87,fit=True)
        elif i%4==3:service(m,-149.446,y,90,10 if i%3 else 11,w=10.74,fit=True)
        else:shop(m,-146.03,y,90,w=17.117,l=7.72,n=[2,6,0,1,8,10,4,5,11][i%9],fit=True)
        for s in [-1,1]:
            waiting(m,-138.037,y+s*4.19,90,n=1 if i%2 else 2,rows=2,spacing=1.835,pairing=True,cols=2,chance=.363)
        potted(m,(-134.737,y))
        if i%3==0:m.add('Totem0',-132.048,y,-90,fit=True)
        if i%2:m.add('Recycle0',-143.,y,-90,fit=True)
        for xx in [-108.,-142.76]:
            if m.can(bounds(xx,y,1.28,1.28),2.37):column(m,xx,y,5.35,.521)
    for k,cy in enumerate((1322.,1517.)):
        escalator(a1,m,-204.511,cy,90,'2F  到达通道','1F  行李提取','Arrivals passage','Baggage Claim',run=11.77)
        lift(a1,m,-208.32,cy+6.53,90,'2F  到达通道','1F  行李提取','Arrivals passage','Baggage Claim')
        m.mark('T1bag'+str(k),'前往行李提取',-224.1,cy+1.09,90,'arrival',-4.2)
        for x in (-268.,-247.,-228.45):
            hanging(m,x,cy,3.523,7.34,.913,'行李提取   到达出口','Baggage Claim  /  Exit',-90,ico='bag',arrow='up',back=('中转服务','Transfer','air','up'))
        m.zone(box(-293.,1216. if k==0 else 1440.,-193.919,1440. if k==0 else 1603.),'T1  国际到达' if k==0 else 'T1  国内到达')
        island(m,-251.46,cy+23.159,-90,3,fit=True)
    for i,y in enumerate([1235.,1277.,1366.,1418.,1467.,1566.,1592.]):
        service(m,-199.816,y,-90,[6,8,3,11,6,15,7][i],9.113,fit=True)
        for x in (-280.,-231.):
            if m.can(bounds(x,y,1.34,1.34),1.33):column(m,x,y,5.29)
        if i%3==1:washroom(m,-274.,y,90,fit=True)
        elif i%2:relax(m,-260.282,y,-90,n=2,fit=True)
        potted(m,(-212.,y))
        m.add('Totem1',-210.364,y+2.225,-90,fit=True)
    for low,high in [(726.33,1214.),(1604.,2098.71)]:
        for j,y in enumerate(np.arange(low+22.,high-3.,64.17)):
            walkway(m,-308.,y,0,41.771)
            p=0 if high<1410 else 180
            hanging(m,-308.,y,3.376,6.22,.795,'行李提取  /  中转','Baggage Claim  /  Transfer',p,top=5.18,ico='bag',arrow='up')
            if j%2:washroom(m,-300.099,y-7.,-90,fit=True)
            else:service(m,-298.,y-6.,-90,15 if j%3==0 else 6,fit=True)
            potted(m,(-301.,y-1.112))
            m.add('Totem1',-301.,y+2.14,-90,fit=True)
            waiting(m,-298.751,y+12.,90,2,2,n=2,chance=.273,pairing=True)
        auto_paths(m,(-311.898,low),(-311.898,high),48.91)
    # Enclosed disembarkation doors at the public endpoints, mirrored by the upper gates.
    for no in range(1,30):
        if no not in gates.CONTACT:continue
        x,y=gates.CONTACT[no]['anchor']
        left=x<-300
        x=-322.849 if left else -294.026
        y=max(732.,min(y,2091.9))
        p=m.frame(x,y,90 if left else -90)
        sealed(m,p,3.928,2.526,'抵达','Arrivals',tint0=MIST)
        mounted(m,*p.xy(0,-.24),3.157,5.29,.719,'到达   '+str(no),'Arrivals',p.a,ico='land')
        m.mark('T1in'+str(no),str(no)+' 号口到达',*p.xy(0,-4.513),180-p.a,'arrivegate')
    for y in (1230.,1289.,1355.,1416.,1474.,1543.,1588.):
        p=0 if y<1322 or 1440<y<1517 else 180
        hanging(m,-307.,y,3.561,7.069,.902,'行李提取  /  出口','Baggage Claim   Exit',p,5.183,ico='bag',arrow='up')
    for x in (-120.13,-131.,-241.03,-304.):
        auto_paths(m,(x,1218.),(x,1608.),39.)
    washroom(m,-316.472,1240.,90,mode='shower',fit=True)
    service(m,-318.138,1843.37,90.,4,w=7.947,l=3.38,fit=True)
    service(m,-318.138,1019.133,90.,4,w=7.947,l=3.38,fit=True)
    for px,py in [(-237.47,1366.882),(-252.283,1388.013),(-268.9,1301.462),(-228.137,1391.664)]:
        if washroom(m,px,py,180,mode='change',fit=True):break
    washroom(m,-250.98,1366.882,180,mode='shower',fit=True)
    picture(m,22,'T1 到达通道',(-305.44,1723.123,1.637),(-308.446,1682.,2.819))

def pillars(d,west):
    """Keep the walking aisles open. Steel columns and twin ceiling fins line the carousel area."""
    x0,x1=(-229.05,-152.083) if west else (408.763,491.473)
    split=1441.22 if west else 1431.79
    y0,y1=(1215.819,1612.215) if west else (1208.288,1619.797)
    trim=mat('305486',.393,.227) if west else mat('a18560',.36,.32)
    m=d.use('m','ReclaimBeams');l=d.use('lamp','ReclaimBeams')
    z=4.94 if west else 5.586
    pillar_x=[-204.62,-160.112] if west else [415.416,466.814]
    for ax in pillar_x:
        for j in range(2):
            p0,p1=(y0,split) if not j else (split,y1)
            # Secondary lines following each bank of columns. The central MF apron has its own low ceiling.
            breaks=[(1272.8,1355.2)] if not west and ax>460. else []
            path=cuts(LineString([(ax,p0),(ax,p1)]),breaks)
            for seg in lines(path):
                for i in (-1,1):
                    drift=.442*i
                    for color,ht,h,w,off in [(MIST,z-.158,.251,.245,drift),(BASE,z-.267,.063,.125,drift-.134*i)]:
                        m.beam((ax+off,seg.bounds[1],d.z+ht),(ax+off,seg.bounds[3],d.z+ht),w,h,color)
                    l.beam((ax+.14*i,seg.bounds[1],d.z+z-.231),(ax+.14*i,seg.bounds[3],d.z+z-.231),.053,.059,LED)
            for y in np.arange(p0+10.,p1-7.,18.112 if west else 15.457):
                p=None
                for dy in (0.,1.361,-1.361,2.57,-2.57,4.,-4.):
                    footprint=bounds(ax,y+dy,2.184,2.184)
                    if d.can(footprint,.397):
                        p=d.frame(ax,y+dy);break
                if p is None:continue
                h=d.limit(footprint,z)
                f=column(d,p.x,p.y,h,.534,MIST)
                for ht in (.42,h-.68):
                    f.pole(m,0,0,ht,.142,.551,GRAPH,24)
                    f.pole(l,0,0,ht+.145,.064,.561,LED,24)
                if h>4.:
                    f.pole(m,0,0,2.611,.772,.54,trim,24)
                    for sign in [1,-1]:
                        q=f.shift(a=180 if sign>0 else 0)
                        q.sign(d,0,-.551,3.,.764,.53,'行李','BAGGAGE',ico='bag',px=81)
                if rng.random()<.328:potted(d,f.xy(.214,1.159))
    # Backlit Shanghai illustrations, bordered wall recesses, grille returns and seats.
    for yy,sg in [(y0,-1),(split,1),(split,-1),(y1,1)]:
        for i,xx in enumerate(np.arange(x0+9.48,x1-5.,14.54)):
            f=d.frame(xx,yy,0 if sg>0 else 180)
            if not d.can(f.shape(0,-1.398,12.173,1.998),.024):continue
            f.box(m,0,-.214,2.43,12.036,.232,4.33,STEEL)
            if i!=2:
                poster(d,*f.xy(0,-.427),2.624,11.46,3.312,f.a,(int(yy)+i)%5)
            else:
                f.sign(d,0,-.339,2.596,11.732,3.451,'欢迎来到上海','Welcome to Shanghai',px=252,bg='#14557b',ico='land')
            for delta in (-5.819,5.819):f.box(l,delta,-.35,2.425,.073,.061,4.258,LED)
            f.box(m,0,-.321,.446,11.769,.029,.382,GRAPH)
            for j in range(7):f.box(m,0,-.347,.262+j*.055,11.736,.025,.017,STEEL)
            d.block(f.shape(0,-.275,12.08,.481),'Reclaim display',True)
            for u in [-2.213,2.213]:row(d,*f.xy(u,-1.427),f.a+180,2,.431)
    # Passenger orientation beyond the carousel banks.
    for border,ylo,yhi,face in [(x0,y0,y1,90),(x1,y0,y1,-90)]:
        for j,y in enumerate(np.arange(ylo+15.61,yhi-8.,24.847)):
            f=d.frame(border,y,face)
            if (west==(border==x1) and min(abs(y-1330.),abs(y-1510.))<20.) or (not west and border==x1 and (1263.<y<1362. or 1476.<y<1523.)):continue
            if not d.can(f.shape(0,-.951,8.532,.816),.05):continue
            if j%4==1 and (border==x1)==west:
                sealed(d,f.shift(0,-.218),2.471,2.5,'非公共区域','Staff only')
            elif j%4<2:
                poster(d,*f.xy(0,-.277),1.893,6.716,2.056,face,(j+1)%5)
            else:
                f.box(m,0,-.214,1.923,8.279,.122,1.317,trim)
                d.block(f.shape(0,-.224,8.313,.188),'Passenger sign',True)
                f.sign(d,0,-.291,1.923,8.227,1.265,'行李查询  /  中转服务','Baggage Services    Transfer',ico='bag',px=122)
        # A thin steel strip gives the long exposed panel runs visual scale.
        for u,v in [(y0+1.,split-1.),(split+1.,y1-1.)]:
            for edge in lines(cuts(LineString([(border,u),(border,v)]),[(1272.,1356.),(1484.,1527.)])):
                xA=border+(.164 if face==90 else -.164)
                m.beam((xA,edge.bounds[1],d.z+.548),(xA,edge.bounds[3],d.z+.548),.051,.072,CHROME)
def finish_galleries(a1,mid):
    """Sealed passenger-side cladding, resting points and light boxes on long runs."""
    state=rng.getstate()
    for d,x,rotation,lo,hi,side in [
        (mid,-293.43,-90,726.22,1214.,0),(mid,-293.43,-90,1604.35,2098.,1),
        (a1,-229.07,90,1215.91,1611.7,2),(a1,-152.01,-90,1216.,1612.,3),
        (mid,408.64,90,1209.,1619.,4)]:
        arrival=side in (0,1)
        d.parts='ArrivalFinish'
        m=d.use('m','ArrivalFinish');l=d.use('lamp','ArrivalFinish')
        for j,y in enumerate(np.arange(lo+7.91,hi-6.96,14.74 if arrival else 13.75)):
            if side in (3,4) and min(abs(y-k) for k in [1325.,1332.,1510.,1515.])<16.:continue
            span=10.917 if arrival else 9.216
            f=d.frame(x,y,rotation)
            if not d.can(f.shape(0,-1.136,span+.689,1.368),.031):continue
            if d.limit(f.shape(0,-.283,span,.29),4.131)<4.13:continue
            if not d.can(f.shape(0,-.339,span+.419,.223),.018,inside=False):continue
            trim=mat('284165',.423,.223) if side!=4 else mat('937850',.444,.26)
            # Low bumper, channel for a continuous handrail and inset accent strips.
            f.box(m,0,-.178,1.731,span,.085,2.792,STEEL)
            f.box(m,0,-.227,.557,span,.039,.425,trim)
            for a in (-1,1):
                f.box(l,a*(span/2-.131),-.243,1.942,.058,.053,2.256,LED)
                f.box(m,a*(span/2-.244),-.24,1.942,.071,.043,2.256,GRAPH)
            f.tube(m,(-span*.471,-.367,.889),(span*.471,-.367,.889),.038,CHROME,8)
            for u in np.linspace(-span*.45,span*.45,7):
                f.line(m,(u,-.199,.889),(u,-.381,.889),.046,.049,BASE)
            if (j+side)%4!=0:
                poster(d,*f.xy(0,-.292),2.023,span-.841,1.915,rotation,(j+side*2+1)%5)
            else:
                f.box(m,0,-.277,2.061,span-.811,.097,1.94,NAVY)
                f.sign(d,0,-.334,2.061,span-.876,1.902,'上海浦东国际机场','SHANGHAI PUDONG INTERNATIONAL AIRPORT',ico='land',bg='#0b3660',px=194)
            for k in (.233,.46):
                f.box(m,0,-.203,3.106+k,span,.151,.167,MIST)
                f.box(l,0,-.246,3.012+k,span-.106,.064,.034,LED)
            d.block(f.shape(0,-.275,span,.298),'Bumper and lightbox',True)
            if j%3==2 or side>=2:
                row(d,*f.xy(-1.971,-1.463),rotation+180,2,.316)
                row(d,*f.xy(1.971,-1.463),rotation+180,1,.225)
                potted(d,f.xy(span*.492,-1.816),gap=.211)
            elif j%2==1:
                d.at(f,'Recycle1',-span*.45,-1.276,180,fit=True)
            d.spot(*f.xy(0,-1.449),3.596,5.741,.85,'e5f0ff')
            CTR['Wall lights']+=1
    rng.setstate(state)
