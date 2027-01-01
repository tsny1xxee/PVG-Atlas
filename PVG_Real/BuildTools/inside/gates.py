"""Boarding, holdrooms and passenger piers. Align each gate podium with its exterior stand."""
from inside.core import *
from inside.counters import mounted,poster,ribbon,hanging,flights
from inside.structure import *
from inside.mobility import walkway,lift,escalator,glassrail
from inside.retail import shop,service,island,washroom
from inside.people import *
from inside.board import YEL,INK,AZURE
CONTACT={a['number']:a for a in json.loads((DATA/'Passenger'/'Bridges.json').read_bytes())}
DNUM=[58,59,60,61,62,63,64,65,67,69,71,73,75,77,79,80,81,82,83,84,85,86,87,88,89,90]
S1G=[101,102,115,116,117,118,119,120,121,122,123,133,134,135,136,137,138,139,140]
S2G=[148,150,151,152,153,154,167,168,169,170,171,172,174,189,190]
from inside import schedule
def podium(d,f,code,idx,cap=4.397,small=False,station=False,remote=False):
    # Keep the check-in queue in the public navigation graph. Beyond the
    # reader the narrower, graded walk space follows this particular aircraft.
    from inside.airside import register
    links=register(d,f,code,small,remote,cap)
    m=d.use('m','Boarding');l=d.use('lamp','Boarding')
    short=cap<3.671;h=cap
    w=7.822 if not small else 6.503
    v0=-3.314 if not small else -2.769
    if links:
        for lo,hi in ((-w*.5,.045),(2.079,w*.5)):
            f.box(m,(lo+hi)/2,0,h*.5,hi-lo,.391,h,IVORY)
            f.box(m,(lo+hi)/2,-.181,.104,hi-lo,.111,.209,BASE)
        f.box(m,1.062,0,(h+2.335)/2,2.034,.391,h-2.335,IVORY)
        for u in (.045,2.079):
            f.box(m,u,-.039,1.165,.093,.491,2.33,STEEL)
            f.box(l,u,-.294,1.67,.042,.014,.872,mat('53f6bb',.32,.02,2.1))
        f.box(m,1.062,-.049,2.333,2.132,.526,.103,BASE)
        f.box(m,1.062,0,.013,2.073,.65,.025,CHROME)
        f.sign(d,1.062,-.342,2.35,1.741,.134,'登机通道    BOARDING',style='single',px=50,bg='#006848',power=1.28)
    else:
        f.box(m,0,0,h/2,w,.391,h,IVORY if not remote else MIST)
        f.box(m,0,-.181,.104,w+.037,.111,.209,BASE)
    f.box(m,0,-1.147,h-.043,w+.275,2.614,.186,IVORY)
    f.box(l,0,-2.388,h-.127,w-.162,.107,.046,LED)
    for side in [-1,1]:
        f.box(m,side*(w*.5-.117),-.174,h*.5,.256,.211,h,STEEL)
    f.box(m,-1.63,-.245,h*.511,2.897,.119,h-.328,mat('a1acb3',.248,.31))
    f.box(m,-1.652,-.327,.861,2.74,.067,1.426,IVORY)
    f.sign(d,-1.65,-.374,1.,2.36,.354,'上海浦东国际机场','SHANGHAI PUDONG',ico='air',bg=INK,px=66,power=1.01)
    if not links:
        f.box(m,1.34,-.243,1.231,2.63,.151,2.463,BASE)
        for s in (-1,1):
            u=1.34+.618*s
            f.box(m,u,-.331,1.191,1.183,.096,2.391,MIST)
            f.box(m,u,-.388,1.579,.618,.072,.584,mat('324652',.2,.32))
            f.pole(m,1.34+.15*s,-.424,.871,.547,.028,CHROME)
            f.box(m,u,-.388,.171,1.126,.031,.202,STEEL)
        f.sign(d,1.34,-.435,1.121,2.392,.219,'请等候登机通知   Please wait for boarding',style='single',px=47,power=.941)
    if not small:
        f.sign(d,3.228,-.218,1.817,.742,.498,'出口','EXIT',ico='exit',bg='#026850',px=66)
        f.box(m,3.232,-.301,1.129,.274,.27,.481,GRAPH)
        f.box(l,3.233,-.459,1.204,.186,.024,.081,mat('53cc9c',.385,0,1.62))
    g=links[0][0] if links else code.split('/')[0].strip()
    flight=schedule.depart(g)[0]
    if len(links)>1:g='/'.join(l[0] for l in links)
    f.box(m,-1.646,-.381,min(cap-.763,2.113),2.686,.132,1.446,DARK)
    f.sign(d,-1.646,-.453,min(cap-.763,2.113),2.6,1.37,flight,g,style='boarding',idx=idx%12,px=141,power=1.276)
    f.box(m,1.327,-.45,min(cap-.21,2.686),2.614,.161,.353,INSIGN)
    f.sign(d,1.327,-.537,min(cap-.21,2.686),2.563,.316,'登机口     Gate' if not remote else '登机口     Bus Gate',style='single',px=64)
    lh=.404 if cap<2.961 else .766 if short else 1.089
    # Flanking directory cubes can be read from either approach along a pier.
    f.box(m,0,-2.176,h-lh*.5-.08,w+.101,.54,lh+.168,NAVY)
    f.sign(d,-w*.244,-2.45,h-lh*.5-.08,w*.438,lh,code,style='single',bg=INK,fg=YEL,px=122,power=1.327)
    f.sign(d,w*.221,-2.45,h-lh*.5-.08,w*.493,lh,'登机口','Boarding Gate' if not remote else 'Bus Gate',ico='air',px=96)
    for side in [-1,1]:
        u=side*(w*.5-.036)
        p=f.shift(u,-1.403,a=side*90)
        p.box(m,0,0,h-lh*.5-.08,2.169,.177,lh+.14,BLUE)
        p.sign(d,0,-.096,h-lh*.5-.08,2.147,lh+.118,code,style='single',fg=YEL,bg=INK,px=111)
    if not small and not short:
        f.box(m,-3.418,-3.071,1.486,.607,.588,2.972,STEEL)
        f.sign(d,-3.418,-3.374,1.912,.585,1.738,'i',style='single',bg=INK,px=124,power=1.11)
        f.sign(d,-3.418,-3.374,.764,.585,.391,'咨询',style='single',px=61)
        d.block(f.shape(-3.418,-3.071,.677,.677),'gate column')
    d.at(f,'GatePod',-1.418,v0)
    if idx%4!=2:d.at(f,'Dispatch'+str(idx%2),-1.872,v0+.882,180.,collide=False)
    # The reader validates a pass before handing off to the graded path.
    for side in (-1,1):
        u=side*(w*.5-.083)
        span=abs(v0)-.293
        f.box(m,u,v0*.5,.436,.078,span,.86,MIST)
        f.box(d.use('glass','Boarding'),u,v0*.5,1.464,.022,span,1.21,GLAZE)
        for v in (v0+.146,-.146):
            f.box(m,u,v,1.062,.084,.072,2.112,STEEL)
        for z in (.1,.858,2.071):f.box(m,u,v0*.5,z,.096,span,.073,STEEL)
        f.box(m,u,v0*.5,1.471,.043,span,.098,BLUE)
    d.block(f.shape(0,v0*.5,w-.064,abs(v0)),'Boarding reader' if links else 'Closed boarding boundary',True)
    for i in range(2 if small else 3):d.at(f,'EGate0',.406+1.312*i,v0+.101)
    if idx%3:
        d.at(f,'Kiosk2',w*.5+.422,v0-.716,-12.,fit=True)
    if not small:
        ribbon(d,f.xy(.091,v0-.911),f.xy(.091,v0-3.943),idx%2)
        ribbon(d,f.xy(3.061,v0-.911),f.xy(3.061,v0-3.969),(idx+1)%2)
        if idx%3==0:guest(d,f,2.35 if links else 1.83,v0-2.22,bag=False,rot=0,fit=False)
    d.block(f.shape(0,-.116,w,.683),'boarding wall',check=True)
    d.reserve(f.shape(0,-4.292,w+.328,9.17))
    d.spot(*f.xy(0,-3.047),h-.473,8.82,1.2)
    d.zone(f.shape(0,-5.289,w+11.75,15.78),code+' 登机口')
    for k,e in enumerate(code.split('/')):
        name=e.strip();stationkey=(d.city if d.city!="PVG" else "T2")+"_"+name
        d.mark(stationkey,name+' 登机口',*f.xy(-.61-k*1.59,-10.965 if not small else -8.224),-f.a,'gate',1.385)
    CTR['boarding groups']+=1
