"""Check-in, self service, gate furniture and bilingual signs."""
from inside.core import *
from inside.board import INK,AZURE,WHITE0,YEL,COLD
from random import Random
def kiosk():
    for i in range(4):
        q=kit('Kiosk'+str(i),72);m=q.m
        color=(WHITE,mat('d7d8cf',.29,.31),BLUE,TEAL)[i]
        bevel(m,0,0,.037,.698,.621,.074,.089,STEEL)
        bevel(m,0,.041,.542,.525,.487,.953,.065,color)
        m.beam((0,.049,.844),(0,.183,1.505),.544,.375,color)
        m.beam((0,-.153,.979),(0,-.051,1.431),.53,.107,DARK)
        q.sign(0,-.161,1.201,.462,.364,'购票' if i==3 else '自助值机' if i<2 else '登机服务','RAIL TICKETS' if i==3 else 'SELF CHECK-IN' if i<2 else 'BOARDING PASS',style='kiosk',tilt=12.8,idx=i,power=1.6)
        m.box(0,-.205,.915,.545,.261,.074,DARK)
        m.box(-.09,-.26,.962,.212,.122,.016,SKY)
        m.box(.144,-.34,.929,.137,.015,.019,GREEN)
        m.box(0,-.213,.67,.331,.028,.115,GRAPH)
        m.box(0,-.242,.688,.28,.106,.032,DARK)
        m.box(0,-.223,.592,.36,.145,.018,STEEL)
        m.box(0,.22,1.52,.431,.076,.113,GRAPH)
        m.pole(0,0,1.423,.052,.039,RUBBER,10)
        m.box(0,.163,1.483,.36,.019,.02,mat('69ffa5',.44,0,2.3))
        q.sign(0,-.21,.344,.391,.123,'浦东机场   PVG','',style='single',px=59,bg=INK)
        q.block(0,.025,.647,.68)
def computer(q,x,y,z,s=1.,a=0,agent=True):
    f=Frame(x,y,z,a);m=q.m
    f.box(m,0,0,.014*s,.247*s,.171*s,.028*s,DARK)
    f.box(m,0,.03*s,.172*s,.047*s,.052*s,.332*s,GRAPH)
    f.box(m,0,0,.334*s,.454*s,.057*s,.28*s,DARK)
    f.box(m,0,-.031*s,.334*s,.419*s,.012*s,.249*s,mat('186998',.42,.2,.71))
    if agent:
        f.sign(q,0,-.039*s,.335*s,.412*s,.243*s,'航班查询','FLIGHT INFORMATION',style='counter',px=80)
    f.box(m,-.048*s,-.171*s,.016*s,.365*s,.133*s,.032*s,DARK)
    for i in range(4):f.box(m,-.049*s,(-.214+i*.025)*s,.032*s,.322*s,.018*s,.009*s,GRAPH)
    f.box(m,.193*s,-.161*s,.022*s,.068*s,.091*s,.044*s,DARK)
