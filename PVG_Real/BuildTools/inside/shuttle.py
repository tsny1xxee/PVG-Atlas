"""Passenger islands and four moving coaches per track."""
from inside.core import *
from inside.counters import hanging,poster,mounted
from inside.structure import *
from inside.mobility import lift,slide
from inside.people import guest,auto_paths
from inside.board import INK,YEL
from inside import metro,rolling
HALF=11.68
TOTAL=24.45
DOORS=(-9.24,-4.62,0.,4.62,9.24)
def car(d,f,tint,label,eng,track):
    # f is centred on the platform edge. The far side doors stay shut.
    old=d.parts;d.parts='APMCab'+track
    m=d.m;l=d.use('lamp');g=d.use('glass')
    band=mat('145794',.259,.35) if d.city[1]=='1' else mat('c99735',.267,.37)
    f.box(m,0,1.829,-.091,23.447,3.453,.174,GRAPH,cap=mat('908f87',.35))
    f.box(m,0,1.832,2.497,23.467,3.476,.258,IVORY)
    for sg in [-1,1]:
        f.box(m,sg*11.671,1.829,1.215,.128,3.226,2.478,MIST)
        f.box(m,sg*11.591,1.829,1.446,.034,1.837,1.61,NAVY)
        f.box(m,sg*11.56,1.829,1.462,.056,1.725,1.47,band)
        q=f.shift(sg*11.512,1.829,0,-90*sg)
        q.sign(d,0,0,1.57,1.635,.892,'浦东机场','PUDONG AIRPORT',px=144,bg=INK,ico='air')
    for flank in [1,-1]:
        side=f.shift(0,3.374 if flank>0 else .264,0,0 if flank>0 else 180)
        side.box(m,0,0,2.212,23.327,.131,.364,IVORY)
        side.box(m,0,.043,2.121,23.311,.176,.083,tint)
        side.box(m,0,-.264,2.321,23.325,.553,.174,MIST)
        side.box(l,0,-.539,2.302,23.19,.121,.063,COOL)
        side.tube(m,(-11.353,-.881,1.995),(11.353,-.881,1.995),.023,CHROME)
        # Horizontal advertising card, route dot, carriage number and station name.
        for i,u in enumerate(DOORS):
            side.box(m,u,0,2.151,1.976,.194,.29,IVORY)
            side.sign(d,u,-.103,2.155,1.799,.208,label,style='single',bg='#161e29',fg='#f6bf42',px=57,power=1.339)
            for edge in [-1,1]:
                side.box(m,u+edge*.912,0,1.052,.089,.148,2.091,STEEL)
            for sg in [-1,1]:rolling.leaf(d,side,u,sg,track,flank,tint)
            if flank<0:
                side.rect(m,u,-.016,.008,1.762,.566,STEEL)
                side.rect(m,u,-.016,.012,1.762,.067,GOLD)
        for u in [-10.912,-6.93,-2.31,2.31,6.93,10.912]:
            w=1.47 if abs(u)>10 else 2.792
            side.box(m,u,0,.464,w,.142,.94,IVORY)
            side.box(m,u,0,1.931,w,.151,.249,IVORY)
            rolling.window(m,g,side,u,w)
            side.box(m,u,-.086,1.829,w-.25,.075,.037,MIST)
            side.box(m,u,-.119,.711,w-.175,.16,.389,band)
            side.box(m,u,-.342,.405,w-.172,.497,.111,STEEL,cap=band)
            side.box(m,u,-.334,.296,w-.319,.37,.176,MIST)
            seats=2 if w<2. else 5
            for j in range(seats):
                z=u+(j-(seats-1)*.5)*(w-.234)/seats
                side.box(m,z,-.271,.458,.459,.432,.076,CHROME)
                side.box(m,z,-.194,.681,.455,.039,.383,MIST)
                side.tube(m,(z,-.881,1.981),(z,-.881,1.809),.011,BASE,6)
                for e in [-1,1]:
                    side.tube(m,(z,-.881,1.825),(z+.076*e,-.881,1.726),.016,tint,6)
                side.tube(m,(z-.073,-.881,1.726),(z+.073,-.881,1.726),.016,tint,6)
            for off in (-1,1):
                side.pole(m,u+(w*.5-.109)*off,-.598,.002,2.376,.025,CHROME,9)
            d.block(side.shape(u,-.29,w,.739),'Shuttle bench')
            if abs(u)<8. and (round(u)%3!=0):
                series=('Reader2','PhoneGuest4','Reader3','PhoneGuest3')
                kind=series[((0 if u<0 else 2)+int(flank<0)+int(abs(u)>5)+int(f.x>0))%4]
                v=u+(.496 if (u<0)==(flank>0) else 0.)
                rolling.rider(d,side.shift(v,-.34,.034,180),kind)
                d.block(side.shape(v,-.736,.621,.463),'Guest')
    for sg in [-1,1]:d.block(f.shape(sg*11.681,1.83,.18,3.57),'car partition')
    d.block(f.shape(0,3.371,23.4,.142),'closed car side')
    d.block(f.shape(0,3.239,23.445,.33),'passenger edge')
    d.parts=old