INSIGN=mat('10275c',.32,.21)
def candidate(d,p,ang,span=8.91,depth=8.842):
    # Floor setbacks differ where the pier flares or changes to a chamfered corner.
    f=d.frame(*p,ang)
    for distance in (.98,1.478,2.75,4.61,6.07):
        for offset in (0,2.77,-2.77,5.523,-5.523,9.714,-9.714,13.5,-13.5,17.5,-17.5,22.2,-22.2):
            q=f.shift(offset,-distance)
            probe=q.shape(0,-depth*.5+.316,span,depth)
            if d.can(probe,.146):return q
    return None
def gate(d,no,prefix,group=None,override=None,compact=False,cap=4.317):
    rec=CONTACT[no]
    code=' / '.join([prefix+str(n) for n in (group or [no])])
    anchor=rec['anchor'];angle=-bearing(rec['normal'])
    if override:anchor,angle=override
    f=candidate(d,anchor,angle,7.593 if compact else 8.953,7.368 if compact else 8.968)
    if f is None:
        f=candidate(d,anchor,angle,7.131,6.993)
        compact=True
    if f is None:
        raise RuntimeError(('No boarding footprint',d.id,code,anchor,angle))
    MEASURE.append([d.id,code,pair(rec['anchor']),pair(f.p),round(np.linalg.norm(f.p-rec['anchor']),2)])
    podium(d,f,code,no,cap,compact)
    return f

