"""Fine-scale fixtures mapped to the airport's passenger service index."""
from inside.core import *
from inside.retail import service,washroom
from inside.people import potted
from inside.counters import poster
from inside.structure import carpet
from random import Random

PLACED={}
def locate(d,x,y,w,l,angles=(0,180,90,-90),radius=17.,clear=2.83,step=1.):
    # Try a regular search centred on an identified gate. Leave an open approach.
    opts=sorted((a*a+b*b+.648*i,a,b,t) for a in np.arange(-radius,radius+.01,step) for b in np.arange(-radius,radius+.01,step) if a*a+b*b<=radius*radius for i,t in enumerate(angles))
    for _,a,b,t in opts:
        p=d.frame(x+a,y+b,t)
        if not d.can(p.shape(0,-.684,w+.679,l+1.59),.14):continue
        if d.limit(p.shape(0,0,w+.058,l+.098),clear+.092)<clear:continue
        return p

# The target coordinate is the preferred centre in the hall, not the observation point.
PROJECTS=[
    ('Ride6','T13',-297.,2078.,90,'cycle','6'),
    ('Ride21','T13',-293.,984.,-90,'cycle','21–22'),
    ('RideH105','S12',-306.,-39.,90,'cycle','H105'),
    ('RideC77','Mid',586.,1236.,90,'cycle','C77'),
    ('RideH183','S22',591.,20.,-90,'cycle','H183'),
    ('Ping16','T13',-298.,1396.,-90,'table','16'),
    ('PingD65','T23',583.,1715.,90,'table','D65'),
    ('Post1','T13',-174.,1593.,90,'post','T1 · A 岛'),
    ('Post2','Mid',373.,1275.,-90,'post','T2 · 五洲南路'),
    ('Bank2','T23',384.,1273.,-90,'bank','T2 · B 岛'),
    ('CareT1N','T13',-292.,1826.,-90,'mother','T1 北'),
    ('CareT1S','T13',-292.,1065.,-90,'mother','T1 南'),
    ('CareD','T23',570.,1335.,90,'mother','D 区'),
    ('CareH1','S12',-242.,-481.,90,'mother','S1'),
    ('CareH2','S22',532.,-481.,-90,'mother','S2'),
    ('CareG1','S13',-245.,-417.,90,'mother','S1'),
    ('CareG2','S23',530.,-417.,-90,'mother','S2'),
    ('ShowerT2','Mid',508.,1301.,90,'bath','T2 中转'),
    ('T1Wel','T13',-120.,1456.,90,'wheel','7 号门'),
    ('T2Wel','T23',375.,1394.,-90,'wheel','24 号门'),
    ('T1chair15','T13',-307.,1481.,90,'wheel','15'),
    ('T1chair18','T13',-307.,1240.,90,'wheel','18'),
    ('T1chair3','Mid',-300.,1916.,-90,'wheel','3 号到达'),
    ('T1chair29','Mid',-299.,956.,-90,'wheel','29 号到达'),
    ('T2chair73','T23',591.,1410.,-90,'wheel','D73'),
    ('T2chair71','T2M',600.,1509.,-90,'wheel','D71 到达'),
    ('T2chairDom','Mid',554.,1491.,-90,'wheel','国内捷运'),
    ('T2chairIntl','T2M',600.,1167.,-90,'wheel','国际捷运'),
    ('S1chair1','S13',-238.,-467.,90,'wheel','S1 国际'),
    ('S1chair2','S12',-253.,-467.,90,'wheel','S1 国内'),
]
DIMS={'cycle':(5.823,3.188,2.51),'table':(6.583,4.994,2.51),'post':(6.818,3.626,3.414),'bank':(7.303,3.784,3.414),
    'wheel':(2.261,1.421,2.231),'charge':(2.836,1.221,2.165),'mother':(8.934,5.128,3.231),'bath':(9.618,5.453,2.728)}
def locations():
    for k,v,nums in [('T1door','T13',[4,8,9]),('T1exit','T11',[2,15]),('T2door','T23',[20,22,25,29]),('T2exit','T21',[29])]:
        for n in nums:
            pt=next(s['p'] for s in LOCATIONS if s['id']==k+str(n))
            sg=1 if k.startswith('T1') else -1
            yield 'Power'+k+str(n),v,pt[0]-sg*(12.5 if 'door' in k else 4.312),pt[1]+4.992,90*sg,'charge',str(n)+' 号门'
    yield 'Power2A','Mid',392.151,1329.,-90,'charge','2A'
    yield 'Power2C','Mid',392.151,1511.,-90,'charge','2C'