def edge(d,f,txt,en,tint,side,carno):
    m=d.use('m','Platform');l=d.use('lamp','Platform')
    f.box(m,0,0,3.344,23.872,.246,1.841,WHITE)
    f.box(m,0,-.156,2.759,23.968,.276,.529,IVORY)
    f.box(m,0,-.171,2.471,23.88,.249,.103,STEEL)
    f.box(m,0,-.161,2.192,23.853,.135,.169,GRAPH)
    f.box(l,0,-.325,2.994,23.875,.07,.042,COOL)
    f.box(m,0,-.225,3.123,23.883,.094,.122,tint)
    f.rect(m,0,-.53,.011,23.831,.128,GOLD)
    f.rect(m,0,-1.189,.011,23.894,.038,STEEL)
    f.rect(m,0,-.836,.013,23.878,.244,mat('e1c27c',.56))
    mss=d.use('m','PlatformFrames')
    for j,u in enumerate([-10.98,-6.93,-2.31,2.31,6.93,10.98]):
        w=1.681 if abs(u)>10 else 2.86
        d.block(f.shape(u,.037,w,.577),'Platform glass')
        f.box(m,u,0,.106,w,.17,.213,GRAPH)
        f.box(m,u,0,2.239,w,.17,.409,GRAPH)
        f.box(m,u,0,1.106,w,.153,.071,GRAPH)
        f.box(m,u,-.083,1.101,w,.022,.089,tint)
        f.box(m,u,-.013,2.372,w,.192,.121,STEEL)
        if j%2==1:f.sign(d,u,-.126,2.247,w-.131,.228,'上海浦东国际机场',style='single',fg='#eaf9ff',px=58)
        f.box(d.use('glass','Screen'),u,0,1.106,w,.035,1.937,GLAZE)
        for sg in [-1,1]:f.box(mss,u+sg*(w*.5-.047),0,1.178,.093,.283,2.361,GRAPH)
        for k in range(min(4,int(w/.5))):
            x0=u+(k-min(3,int(w/.5)-1)*.5)*.47
            f.box(m,x0,-.111,1.11,.075,.032,.033,WHITE)
    for j,u in enumerate(DOORS):
        front=f.shift(u)
        rolling.screen(d,front,rolling.track_name(side),tint)
        front.box(m,0,-.167,2.304,1.914,.134,.305,GRAPH)
        front.box(l,0,-.181,2.119,.414,.118,.041,mat('55f4a0',.31,0,2.97))
        front.sign(d,0,-.244,2.31,1.841,.249,'%d-%d    请先下后上'%(carno,j+1),style='single',px=56,bg='#13242c')
        for e in [-1.,1.]:
            front.rect(m,e*.797,-1.673,.014,.062,.986,GOLD)
            front.rect(m,e*.957,-2.142,.014,.362,.064,GOLD)
        front.rect(m,0,-.045,.01,1.693,.324,STEEL)
        if j in [1,3]:
            front.box(m,0,-.295,3.506,4.012,.127,.559,NAVY)
            front.sign(d,0,-.37,3.516,3.932,.501,txt,en,ico='train',arrow='up',px=103)
    car(d,f,tint,txt,en,rolling.track_name(side))
    for i in [1,3]:d.spot(*f.xy(DOORS[i],1.851),2.24,7.991,.797,'d6edff')
