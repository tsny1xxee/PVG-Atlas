"""Passenger services, lease-fronts, cafes, washrooms and shop furniture."""
from inside.core import *
from inside.board import INK,WHITE0,YEL,AZURE
from inside.counters import computer,poster,hanging,mounted
from inside.mobility import sealed
from random import Random
SERVICES=[
 ('行李寄存','Left Baggage','bag'),('行李打包','Baggage Wrapping','bag'),('失物招领','Lost and Found','info'),
 ('货币兑换','Currency Exchange',''),('医疗服务','Medical Service','medical'),('问讯处','Information','info'),
 ('中转服务','Transfer Service','air'),('特殊旅客服务','Special Assistance','info'),('行李查询','Baggage Services','bag'),
 ('空铁联运','Air-rail Service','train'),('交通服务','Ground Transportation','metro'),('机票服务','Ticketing','air'),
 ('自助退税','Tax Refund',''),('旅游咨询','Tourist Information','info'),('行李托运','Baggage Drop','bag'),
 ('延误服务','Flight Service','air'),('通信服务','Mobile Service',''),('酒店咨询','Hotels','info'),
 ('邮政服务','Post Office',''),('银行  /  货币兑换','Bank    Currency Exchange','')]
# Concept stores use original fictional signage. Shop types follow the airport concessions list.
BRANDS=[
 ('云间咖啡','CLOUD NINE   COFFEE','164238','b9965b'),('海上书房','READING   SHANGHAI','224052','be9b72'),
 ('旅途便利','TRAVEL   MARKET','065387','d45134'),('上海礼物','GIFTS   OF   SHANGHAI','802333','dfad5b'),
 ('浦江茗茶','RIVER   TEA','314437','8a5744'),('时光精品','TIMELESS   COLLECTION','191d20','c9985b'),
 ('江南味道','JIANGNAN   KITCHEN','873220','c39457'),('免税商店','DUTY   FREE','242b34','ae8365'),
 ('新鲜烘焙','BAKERY   &   CAFÉ','633823','cf955c'),('旅行用品','TRAVEL   ESSENTIALS','2d444e','c38734'),
 ('科技生活','DIGITAL   LIFESTYLE','20445a','88b4cc'),('水岸轻食','RIVERSIDE   DELI','47352e','ae8160')]
COFFEE=(0,4,6,8,11)
def venue(d,f,title,kind,depth=2.621):
    n=getattr(d,'amenity_count',0)
    d.amenity_count=n+1
    z=f.xy(0,-depth)
    t=d.mark(d.id+'amenity'+str(n),title,*z,-f.a,kind,1.327)
    t['_approach']=[*pair(f.p),f.a,max(depth,5.391 if kind in ('shop','eat','wc','care') else 4.912)]