def plan(d,id,x,y,a,t,label):
    w,l,h=DIMS[t]
    angles=list(dict.fromkeys([a,a+180,0.,180.,90.,-90.]))
    # Leave additional viewing and turning space outside a service counter.
    if id=='Post2':x,y,angles=376.,1276.,[180.]
    if id=='T2chair71':x,y,angles=600.,1507.,[0.]
    best=locate(d,x,y,w,l,angles,14.,h,step=2.)
    if best is None:best=locate(d,x,y,w,l,angles,26.,h,1.)
    if best:PLACED[id]=[d.id,*pair(best.p),best.a,round(float(np.linalg.norm(vec(x,y)-best.p)),2)]
    return best

def bike(d,f,j):
    m=d.use('m','Cycling');l=d.use('lamp','Cycling')
    skin=mat(['008693','d56428','2984c5','d66055'][j%4],.263,.277)
    for sg in (-1,1):
        f.tube(m,(-.36,sg*.546,.077),(.36,sg*.546,.077),.039,DARK,9)
        for u in (-.32,.32):f.pole(m,u,sg*.546,.024,.072,.061,RUBBER,9)
    for v0,z0,v1,z1,r,c in [(-.55,.117,.568,.117,.02,GRAPH),(-.32,.168,.453,.168,.055,skin),
        (-.526,.098,.253,.78,.051,DARK),(.514,.113,.303,.889,.056,skin),(-.262,.831,-.017,.301,.052,skin),
        (-.279,.882,-.179,.612,.033,CHROME),(.317,.844,.273,1.135,.031,CHROME),(-.259,.661,.29,.731,.037,DARK)]:
        f.tube(m,(0,v0,z0),(0,v1,z1),r,c,10)
    for v,z,r,w,c in [(.426,.426,.246,.118,BASE),(.426,.426,.227,.131,skin),(.426,.426,.18,.137,DARK),
                      (.426,.426,.082,.147,STEEL),(-.076,.337,.12,.133,GRAPH),(-.076,.337,.081,.141,CHROME)]:
        f.tube(m,(-w*.5,v,z),(w*.5,v,z),r,c,28)
    for sg in (-1,1):
        f.tube(m,(.092*sg,-.076,.337),(.092*sg,-.076+.099*sg,.337+.109*sg),.021,CHROME,9)
        f.box(m,.151*sg,-.076+.099*sg,.337+.109*sg,.133,.096,.027,GRAPH)
        f.tube(m,(.209*sg,.281,1.04),(.224*sg,.364,1.226),.027,RUBBER,9)
        f.tube(m,(.209*sg,.281,1.04),(.227*sg,.168,1.057),.025,GRAPH,9)
    f.tube(m,(-.224,.281,1.04),(.224,.281,1.04),.022,DARK,9)
    f.box(m,0,.282,1.251,.301,.056,.252,BASE)
    f.box(m,0,.243,1.253,.279,.026,.225,DARK)
    for z in np.arange(0.,.128,.037):
        f.box(l,-.024,.228,1.193+z,.188-z,.012,.01,COOL if z>.071 else GREEN)
    bevel(m,*f.pt(0,-.292,.906),.21,.184,.093,.061,RUBBER,f.a)
    bevel(m,*f.pt(0,-.19,.908),.114,.198,.081,.043,DARK,f.a)
    d.block(f.shape(0,.066,.698,1.247),'Exercise bike')