def checkin():
    for j in range(4):
        q=kit('Check'+str(j),123)
        m=q.m
        acc=[BLUE,SKY,mat('7e202b',.38,.17),TEAL][j]
        m.box(-.443,.026,.051,1.155,1.436,.10,BASE)
        bevel(m,-.443,.012,.56,1.157,1.432,.922,.069,IVORY,base=False)
        m.box(-.445,-.705,.486,1.142,.031,.602,acc)
        m.box(-.445,-.734,.193,1.131,.013,.042,BRASS)
        m.box(-.442,-.728,.973,1.106,.107,.171,STEEL)
        bevel(m,-.444,0,1.073,1.19,1.55,.107,.059,PAPER,base=True)
        m.box(-.442,-.638,1.169,1.153,.244,.091,GRAPH)
        m.box(-.446,-.735,1.174,1.12,.055,.027,mat('b8dcff',.27,0,1.1))
        # Weighing platform with grooved belt, guide rails, scales and bag tag printer.
        m.box(.589,.144,.114,.84,2.12,.189,STEEL)
        m.box(.59,.145,.208,.788,2.055,.029,RUBBER)
        for k in range(14):m.box(.58,-.824+k*.14,.226,.76,.014,.008,GRAPH)
        for u in (.181,.998):
            m.box(u,.176,.246,.052,2.189,.209,STEEL)
            m.box(u,-.871,.258,.063,.132,.099,RED if u<.5 else GREEN)
        m.box(.583,-.931,.133,.615,.028,.116,DARK)
        m.box(.572,-.953,.139,.423,.023,.028,GREEN)
        m.box(-.42,1.1,.474,.795,.42,.825,STEEL)
        computer(q,-.614,.31,1.133,.903,180.,False)
        m.box(-.089,-.212,1.168,.323,.331,.087,DARK)
        m.box(-.089,-.221,1.212,.225,.123,.012,SKY)
        m.box(-.2,.224,1.284,.06,.06,.333,STEEL)
        m.box(-.2,.216,1.463,.381,.086,.235,GRAPH)
        q.sign(-.2,.167,1.46,.34,.19,'0.0 kg','',style='single',bg='#081b23',fg='#71ffc7',px=49)
        m.box(-.425,.0,2.707,1.541,.166,.886,DARK)
        m.box(-.425,.001,3.269,.063,.063,.297,BASE)
        q.sign(-.425,-.088,2.708,1.475,.822,['经济舱','自助托运','优先服务','行李托运'][j],
               ['ECONOMY CLASS','SELF BAG DROP','PRIORITY','BAG DROP'][j],style='counter',bg=['#113983','#036fbb','#812129','#17665b'][j],idx=j,power=1.39,px=153)
        q.sign(-.446,-.727,.497,1.03,.345,'上海浦东','SHANGHAI PUDONG',style='nav',ico='air',bg=INK,px=84,power=.77)
        if j==1:
            for i in (-1,1):m.box(.58+i*.388,.085,1.023,.061,.83,1.708,IVORY)
            m.box(.58,.085,1.873,.845,.83,.071,WHITE)
            m.box(.58,-.331,1.862,.788,.018,.043,GREEN)
        q.block(0,.132,2.074,2.202)
    for code,label in [('GatePod','登机服务   Boarding'),('SalesPod','收银台   Cashier'),('TransferPod','中转服务   Transfer'),('ArrivalPod','入境   Immigration'),('ServicePod','')]:
        q=kit(code,109);m=q.m
        for i in [-1,1]:
            x=i*.727
            m.box(x,0,.11,1.41,.873,.207,GRAPH)
            bevel(m,x,0,.587,1.428,.936,.84,.079,MIST)
            m.box(x,-.48,.621,1.288,.061,.5,mat('e6e6de',.29,.17))
            m.box(x,-.514,.869,1.288,.036,.026,SKY)
            m.box(x,-.22,1.036,1.434,.619,.089,GRAPH)
            m.box(x,-.225,1.09,1.43,.615,.038,IVORY)
            computer(q,x,.155,1.106,.93,180.,False)
            m.box(x+.21,-.266,1.19,.232,.254,.148,DARK)
            m.box(x+.21,-.266,1.27,.156,.194,.014,mat('3de8dc',.35,.2,1.7))
        if label:q.sign(0,-.522,.58,1.96,.343,label,'',style='single',px=84)
        q.block(0,.0,2.92,1.072)
    for k in (0,1):
        q=kit('EGate'+str(k),89);m=q.m
        bevel(m,0,0,.098,.324,1.72,.19,.143,BASE)
        bevel(m,0,0,.547,.351,1.742,.799,.169,STEEL)
        bevel(m,0,0,.962,.36,1.77,.092,.166,DARK)
        q.use('lamp').box(0,-.878,.87,.132,.035,.045,mat('40ffb2',.33,0,1.79) if k==0 else RED)
        m.box(0,-.539,1.028,.213,.25,.055,mat('238e91',.27,.21,.88))
        m.pole(0,.185,1.,.44,.034,BASE,12)
        bevel(m,0,.17,1.506,.272,.083,.389,.038,DARK)
        q.sign(0,.119,1.513,.236,.305,'请通行' if k==0 else '请稍候','PASS' if k==0 else 'WAIT',style='pair',bg='#006052' if k==0 else '#8c2938',px=96)
        q.block(0,0,.357,1.783,r=.12)