def roof(d,x,lo,hi,west,open_end=False):
    m=d.use('m','Vault');panel=d.use('panel','Vault');l=d.use('lamp','Vault');sky=d.use('sky','Vault')
    if west:
        def h(a,b):return 19.4+5.*(1.-((a+305.)/30.75)**2)+.72*(a+305.)/30.75-1.071
        color=mat('687d94',.345,.217)
    else:
        def h(a,b):
            t=abs(b-1395.4)
            w=1. if t>=605. else 0. if t<=537. else .5-.5*cos((t-537.)*pi/68.)
            span=32.35+12.1*w
            return 26.18-6.2*(abs(a-x)/span)**1.82+1.18*w+1.1*cos((b-1395.4)*tau/55)*(1-abs(a-x)/span)-1.236
        color=mat('dbb482',.5,.057)
    half=18.61 if west else 32.6 if open_end else 20.64
    xs=np.linspace(x-half,x+half,19 if open_end else 13)
    ys=np.linspace(lo,hi,max(3,round((hi-lo)/6.04)))
    mesh_surface(panel if west else d.use('wood','Vault'),xs,ys,h,color)
    for cy in np.arange(lo+.229,hi,9.013):
        for a,b in zip(xs,xs[1:]):
            m.tube((a,cy,h(a,cy)-.14),(b,cy,h(b,cy)-.14),.117,IVORY,7,caps=False)
        for side in [-1,1]:
            u=x+side*10.01
            y1=cy+1.22;y2=min(hi-.32,cy+7.81)
            if y2<=y1:continue
            for j in range(3):
                x0=x+side*(3.532+j*4.275)
                y0=y1+j*1.655
                if y0+1.732>hi:continue
                if west:
                    points=[(x0-1.429,y0),(x0,y0+1.019),(x0+1.429,y0),(x0,y0-1.019)]
                else:
                    points=[(x0-1.711,y0+1.091),(x0+1.711,y0+1.413),(x0+1.711,y0-.884),(x0-1.711,y0-1.147)]
                sky.quad(*[(a,b,h(a,b)-.199) for a,b in points],SOFTSKY)
            for offset in (4.979,14.106):
                vx=x+side*offset
                z=min(h(vx,y1),h(vx,y2))-.742
                for v0 in (y1,y2):m.pole(vx,v0,z,.932,.033,STEEL,6)
                m.box(vx,(y1+y2)/2,z,.222,y2-y1+.248,.159,MIST)
                l.box(vx,(y1+y2)/2,z-.089,.156,y2-y1,.038,LED)
                d.spot(vx,(y1+y2)/2,min(z-d.z-.158,7.84),14.,2.191,'eef6ff' if west else 'fff0df')