def furniture():
    palette=['d7b854','f8e8a5','6ca89f','3874ab','b34d29','61807c','f4984e','82b43a','d2bea5','fffdf0','b64241','4a3b40','4288b6','efe5cf']
    for i in range(5):
        r=Random(14607+i)
        q=kit('Shelf'+str(i),58);m=q.m
        m.box(0,.0,.093,1.392,.435,.172,BASE)
        for j in (-1,1):
            m.box(j*.689,0,.92,.044,.39,1.843,WALNUT if i in (1,4) else MIST)
        m.box(0,.192,.96,1.392,.031,1.684,NAVY if i==4 else IVORY)
        for j in range(6):
            h=.179+.325*j
            m.box(0,-.014,h,1.378,.415,.042,WALNUT if i in (1,4) else IVORY)
            m.box(0,-.224,h,1.396,.026,.041,STEEL)
            if j>0:m.box(0,-.162,h-.018,1.303,.072,.022,mat('ffe7bc',.38,0,1.05))
            if j==5:break
            n=r.randint(7,10) if i!=1 else 13
            v=r.randint(0,5)
            for k in range(n):
                if k>2 and (k+4*j)%11==0:continue
                u=-.649+(k+.5)*1.296/n
                col=mat(palette[(v+k//3*2+j)%14 if i!=1 else r.randrange(14)],.43,.07)
                tall=r.uniform(.194,.272)
                width=1.236/n
                if i in (0,2) and j%2==0:
                    rad=width*.388
                    m.pole(u,-.115,h+.021,tall-.081,rad,col,7,caps=False)
                    m.pole(u,-.115,h+tall-.06,.036,rad,col,7,rad*.521,False)
                    m.pole(u,-.115,h+tall-.024,.041,rad*.528,WHITE,7)
                    m.box(u,-.115-rad,h+.095,width*.575,.018,.061,PAPER)
                else:
                    m.box(u,-.023,h+.019+tall*.5,width,.246,tall,col)
                    m.box(u,-.149,h+tall*.59,width*.78,.01,tall*.165,IVORY)
                    if i!=1:m.box(u,-.15,h+tall*.79,width*.58,.012,.017,DARK)
                m.box(u,-.24,h,width*.631,.009,.033,IVORY)
        q.block(0,-.01,1.416,.451)
    for k in range(3):
        q=kit('Bistro'+str(k),79);m=q.m
        for z,r,h,c in [(0,.324,.046,BASE),(.035,.057,.674,STEEL),(.693,.372,.033,WALNUT),(.72,.438,.051,IVORY)]:
            m.pole(0,0,z,h,r,c,20)
        for i in (-1,1):
            f=Frame(i*.674,0,0,i*90.)
            for u in [-.191,.191]:
                for v in [-.185,.185]:
                    f.tube(m,(u*1.201,v*1.201,0),(u,v,.441),.024,WALNUT,8,.034)
                f.tube(m,(u,-.17,.421),(u,-.28,.834),.024,WALNUT,8)
            c=(mat('605342'),mat('48777a'),mat('9c5236'))[k]
            f.box(m,0,0,.456,.482,.488,.079,c)
            f.box(m,0,-.288,.782,.519,.085,.212,c)
            f.box(m,0,-.29,.895,.526,.083,.04,OAK)
            m.pole(.247*i,.107,.746,.154,.046,IVORY,12,.057)
            m.pole(.247*i,.107,.899,.022,.059,GRAPH,12)
            if i==1 and k:m.pole(.042,-.217,.766,.019,.131,PAPER,14)
        q.block(0,0,2.057,.965,r=.33)
    q=kit('CoffeeBar',73);m=q.m
    m.box(0,0,.558,3.846,.966,1.094,WALNUT)
    m.box(0,-.476,.136,3.85,.102,.18,BASE)
    for x in np.linspace(-1.874,1.874,49):m.box(x,-.49,.603,.043,.074,.809,OAK)
    m.box(0,0,1.09,3.984,1.099,.093,GRAPH)
    m.box(0,-.524,1.006,3.877,.042,.031,mat('ffc176',.4,0,2.1))
    computer(q,-1.42,.128,1.142,.833,180.,False)
    m.box(.87,.094,1.399,1.723,.696,.523,BASE)
    m.box(.867,.073,1.674,1.744,.733,.064,STEEL)
    for x in (.32,.879,1.44):
        m.box(x,-.266,1.46,.413,.076,.272,DARK)
        m.box(x,-.308,1.497,.358,.019,.093,mat('f5ba5e',.41,.12,.62))
        for i in range(3):m.pole(x-.14+.14*i,0,1.709,.105,.048,IVORY,9,.06)
    for i in range(5):
        x=-.974+i*.166
        m.pole(x,-.184,1.126,.246+i*.03,.057,PAPER,10,.068)
        m.pole(x,-.184,1.364+i*.03,.018,.071,GRAPH,10)
    q.block(0,0,3.984,1.101)
    q=kit('Pendant',90);m=q.m
    m.pole(0,0,.631,1.612,.014,DARK,6)
    m.pole(0,0,.437,.234,.057,BRASS,14)
    m.pole(0,0,.291,.191,.269,BRASS,18,.07)
    q.use('lamp').pole(0,0,.265,.04,.233,mat('ffcd85',.35,0,4.),20)
    q=kit('Sink',54);m=q.m
    m.box(0,.086,.417,1.119,.472,.801,OAK)
    m.box(0,0,.851,1.138,.742,.146,PAPER)
    form(m,[(0,-.033,.924,.247,.165),(0,-.033,1.,.306,.221),(0,-.033,1.014,.275,.207),(0,-.033,.966,.138,.131)],WHITE,24)
    m.disc(0,-.033,.967,.138,STEEL,22)
    m.pole(0,.246,.907,.285,.025,CHROME,9)
    m.tube((0,.246,1.192),(0,.031,1.16),.022,CHROME,9)
    m.pole(.334,.171,.919,.156,.038,SKY,9)
    m.box(0,.333,1.756,1.129,.053,1.29,mat('a7b9bf',.08,.77))
    for u in (-.512,.512):q.use('lamp').box(u,.302,1.747,.041,.021,1.218,LED)
    q.block(0,0,1.144,.741)
    q=kit('Packing',82);m=q.m
    bevel(m,0,0,.145,1.443,1.112,.29,.136,SKY)
    m.pole(0,0,.292,.084,.511,GRAPH,20)
    m.box(.605,0,.867,.244,.224,1.408,MIST)
    m.pole(.497,0,.399,.786,.084,PAPER,14)
    q.block(0,0,1.462,1.111)
def canopy(d,f,w,l,h,wood=False):
    f.box(d.use('wood' if wood else 'panel','Shops'),0,l*.5,h+.086,w,l,.168,OAK if wood else IVORY)
    m=d.use('lamp','Shops')
    for i in np.linspace(-w/2+1.31,w/2-1.31,max(2,round(w/2.825))):
        for j in np.linspace(.63,l-.82,max(2,round(l/3.1))):
            f.pole(m,i,j,h-.05,.051,.103,LED,9)
    d.spot(*f.xy(0,l*.466),h-.236,max(w*.855,6.),1.56,'ffdbba' if wood else 'fff1db')
def surround(d,f,w,l,h,front,bg,cl,ring=True):
    m=d.use('m','Shops')
    for i in [-1,1]:
        d.barrier(f.xy(i*(w/2-.112),0),f.xy(i*(w/2-.112),l),h,.206)
        f.box(m,i*(w/2-.172),0,h*.5,.366,.337,h,cl)
    d.barrier(f.xy(-w/2,l-.105),f.xy(w/2,l-.105),h,.201)
    depth=max(.324,min(.713,h-2.086))
    f.box(m,0,-.042,h-depth*.5,w,.322,depth,cl)
    t,e,ico=front
    f.sign(d,0,-.208,h-depth*.5,min(w-.24,11.6),depth-.038,t,e,ico=ico,bg=bg,px=122,power=1.08)
    if ring:
        f.box(d.use('lamp','Shops'),0,-.136,h-depth-.022,w-.064,.234,.044,LED)
def shop(d,x,y,a=0,w=12.,l=7.,n=0,h=None,fit=False):
    f=d.frame(x,y,a)
    if fit and not d.can(f.shape(0,l*.5-.421,w,l+.847),.36):return False
    h=h or min(4.22,d.clear-.341)
    h=max(h,3.18)
    h=d.limit(f.shape(0,l*.5,w+.08,l+.56),h+.19)-.19
    cn,en,col,tone=BRANDS[n]
    cafe=n in COFFEE
    cl=mat(col,.426,.118)
    m=d.use('m','Shops');g=d.use('glass','Shops')
    surround(d,f,w,l,h,(cn,en,'coffee' if cafe else ''),'#'+col,cl)
    canopy(d,f,w,l,h,cafe)
    d.zone(f.shape(0,l*.5,w,l),cn)
    CTR['Cafe' if cafe else 'Store']+=1
    venue(d,f,cn,'eat' if cafe else 'shop',3.847)
    d.reserve(f.shape(0,l*.275,w,l*1.56))
    # Open center with storefront ends, transom plates, spotlit displays, interior fittings.
    clear=min(w*.589,6.33);pane=(w-clear)*.5-.23
    for s in (-1,1):
        u=s*(w*.5-.208-pane*.5)
        f.box(g,u,-.032,h*.441,pane,.026,h*.869,GLAZE)
        f.box(m,u,-.032,.093,pane,.115,.186,BASE)
        f.box(m,s*clear*.5,-.035,h*.411,.071,.119,h*.8,BRASS)
        d.block(f.shape(u,0,pane,.134),'shopfront',True)
        if pane>1.36 and n%3==1:
            p=f.shift(u,.538)
            poster(d,*p.p,1.674,min(pane-.176,1.445),2.355,a,n%5,True)
    if cafe:
        d.at(f,'CoffeeBar',0,l-2.044)
        if l>=5.6:
            d.at(f,'Concierge0',.34,l-.944,180)
        for k in (-1,0,1):
            f.sign(d,k*1.493,l-.22,min(h-1.03,2.428),1.431,1.183,'饮品单','ORDER HERE',style='menu',bg='#181811',px=249)
            d.at(f,'Pendant',k*1.56,l-2.52,dz=h-2.244,collide=False)
        for s in (-1,1):
            if w>8.45:
                for v in np.arange(1.853,l-1.069,2.75):
                    d.at(f,'Bistro'+str((n+int(v))%3),s*(w*.5-1.611),v,90)
    else:
        for i,u in enumerate(np.arange(-w*.5+1.11,w*.5-.98,1.483)):
            d.at(f,'Shelf'+str((i+n)%5),u,l-.476)
        for side in [-1,1]:
            for j,v in enumerate(np.arange(2.251,l-1.711,1.488)):
                d.at(f,'Shelf'+str((j+n)%5),side*(w*.5-.527),v,side*-90)
        if l>5.42:
            d.at(f,'SalesPod',-w*.222,1.612)
            if w>8.:d.at(f,'Dispatch0',-w*.22,2.636,180)
            for u in np.arange(1.61,w*.5-1.649,2.911):
                for j,v in enumerate(np.arange(2.323,l-1.781,1.465)):
                    for s in (-1,1):d.at(f,'Shelf'+str((j+n)%5),u+s*.237,v,90*s)
        if w>7:f.sign(d,0,l-.231,h-.69,min(w*.755,9.),.746,en,'',style='single',bg='#'+col)
    return True

def service(d,x,y,a,n,w=6.86,l=3.391,h=3.469,fit=False):
    f=d.frame(x,y,a)
    if fit and not d.can(f.shape(0,l/2-.387,w,l+1.601),.32):return False
    h=d.limit(f.shape(0,l*.5,w+.08,l+.56),min(h,d.clear-.232))
    key=SERVICES[n]
    m=d.use('m','Services')
    color='#116c63' if n==4 else '#00633d' if n==18 else '#0c437b' if n in (0,7,6,10,19) else '#1b355c'
    cl=mat(color,.3,.318)
    f.box(m,0,l-.1,h*.5,w,.201,h,MIST)
    for side in (-1,1):
        f.box(m,side*(w/2-.139),l*.5,h*.5,.278,l,h,cl)
        f.box(m,side*(w/2-.42),l-.274,h*.5,.062,.121,h,BRASS)
    f.box(m,0,l*.5,h-.04,w,l,.112,IVORY)
    f.box(m,0,.156,h-.353,w,.539,.718,cl)
    f.sign(d,0,-.118,h-.35,w-.081,.652,key[0],key[1],bg=color,ico=key[2],px=107)
    f.box(d.use('lamp','Services'),0,.179,h-.73,w-.424,.141,.045,LED)
    d.at(f,'ServicePod',0,.466,collide=False)
    f.box(m,0,.516,.491,w-.179,.689,.951,IVORY)
    f.box(m,0,.537,1.018,w-.175,.814,.104,BASE)
    for j in (-1,1):f.box(m,j*(w*.245+.73),.142,.51,max(.05,w*.5-1.56),.038,.793,cl)
    f.sign(d,0,-.063,.61,2.218,.419,key[0],key[1],bg=color,px=83)
    d.at(f,'Dispatch'+str(n%2),-.638,1.373,180,collide=False)
    if n in (0,1,8):
        for u in np.linspace(-w*.38,w*.38,4):d.at(f,'CabinSpinner'+str(int(u+50)%4),u,l-.585,collide=False)
    else:f.sign(d,0,l-.202,1.842,w*.6,.71,key[1],a=0,style='single',bg=color,px=78)
    d.block(f.shape(0,l*.5,w,l),'service '+key[1],check=True)
    d.reserve(f.shape(0,-1.122,w,2.242))
    d.spot(*f.xy(0,-.94),3.01,6.4,.81)
    if n==1 and w>5.72:
        d.at(f,'Packing',w*.39,-.816)
        d.at(f,'Case1',w*.39,-.816,dz=.382,collide=False)
    if n==7:d.at(f,'Wheelchair',w*.38,-.863,170)
    CTR['Service '+key[1]]+=1
    d.zone(f.shape(0,.2,w+1.,6.4),key[0])
    venue(d,f,key[0],'care' if n in (4,7) else 'baggage' if n in (0,1,2,8,14) else 'desk',3.179)
    return True
def washroom(d,x,y,a,w=11.62,l=5.92,mode='wc',fit=False):
    f=d.frame(x,y,a)
    if fit and not d.can(f.shape(0,l/2-.598,w,l+1.196),.35):return False
    h=d.limit(f.shape(0,l*.5,w+.08,l+.56),min(d.clear,3.947))-.178
    m=d.use('m','Amenities');wood=d.use('wood','Amenities')
    title,en,ico=dict(wc=('卫生间','Toilets','wc'),nursery=('母婴室','Baby Care',''),change=('更衣室','Changing Room',''),shower=('淋浴间','Showers',''),family=('家庭卫生间','Family Restroom','wc'))[mode]
    grand=mode=='nursery' and w>=10.
    if grand:
        title='婴幼儿友好空间' if x>500 else '综合母婴室'
        en='Family Care Suite'
    surround(d,f,w,l,h,(title,en,ico),'#af622c' if grand else INK,mat('af622c') if grand else BLUE)
    canopy(d,f,w,l,h,False)
    d.zone(f.shape(0,l*.5,w,l),title)
    d.reserve(f.shape(0,l*.5-.827,w,l+1.654))
    if mode=='wc':
        d.barrier(f.xy(0,2.453),f.xy(0,l),h,.173)
        # A closed nursing room shares the centre of the amenity block.
        # Men and women enter separately on either side of the vestibule.
        from inside.family import latch,MINT
        f.box(wood,0,1.315,h*.495,2.127,2.443,h*.982,mat('d7ad83',.507))
        f.box(m,0,1.319,.151,2.151,2.445,.21,STEEL)
        latch(d,f.shift(0,.063),2.119,min(h-.052,2.799),'母婴室','Baby Care',MINT,0)
        f.sign(d,0,-.057,2.414,1.608,.337,'母婴室   Baby Care','',style='single',bg='#497d75',px=94)
        d.block(f.shape(0,1.142,2.171,2.788),'Private nursing booth',True)
        CTR['Nursing booths']+=1
    for side in (-1,1):
        t='男  MEN' if side<0 else '女  WOMEN'
        if mode=='wc':
            th=w*.5
            f.box(m,side*w*.263,.124,2.456,w*.238,.119,.41,STEEL)
            f.sign(d,side*w*.263,.058,2.455,w*.235,.409,t,'',style='single',bg='#16768d' if side<0 else '#963c61',px=97)
            d.block(f.shape(side*.537,.089,1.062,.183),'wall',True)
        if mode!='wc' and side<0:continue
        mid=side*w*.25 if mode=='wc' else 0.
        span=w*.5 if mode=='wc' else w
        if mode in ('wc','shower','change','family'):
            count=max(1,int((span-.5)/1.417)) if mode=='wc' else max(1,int((span-.42)/2.))
            wid=(span-.504)/count
            for k in range(count):
                u=mid-span*.5+.256+wid*(k+.5)
                f.box(wood,u,l-1.966,1.184,wid-.042,.083,2.152,tint(OAK,.91 if k%2==1 else .77))
                f.box(m,u+wid*.5,l-1.917,1.241,.06,.156,2.417,STEEL)
                f.box(m,u-wid*.351,l-2.056,1.031,.153,.058,.043,CHROME)
                f.box(m,u-wid*.35,l-2.046,1.122,.076,.018,.041,RED if k%3==1 else TEAL)
                if k==count-1 or mode!='wc':
                    occupied=k%3==1
                    f.sign(d,u,l-2.016,1.736,.48,.32,'使用中' if occupied else title,'Occupied' if occupied else en,bg=INK,px=58)
            f.box(m,mid,l-.979,1.393,span-.378,1.778,2.417,MIST)
            d.block(f.shape(mid,l-1.069,span-.322,2.103),'private cubicles',True)
        if mode in ('wc','shower','family'):
            for i in range(2 if l>5.32 else 1):
                d.at(f,'Sink',side*(w/2-.601),1.03+i*1.18,side*-90)
        if mode=='nursery':
            from inside import family
            family.room(d,f,w,l,h)
    if mode=='wc':
        leftpost=f.shift(-w*.5+.634,-.55)
        d.at(leftpost,'Drinking')
        leftpost.sign(d,0,.202,2.309,1.687,.398,'饮用水','Drinking Water',ico='drink')
        d.at(f,'Recycle0',w*.5-.807,-.394)
    CTR['Amenity '+mode]+=1
    venue(d,f,title,'wc' if mode=='wc' else 'care',3.561)
    if mode=='wc':
        near=LOCATIONS[-1]
        d.mark(near['id']+'Baby','母婴室',*f.xy(.061,-2.432),-f.a,'care',-2.5,0,88)
    return True
def island(d,x,y,a=0,kind=1,lantern=True,title='',fit=False):
    f=d.frame(x,y,a)
    if fit and not d.can(f.shape(0,0,9.42,6.7),.22):return False
    d.at(f,'Info'+str(kind),check=True)
    d.at(f,'Concierge0',-.65,.208,180,collide=False)
    d.at(f,'Dispatch1',1.83,.402,181,collide=False)
    d.at(f,'Totem2',-4.324,-.239,-16)
    d.at(f,'Totem1' if kind==2 else 'Totem0',4.324,-.239,16)
    d.reserve(f.shape(0,-.772,9.9,5.03))
    m=d.use('m','Information');l=d.use('lamp','Information')
    if lantern:
        h=4.906 if kind==0 and d.id in ("T13","T23") else min(4.704,d.clear-.367)
        r=4.19
        f.pole(m,0,0,h-.406,.578,r,NAVY if kind!=2 else GRAPH,56)
        f.pole(m,0,0,h-.514,.11,r+.02,IVORY,56)
        for rad in [3.93,2.934,.913]:
            rail(l,arcpts(x,y,rad,0,360,49),d.z+h-.549,.051,LED,7)
        for i in range(8):
            p=f.shift(a=i*45)
            u=(title or ['旅客服务中心','问讯处','上海综合服务','中转服务'][kind]) if i%2==0 else ['PASSENGER SERVICE','INFORMATION','INTERNATIONAL SERVICES','TRANSFER'][kind]
            p.box(m,0,-r,h-.105,2*r*tan(pi/8),.046,.568,NAVY if kind!=2 else GRAPH)
            p.sign(d,0,-r-.025,h-.105,2.979,.439,u,'',style='single',bg=INK if kind!=2 else '#24292e',px=67)
        for i in (-1,1):f.pole(m,3.*i,1.04,2.21,h-2.61,.089,CHROME,10)
    d.spot(x,y,min(3.46,d.clear-.35),9.,1.4)
    d.zone(f.shape(0,0,11.2,9.),title or ['旅客服务中心','问讯处','一站式综合服务','中转服务'][kind])
    CTR['Info islands']+=1
    if lantern and kind!=0:venue(d,f,title or ['旅客服务中心','问讯处','一站式综合服务','中转服务'][kind],'desk',5.063)
    return True