def station():
    for i in range(4):
        q=kit('Info'+str(i),139)
        m=q.m
        tone=[BLUE,SKY,TEAL,NAVY][i]
        # Convex concierge desk, with individual stations and a lower accessible return.
        for j in range(30):
            a=-2.79+2.436*j/30;b=-2.79+2.436*(j+1)/30
            p=(cos(a)*3.58,sin(a)*2.118+1.28);r=(cos(b)*3.58,sin(b)*2.118+1.28)
            for h,t,w,c in [(.081,.158,.797,BASE),(.568,.824,.749,IVORY),(.866,.041,.794,BRASS),(1.018,.107,.828,PAPER)]:
                m.beam(join(p,h),join(r,h),w,t,c)
        for x in (-1.91,-.65,.65,1.91):
            computer(q,x,-.616+.088*x*x,1.075,.85,180.,False)
        q.sign(0,-1.246,.595,2.,.369,['旅客服务中心','问讯处','综合服务','中转服务'][i],
               ['Passenger Service Center','Information','International Services','Transfer Service'][i],bg=INK,power=1.12,px=95)
        for u in (-3.,3.):
            m.pole(u,1.04,0.,3.027,.087,STEEL,12)
            m.box(u,1.04,3.291,.864,.835,.864,tone)
            for ang in (0,90,180,270):
                p=Frame(u,1.04,3.291,ang)
                p.sign(q,0,-.422,0,.773,.757,'?','',style='single',bg=INK,hi=YEL,power=1.57)
        q.block(0,.26,7.28,3.001,r=.83)
    for asset,j,column in [('Totem0',0,0),('Totem1',1,0),('Totem2',2,2),('Totem3',3,3)]+[
          ('Fids'+str(k)+str(t),k,t) for t in range(1,4) for k in [0,1]]:
        q=kit(asset,124);m=q.m
        bevel(m,0,0,.054,1.246,.653,.107,.126,STEEL)
        bevel(m,0,0,1.444,1.105,.388,2.779,.084,MIST)
        m.box(0,0,1.761,1.07,.416,1.94,GRAPH)
        for side in (-1,1):
            a=0 if side<0 else 180
            q.sign(0,side*.215,1.789,.947,1.739,['航班出发','航班到达','楼层索引','遇见上海'][j],
                ['Departures','Arrivals','TERMINAL GUIDE','CITY OF SHANGHAI'][j],a,style=['flight','arrive','map','poster'][j],power=1.47,idx=column,px=728)
        m.box(0,0,2.837,.983,.364,.052,LED)
        q.block(0,0,1.171,.465)
    q=kit('Drinking',84);m=q.m
    m.box(0,0,.432,1.442,.59,.861,MIST)
    m.box(0,.227,1.24,1.42,.18,.82,GRAPH)
    m.box(0,0,1.593,1.422,.57,.331,STEEL)
    for u in (-.426,0,.426):
        m.box(u,-.29,1.597,.315,.028,.175,DARK)
        m.box(u,-.31,1.623,.161,.015,.036,mat('6ef6ff',.39,.2,1.79))
        m.pole(u,-.123,1.36,.129,.032,CHROME,10)
        for j in range(5):m.box(u-.084+j*.042,-.068,.88,.014,.27,.022,GRAPH)
    for u in (-.63,.63):m.box(u,-.005,.45,.096,.64,.888,GRAPH)
    q.block(0,0,1.463,.7)
    q=kit('ATM',88);m=q.m
    m.box(0,0,.96,1.051,.731,1.922,WHITE)
    m.box(0,-.341,1.208,1.006,.154,.992,BLUE)
    q.sign(0,-.427,1.37,.653,.481,'自助银行','ATM',style='kiosk',bg=INK,px=98)
    m.box(0,-.446,.946,.711,.266,.054,GRAPH)
    m.box(0,-.593,.938,.411,.032,.021,GREEN)
    q.sign(0,-.371,1.813,.981,.186,'ATM  自助银行',style='single',bg=INK)
    q.block(0,-.079,1.082,.909)
def baggage():
    q=kit('BeltScreen',105)
    m=q.m
    m.box(0,0,1.844,1.83,.524,3.69,GRAPH)
    for a in [0,180]:
        p=Frame(0,0,0,a)
        p.sign(q,0,-.268,1.942,1.648,1.266,'航班到达','Arrivals',style='arrive',idx=2,px=261)
        p.sign(q,0,-.268,.911,1.648,.579,'请核对行李牌','Check your baggage tag',ico='bag',px=94)
    q.block(0,0,1.9,.62)
def make():
    kiosk();checkin();station();baggage()