def carpets(d,x,y0,y1,width=18.3,n=0):
    for s in [-1,1]:
        wid=width-7.889
        cx=x+s*(width-wid*.5)
        shape=bounds(cx,(y0+y1)*.5,wid,y1-y0)
        if d.holes:shape=shape.difference(merged(d.holes))
        carpet(d,shape,n)
        for j in (0,1):
            line=bounds(x+s*(8.216+j*.443),(y0+y1)*.5,.09 if j else .41,y1-y0)
            patch(d.use('carpet','Lounge'),line.intersection(shape),d.z+.019,CARPET[7 if n in (0,1) else 10])
        for j,y in enumerate(np.arange(y0+2.433,y1-4.,5.51)):
            p=vec(cx,y)
            for k in (0,1):
                g=bounds(*p+[k*.4,0],wid*1.6,.097 if k else .259,36*s)
                patch(d.use('carpet','Lounge'),g.intersection(shape),d.z+.018,CARPET[(7 if j%3 else 11) if n in (0,1) else 3])
def bands(d,x,y0,y1,sides=(1,-1),n=1,width=18.5,occ=.27,frequency=13.37,shops_ok=True,intl=False):
    """Alternate gate-facing seat banks, power tables and runway-facing rows."""
    for side in sides:
        outward=-90*side
        for i,y in enumerate(np.arange(y0+7.188,y1-4.3,frequency)):
            if shops_ok and i%6 in [3,1] and y+8.<y1:
                slot=(i*3+1+side)%12
                pos=(x+side*(width-6.672),y)
                if i%11==1 and side==1:
                    if washroom(d,*pos,outward,w=10.227,l=5.56,fit=True):continue
                elif i%6==3 or side<0:
                    if slot==7 and not intl:slot=9
                    if shop(d,*pos,outward,10.74,5.769,slot,fit=True):continue
            if i%3==0:
                a=d.add('Totem0' if i%2 else 'Totem2',x+side*8.005,y,outward,fit=True,gap=.644)
                if a:d.add('Recycle0',*a.xy(1.435,0),outward,fit=True,gap=.314)
            for off in range(3 if width>19.5 else 2):
                u=width-3.176-off*3.611
                for k in (-1,0,1):
                    if i%4==1 and off==0:
                        # A row following the glass.
                        row(d,x+side*(u-1.118),y+k*3.665,outward,n,occ,True)
                    else:
                        for sign in (-1,1):
                            yp=y+k*4.053+sign*.563
                            row(d,x+side*u,yp,0 if sign>0 else 180,n,occ,True)
            potted(d,(x+side*(width-1.457),y+5.792))
            if i%3==1:potted(d,(x+side*7.838,y-2.561))
            if i%2==0:guest(d,d.frame(x+side*7.311,y+1.163,outward),rot=13.)
def guided(d,x,y0,y1,north,south,ceiling,off=0.,step=66.,walk=True):
    # Bidirectional sign legs. Stop the belts before every cross aisle.
    for i,y in enumerate(np.arange(y0+step*.5,y1-6.,step)):
        if walk and y+step*.426<y1:walkway(d,x+off,y,0,step*.662)
        v=min(y1-2.,y+step*.441)
        top=ceiling(x+off,v) if callable(ceiling) else ceiling
        clear=min(4.026,top-.561)
        if clear<2.76:clear=2.758
        hanging(d,x+off,v,clear,7.393,.867,north,'Boarding Gates',0,top,back=(south,'Boarding Gates','air','up'),ico='air',arrow='up',px=111)
        if i%3==1:
            flights(d,x+off,v-2.3,clear+.431,180,0 if d.city=='T1' else 2,4.997,2.484,top) if top>6.634 else None
    for side in (-1,1):auto_paths(d,(x+off+side*4.065,y0+1.),(x+off+side*4.065,y1-1.),41.,stagger=side>0)