def platform(city,x,y):
    s=1 if city[1]=='1' else -1
    start=city.startswith('T')
    target=('S' if start else 'T')+city[1]
    blue=mat('167abe',.25,.29)
    tint=blue if s==1 else mat('c69234',.297,.31)
    shape=bounds(x,y,30.633,96.872)
    d=Deck(city+'B',city+' B1 · 旅客捷运',-8.173,shape,city,4.168,tone=mat('cfbeae',.216,.078))
    d.parts='Platform';d.center=vec(x,y);d.exitpoints={}
    metro.station_shell(d)
    d.barrier((x-11.6,y),(x+11.6,y),4.774,.131,MIST)
    for k,sg in enumerate((1,-1)):
        cabin=('国内','Domestic') if k==0 else ('国际及地区','International')
        z=y+sg*24.
        name='开往 '+target+(' 卫星厅' if start else ' 航站楼')
        eng= 'To '+target+('   Satellite' if start else '   Terminal')
        d.zone(bounds(x,z,30.,47.88),cabin[0]+' · 旅客捷运')
        d.mark('Train'+city+('Intl' if k else ''),city+' 捷运 · '+cabin[0],x+2.943,z+sg*19.63,173. if sg>0 else 6.,'train',2.146)
        for side in [-1,1]:
            for j in [0,1]:
                cy=y+sg*(12.+j*24.)
                f=d.frame(x+HALF*side,cy,-90*side)
                edge(d,f,name,eng,tint,side,2*k+j+1)
                # Travel links in each bay are deliberately inside the car, never across the glass.
                for i,u in enumerate(DOORS):d.exitpoints[k,side,j,i]=f.xy(u,1.726)
                if j==0:picture(d,64+2*int(s<0)+int(not start),'捷运 · 车厢',(x+13.28*side,cy+9.122,1.645),(x+13.62*side,cy-8.7,1.502),89) if side==1 and k==0 else None
            for dd in [.281,24.,47.752]:
                d.block(bounds(x+side*(HALF+1.68),y+sg*dd,3.814,.788),'Platform bulkhead')
                d.frame(x+side*11.577,y+sg*dd).box(d.m,0,0,1.534,.151,.47,3.47,GRAPH)
            # Ceiling accents and tactile strips are continuous on both sides of the platform.
            lane=d.frame(x+side*5.646,z)
            lane.rect(d.m,0,0,.011,.097,47.848,CHROME)
            lane.rect(d.m,side*1.617,0,.012,.08,47.917,MIST)
            for off in [-1.,1.]:
                lane.box(d.m,off*1.472,0,4.138,.556,47.936,.128,IVORY)
                lane.box(d.use('lamp','Platform'),off*1.472,0,4.068,.224,47.948,.029,COOL)
            for yy in [-18.8,18.8]:
                hanging(d,lane.x,z+yy,3.51,6.038,.619,name,eng,180 if yy>0 else 0,ico='train',arrow='left' if yy*side>0 else 'right',back=(city+'   出站换乘','Exit   Transfer','lift','up'))
            for j in [-1,1]:
                for size in (4.211,9.63):
                    guest(d,lane,j*2.981,j*size,rot=-90*side,bag=j<0)
            auto_paths(d,(x+side*6.19,z-21.774),(x+side*6.19,z+22.27),23.)
        # The central glass drum and satin metal columns reproduce the characteristic view from the platform.
        glass_center=rounded(x,z,10.682,17.483,5.13)
        for line in lines(glass_center.boundary):
            for p,q in zip(line.coords,list(line.coords)[1:]):
                rim(d,p,q,4.191,1.692,.071,STEEL,True,.121)
                d.use('lamp','Drum').beam(join(p,d.z+4.071),join(q,d.z+4.071),.117,.088,LED)
        d.block(glass_center,'Lift core',True)
        for j in [-1,1]:
            f=d.frame(x+j*4.993,z)
            f.pole(d.m,0,0,0,4.19,.784,STEEL,24)
            for ht in [0.,.268,3.631,4.056]:f.pole(d.m,0,0,ht,.108,.8,MIST,24)
            col=f.shift(a=90*j)
            col.sign(d,0,-.816,1.751,.94,1.44,city,'SHUTTLE',style='single',bg=INK,fg=YEL,px=146)
            d.block(Point(*f.p).buffer(.801),'Platform column')
        for i,dd in enumerate([.216]):
            f=d.frame(x,y+dd*sg,180*int((dd<12)==(sg>0)))
            for off in (-8.,8.):poster(d,*f.xy(off,-.124),1.921,5.125,2.226,f.a,(k*2+i+int(off>0)*2)%5)
            f.sign(d,0,-.137,1.936,9.692,2.672,city+'     '+cabin[0],cabin[1],ico='train',px=225,bg=INK,fg=YEL)
        hanging(d,x,y+sg*10.448,3.6,7.436,.702,cabin[0]+'   '+name,cabin[1]+'     '+eng,180 if sg>0 else 0,ico='train',back=True)
    metro.concourses(d)
    ix=2*int(s<0)+int(not start)
    picture(d,60+ix,'捷运站台',(x-2.05,y+3.416,1.666),(x+.73,y+21.371,1.829),89)
    return d