def ribbon(d,p,q,idx=0,poles=True):
    a,b=vec(p),vec(q)
    k=max(1,ceil(np.linalg.norm(b-a)/2.74))
    if poles:
        for v in np.linspace(a,b,k+1):d.add('Stanchion',*v,collide=False)
    angle=degrees(atan2((b-a)[1],(b-a)[0]))
    for j in range(k):
        t=(j+.5)/k
        d.add('Ribbon'+str(idx),*(a*(1-t)+b*t),a=angle,scale=(np.linalg.norm(b-a)/k,1,1),collide=False)
    d.block(LineString([a,b]).buffer(.081,cap_style=2),'queue',True)
def hanging(d,x,y,h,w,t,cn,en='',a=0,top=None,back=None,bg=INK,ico='',arrow='',hi=YEL,style='nav',fg=WHITE0,px=0,power=1.37):
    m=d.use('m','Signs')
    f=d.frame(x,y,a)
    if d.soffits and (top is None or top>0):
        g=f.shape(0,0,w+.15,.31)
        limit=d.limit(g,100.)
        top=min(limit,d.clear if top is None else top)
        t=min(t,max(.28,limit-2.186))
        h=min(h,limit-.5*t-.062)
    f.box(m,0,0,h,w+.058,.181,t+.065,NAVY)
    f.box(m,0,-.016,h+t*.5+.034,w+.071,.19,.026,STEEL)
    if top is None:top=d.clear
    if top>h+t*.5:
        for off in (-1,1):
            u=.348*w*off;l=top-h-t*.5
            f.pole(m,u,0,h+t*.5,l,.024,STEEL,7)
    f.sign(d,0,-.094,h,w,t,cn,en,bg=bg,style=style,ico=ico,arrow=arrow,hi=hi,fg=fg,px=px,power=power)
    if back:
        txt,english,ico2,ar2=back if type(back)==tuple else (cn,en,ico,arrow)
        f.sign(d,0,.094,h,w,t,txt,english,180,bg=bg,style=style,ico=ico2,arrow=ar2,hi=hi,fg=fg,px=px,power=power)
    return f
def flights(d,x,y,z,a,t=0,w=5.92,h=2.87,ceiling=None,arrival=False,posts=False):
    # Select the simulated terminal bank to match the hall.
    t=2*int(x>115.)+int(t%2 if d.city not in ("S1","S2") else (d.id.endswith("3") or (d.id.endswith("1") and t%2)))
    f=d.frame(x,y,a);m=d.use('m','Signs')
    if z-h/2-.118<2.075:d.block(f.shape(0,0,w+.28,.446),'FIDS clearance',True)
    f.box(m,0,0,z,w+.21,.389,h+.22,DARK)
    f.sign(d,0,-.207,z,w,h,'航班到达' if arrival else '航班出发','ARRIVALS' if arrival else 'DEPARTURES',style='arrive' if arrival else 'flight',idx=t,px=515,power=1.27)
    for j in (-1,1):
        u=j*w*.382
        if posts:
            f.pole(m,u,0,0,z,.112,STEEL,16)
            d.block(f.shape(u,0,.239,.239),'FIDS')
        else:
            high=(ceiling or d.clear)
            f.pole(m,u,0,z,max(.01,high-z),.053,STEEL,9)
    return f
def poster(d,x,y,z,w,h,a=0,idx=0,feet=False):
    f=d.frame(x,y,a);m=d.use('m','Signs')
    if z-h/2-.053<2.075:d.block(f.shape(0,0,w+.112,.163),'Wall display',True)
    f.box(m,0,0,z,w+.083,.128,h+.087,GRAPH)
    f.sign(d,0,-.07,z,w,h,['遇见上海','海上日出','江南印象','浦江夜色','漫游申城'][idx%5],
           ['EXPLORE SHANGHAI','FIRST LIGHT','JIANGNAN','RIVER LIGHTS','SHANGHAI WALKS'][idx%5],style='poster',idx=idx%5,power=1.373)
    if feet:
        for u in (-.31*w,.31*w):
            f.pole(m,u,0,0,z,.051,STEEL,9)
        d.block(f.shape(0,0,w,.21),'poster')
def mounted(d,x,y,h,w,t,cn,en='',a=0,**opt):
    return hanging(d,x,y,h,w,t,cn,en,a,top=-1.,**opt)