def exchange(d,f,num):
    for delta in [-13.822,13.86,-17.923,17.923,-25.06,25.06]:
        for depth in [4.61,9.326]:
            p=f.shift(delta,-depth)
            if service(d,*p.p,f.a,3,w=7.113,fit=True):return
    raise RuntimeError(('Exchange kiosk',num))
def departure_piers(a,b):
    from inside.exhibits import pods,overnight
    a.parts='Pier';b.parts='Pier'
    # Main terminal T1. The lower-numbered gates are at its north end.
    roof(a,-305.,725.72,2099.68,True)
    # The original stand file combines positions. Follow the current public labels.
    t1list=[]
    for no in range(1,30):
        if no not in CONTACT:continue
        group={25:[25,26],26:[27],27:[28],28:[29,30],29:[31,32]}.get(no)
        ov={25:((-286.5,739.1),-90),6:((-323.5,2080.3),90)}.get(no)
        f=gate(a,no,'',group,ov)
        t1list.append(f)
    # T2 D concourse, flared end galleries look down to the C floor
    roof(b,584.36,804.07,1986.61,False)
    from inside.mobility import glassrail
    for y in [790.9,1999.83]:glassrail(b,(551.76,y),(616.96,y))
    contacts={}
    for no in DNUM:
        ov={59:((616.96,1991.96),-90),89:((616.96,799.06),-90),90:((551.76,799.06),90)}.get(no)
        contacts[no]=gate(b,no,'D',override=ov)
    assert overnight(a,-316.165,2049.472,90.,0,'6–7',4)
    assert pods(a,-293.33,755.7,-90.,0,'25–26',4)
    assert pods(b,570.33,1740.47,90.,3,'D64',4)
    for idx in (62,75):exchange(b,contacts[idx],idx)
    from inside.landmarks import museum
    museum(b)
    # Keep the landside edge opposite D79 free for the B1 connection.
    b.reserve(bounds(570.728,1181.221,11.073,9.973))
    for d,x,west,ys in [(a,-305.,True,(726.2,2099.)),(b,584.36,False,(808.,1983.))]:
        col=0 if west else 3
        width=18.3 if west else 20.327
        edge=1599 if west else 1567
        start=1213 if west else 1253
        carpets(d,x,ys[0],ys[1],width,col)
        # The terminal links join on the inland side, which must stay open for cross-traffic.
        for l,h in [(ys[0],start),(edge,ys[1])]:bands(d,x,l,h,n=1 if west else 0,width=width,intl=west and h==start or not west)
        bands(d,x,start,edge,(-1,) if west else (1,),n=2,width=width,intl=not west)
        ranges=[(ys[0],start,'16 – 24  登机口','25 – 32  登机口'),(edge,ys[1],'1 – 12  登机口','14 – 15  登机口')] if west else [
            (ys[0],start,'D58 – D79','D80 – D90'),(edge,ys[1],'D58 – D69','D71 – D90')]
        for low,high,n,s in ranges:guided(d,x,low,high,n,s,8.173 if west else 8.54)
        for yy in ([1241.,1321.,1400.,1479.,1558.] if west else [1270.,1344.,1421.,1504.]):
            if west:
                s='16 – 32  登机口' if yy<1440 else '15  登机口'
                n='16  登机口' if yy<1440 else '1 – 14  登机口'
            else:n='D58 – D73';s='D75 – D90'
            hanging(d,x,yy,3.93,7.585,.87,n,'Boarding Gates',0,8.533,back=(s,'Boarding Gates','air','up'),ico='air',arrow='up')
        for v in [-4.,4.]:
            auto_paths(d,(x+v,start),(x+v,edge),31.3)
    for d,id,eye,focus in [
        (a,10,(-306.131,1569.,1.674),(-323.5,1555.,2.367)),(a,11,(-301.336,1122.,1.656),(-306.9,1090.,2.117)),
        (a,12,(-301.478,1835.13,1.645),(-291.,1863.,2.113)),(b,13,(587.96,1319.,1.66),(603.7,1324.,2.114)),
        (b,14,(580.373,1692.,1.645),(583.,1622.,4.123)),(b,15,(581.,827.6,1.711),(596.,777.,.773))]:
        picture(d,id,'候机长廊',eye,focus,84)