def activities(d,f,k,t,label):
    spin=t=='cycle'
    title,en=('动感单车体验区','Cycling') if spin else ('乒乓球体验区','Table Tennis')
    w,depth,h=DIMS[t]
    carpet(d,f.shape(0,0,w,depth,r=.341),5 if spin else 0,edge=True,at=.057)
    m=d.use('m','Activity');l=d.use('lamp','Activity')
    p=f.shift(0,depth/2-.165)
    col=mat('105961',.367,.043)
    p.box(m,0,0,1.214,w-.33,.204,2.414,col)
    for u in (-.47*w,.47*w):
        p.box(m,u,0,1.153,.083,.34,2.29,BRASS)
        p.box(l,u,-.181,1.248,.041,.035,2.19,LED)
    p.sign(d,0,-.109,1.884,w-.445,.852,title,en,bg='#0c555e',fg='#fffefc',px=127)
    p.sign(d,0,.109,1.727,w-.445,1.271,title,en,180,bg='#125764',px=113)
    p.box(l,0,-.125,2.357,w-.407,.058,.042,COOL)
    d.block(p.shape(0,0,w-.205,.371),title)
    for j in range(14):
        v=.124+.246*(1.+sin(j*.886))
        p.box(m,(j-6.5)*w*.058,-.105,.315+v/2,.171,.034,v,mat('3f9e90' if j%2 else '79b6a0',.41))
    if spin:
        for j,u in enumerate([-.325,-.108,.108,.325]):bike(d,f.shift(u*w,-.12,.048),j)
        for u in (-.246,.246):p.sign(d,u*w,-.118,1.288,w*.414,.245,label+'    ·    PVG',style='single',bg='#105a62')
    else:
        height=.816
        f.box(m,0,0,height-.021,2.741,1.528,.042,mat('07508a',.671))
        f.rect(m,0,0,height+.002,2.73,.009,IVORY)
        for side in (-1,1):
            f.rect(m,1.355*side,0,height+.002,.023,1.519,WHITE)
            f.rect(m,0,side*.749,height+.002,2.739,.019,WHITE)
            f.box(m,0,side*.724,.726,2.708,.061,.101,DARK)
            f.pole(m,0,.804*side,.68,.328,.018,BASE)
            for s in (-1,1):
                f.box(m,.939*s,.551*side,.439,.064,.064,.668,BASE)
                f.tube(m,(.71*s,.571*side,.695),(1.033*s,.571*side,.267),.022,DARK,6)
                f.tube(m,(.939*s,.508*side,.124),(.939*s,.582*side,.124),.059,RUBBER,9)
            f.box(m,side*.949,0,.251,.077,1.274,.064,STEEL)
            f.pole(m,1.047*side,.366*side,height+.009,.018,.083,RED if side<0 else RUBBER,20)
            f.box(m,1.167*side,.366*side,height+.016,.155,.044,.022,OAK)
        for j in range(9):f.tube(m,(0,-.81,.828+j*.017),(0,.81,.828+j*.017),.0028,DARK,4)
        for j in range(51):f.box(m,0,(j-25)*.032,.894,.003,.004,.147,GRAPH)
        f.tube(m,(0,-.827,.973),(0,.827,.973),.009,WHITE,6)
        d.block(f.shape(0,0,2.752,1.653),'Table tennis')
        for j in range(3):
            x,y=f.xy(.341+j*.058,.495+j*.032)
            form(m,[(x,y,d.z+height+.027+.02*sin(z),.02*cos(z),.02*cos(z)) for z in np.linspace(-1.51,1.51,8)],GOLD,n=10)
    d.spot(*f.p,2.873,5.523,.77)
    d.mark(k,label+' · '+title,*f.xy(-1.087,-depth*.5-2.461),-f.a+14.6,'service',-6.436,0,85)
    d.zone(f.shape(0,0,w+.94,depth+2.423),title)
    CTR['Stationary bikes' if spin else 'Ping pong tables']+=4 if spin else 1

def chair_station(d,f,k,label):
    m=d.use('m','MobilityStation')
    f.box(m,0,.524,1.026,2.21,.17,2.041,STEEL)
    f.box(m,0,.401,1.672,2.204,.097,.693,TEAL)
    f.sign(d,0,.346,1.672,2.181,.667,'共享轮椅','Wheelchair Service',bg='#126364',px=97)
    for side in (-1,1):
        f.box(m,side*1.051,-.013,.386,.087,1.274,.728,WHITE)
        f.box(m,side*1.047,-.018,.755,.116,1.276,.075,CHROME)
        d.at(f,'Wheelchair',side*.475,0.,180)
    d.block(f.shape(0,-.027,2.245,1.338),'Wheelchair rack',True)
    d.mark(k,label+' · 共享轮椅',*f.xy(.111,-3.468),-f.a-2.,'care',-9.04)
    CTR['Wheelchair areas']+=1