def boarding(d,station,side,x,y,angle,title,eng,incoming=False,upper=''):
    s=1 if side=='dom' else -1
    st=station.city
    dest=('S' if st.startswith('T') else 'T')+st[1]
    level=upper or ('2F' if d.id=='Mid' else '3F' if d.id.endswith('3') else '1F' if d.id.endswith('1') else 'MF' if d.id.endswith('M') else '2F')
    xx,cy=station.center
    ydir=-s if incoming else s
    q=(xx,cy+s*24.+ydir*9.014,180. if ydir>0 else 0.)
    half='国内' if s==1 else '国际'
    forward='B1  捷运 · '+dest
    lift(d,station,x,y,angle,forward,level+'  '+title,'Shuttle to '+dest,eng,w=5.478,l=3.976,d2=q)
    f=d.frame(x,y,angle)
    key=st+side+('in' if incoming else 'out')
    d.mark('Connection'+key,half+'捷运 · 前往 '+dest,*f.xy(0,-6.324),-angle,'transfer')
    count=2 if d.clear<3.1 else 3
    top=min(d.clear-.296,3.602)
    for direction in [-1,1]:
        u=f.shift(2.786*direction,2.061,a=90*direction)
        u.sign(d,0,-.036,1.63,3.244,1.048,'旅客捷运  '+dest,'Shuttle to '+dest,ico='train',bg=INK,px=145)
    at=f.xy(0,-4.254)
    hanging(d,*at,top,6.397,.623 if count==2 else .838,half+'捷运   '+st+' → '+dest,'Shuttle   '+st+' – '+dest,angle,ico='train',arrow='down',top=d.clear)
def connect(a,b,mid,mf,low,h,g,s):
    west=s>0
    st=platform('T1' if west else 'T2',-267.29 if west else 541.92,1416.14 if west else 1398.763)
    ss=platform('S1' if west else 'S2',-260.713 if west else 541.413,-449.04)
    # International departure and arrival landings are on opposite sides of the drum.
    if west:
        boarding(a,st,'dom',-267.684,1510.072,0,'国内候机','Domestic Gates')
        boarding(mid,st,'dom',-260.242,1502.21,0,'国内到达','Domestic Arrivals',True)
        boarding(a,st,'int',-267.414,1300.17,0,'国际候机','International Gates')
        boarding(mid,st,'int',-260.731,1333.27,0,'国际到达','International Arrivals',True)
    else:
        boarding(mid,st,'dom',548.247,1510.18,0,'国内候机','Domestic Gates')
        boarding(mid,st,'dom',548.413,1482.67,180,'到达 / 行李提取','Arrivals',True)
        boarding(b,st,'int',570.728,1181.221,90.,'国际候机','International Gates')
        boarding(mf,st,'int',596.978,1159.839,90.,'国际到达','International Arrivals',True)
    u=-324.6 if west else 605.3
    x=lambda v:u+s*v
    for kind,deck,t,e,xx,yy,ang in [
        ('dom',h,'H 区  /  国内候机','Domestic Gates',102.581,-464.2,-90*s),
        ('int',g,'G 区  /  国际候机','International Gates',89.115,-457.77,-90*s)]:
        boarding(deck,ss,kind,x(xx),yy,ang,t,e)
    boarding(low,ss,'int',x(34.461),-440.09,-90*s,'到达  /  中转','Arrivals   Transfer',True)
    boarding(low,ss,'dom',x(99.85),-508.64,90*s,'中转中心','Transfer Centre',True)
    rolling.tracks(st,ss)
    for key,p in st.exitpoints.items():
        k,side,j,i=key
        q=ss.exitpoints[key]
        text=('国内' if k==0 else '国际')
        # Face down the aisle, including the two boarding bays nearest an end wall.
        # For the middle bay keep the normal direction of travel. The reverse link
        # adds 180 degrees to the exit yaw, see core.link().
        center=st.center[1]+(1-2*k)*(12.+j*24.)
        offset=float(p[1]-center)
        heading=0. if offset<-.01 else 180.
        reverse=-180. if offset<.01 else 0.
        link(st,p,ss,q,ss.city+'  ·  '+text,st.city+'  ·  '+text,'train',56.0,heading,reverse,2.107,True,'西线' if west else '东线',[2.4,float(side),round(float(p[1]-st.center[1]),4)])
    return st,ss