def charging(d,f,k,label):
    m=d.use('m','Charge')
    f.box(m,0,.351,1.096,.991,.113,2.192,STEEL)
    f.box(m,0,.315,1.897,1.426,.164,.651,BLUE)
    for a in [0,180]:
        f.shift(0,.315,a=a).sign(d,0,-.087,1.897,1.409,.607,'充电','Charging',ico='power',px=112)
    f.box(m,0,0,1.019,2.762,.641,.102,OAK)
    f.box(m,0,.194,1.199,2.666,.097,.22,GRAPH)
    for j in [-1,1]:
        f.box(m,1.287*j,0,.483,.137,.567,.944,BASE)
        f.box(m,1.29*j,0,.054,.226,.602,.107,STEEL)
        for q in [.354,.862]:
            p=f.shift(j*q)
            p.box(m,0,.134,1.193,.195,.034,.114,MIST)
            for z in [-.066,.066]:
                p.box(m,z,.112,1.197,.023,.012,.051,RUBBER)
            p.box(m,0,.112,1.21,.043,.011,.015,DARK)
            p.box(d.use('lamp','Charge'),0,.111,1.164,.025,.01,.008,COOL)
        p=f.shift(.931*j,-.451)
        p.pole(m,0,0,0,.081,.206,CHROME)
        p.pole(m,0,0,.077,.537,.041,STEEL)
        p.pole(m,0,0,.592,.098,.212,BLUE,16)
    d.block(f.shape(0,-.098,2.811,1.173),'Power table')
    d.mark(k,label+' · 充电台',*f.xy(-.941,-3.48),-f.a+11.,'service',-8.93)
    CTR['Charging tables']+=1
def call_box(d,n,y):
    # Approach from the public drop-off island without opening employee spaces.
    f=d.frame(-103. if n==6 else 353.5,y,90 if n==6 else -90).shift(-2.821,-.23)
    m=d.use('m','Assistance')
    f.box(m,0,0,1.183,.773,.223,2.311,TEAL)
    f.box(m,0,-.123,1.063,.365,.066,.642,MIST)
    f.tube(m,(0,-.158,1.093),(0,-.203,1.093),.092,BRASS,16)
    f.tube(m,(0,-.204,1.093),(0,-.232,1.093),.06,RED,16)
    f.sign(d,0,-.115,1.888,.747,.846,'一键呼叫','Assistance',bg='#126364',px=123)
    for j in range(4):f.box(m,0,-.164,.812+j*.029,.211,.008,.018,DARK)
    d.block(f.shape(0,-.067,.778,.388),'Assistance')
    d.mark('Assist'+d.city,str(n)+' 号门 · 协助呼叫',*f.xy(.884,-2.65),-f.a-18.,'care',-5.879)
def outlet(d,f,label,bank=False):
    p=f.shift(2.07,-.602)
    m=d.use('m','Services')
    p.pole(m,0,0,0,.204,.278,BASE,16)
    p.box(m,0,0,.694,.557,.491,1.023,GREEN if not bank else BLUE)
    p.box(m,0,0,1.158,.617,.538,.233,TEAL)
    p.box(m,0,-.278,1.146,.476,.023,.056,RUBBER)
    p.sign(d,0,-.249,.808,.536,.483,'邮筒','Mail',bg='#177042',px=103)
    for j in range(7):
        r=f.shift(-2.127+(j%3)*.544,2.93-.244*(j//3))
        r.box(m,0,0,.273,.424,.205,.536,mat('bf9c76'))
        r.box(m,0,-.107,.341,.209,.009,.171,PAPER)
    d.block(p.shape(0,0,.633,.569),'Postbox')
def build():
    from kerbside import entrances
    for key,n in [('T13',6),('T23',28)]:
        call_box(FLOORS[key],n,dict(entrances(key[:2]))[n])
    for k,lev,x,y,a,t,label in [*PROJECTS,*locations()]:
        d=FLOORS[lev]
        f=plan(d,k,x,y,a,t,label)
        assert f is not None,k
        w,l,h=DIMS[t]
        if t in ('table','cycle'):activities(d,f,k,t,label)
        elif t=='wheel':chair_station(d,f,k,label)
        elif t=='charge':charging(d,f,k,label)
        elif t=='mother' or t=='bath':
            q=f.shift(0,-l*.5)
            assert washroom(d,*q.p,q.a,w=w,l=l,mode='nursery' if t=='mother' else 'shower')
            LOCATIONS[-1]['id']=k
        else:
            q=f.shift(0,-l*.5)
            assert service(d,*q.p,q.a,18 if t=='post' else 19,w=w,l=l,h=h)
            LOCATIONS[-1]['id']=k
            if t=='post':outlet(d,q,label)
            if t=='bank':d.at(q,'ATM',-2.433,-.719,a=0,fit=True)
        d.reserve(f.shape(0,0,w,l))
    file_json(BUILD/'Amenities.json',PLACED,True)
