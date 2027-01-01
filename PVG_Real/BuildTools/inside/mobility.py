"""Vertical, horizontal and threshold circulation. Distances measured along local +v."""
from inside.core import *
from inside.board import INK,YEL
from inside.counters import hanging,mounted
def glassrail(d,p,q,h=1.11,put=True,foot=True):
    p,q=vec(p),vec(q);dist=np.linalg.norm(q-p)
    if dist<.03:return
    m=d.use('m','Rails')
    z=d.z
    wallface(d.use('glass','Rails'),p,q,z+.103,h-.136,GLAZE)
    if foot:m.beam(join(p,z+.072),join(q,z+.072),.117,.145,STEEL)
    m.tube(join(p,z+h),join(q,z+h),.045,CHROME,9)
    for u in np.linspace(p,q,max(2,1+ceil(dist/2.04))):
        m.pole(*u,z,h,.029,STEEL,7)
    if put:d.block(LineString([p,q]).buffer(.07),'balustrade',True)
def curvedrail(d,pts,h=1.13):
    for a,b in zip(pts,pts[1:]):glassrail(d,a,b,h,False)
    d.block(LineString(pts).buffer(.07),'balustrade',True)
def slide(d,f,w=4.38,h=3.13,head=''):
    m=d.use('m','Gates');g=d.use('slider','Gates')
    f.box(m,0,0,h,w+.046,.18,.192,STEEL)
    for side in [-1,1]:
        f.box(m,side*(w*.5+.042),0,h/2,.085,.182,h,STEEL)
        v=side*.031
        pts=[f.pt(side*x,v,z) for x,z in [(0,.031),(w*.498,.031),(w*.498,h-.077),(0,h-.077)]]
        val=(*pair(f.p),f.z+EYE,.1,f.z+1.365,0.)
        g.explicit(pts,[join(-f.f*side,0)]*4,[f.r*side]*4,val,[(0,1,2),(0,2,3)])
        if head:
            f.box(m,0,0,h+.297,w+.086,.196,.461,NAVY)
            f.sign(d,0,side*.102,h+.297,w,.437,head,a=0 if side<0 else 180,style='single',px=88)
    f.rect(m,0,0,.013,w,.236,BASE)
    f.box(m,0,-.132,h-.09,.31,.136,.085,GRAPH)
def sealed(d,f,w=3.12,h=2.62,text='非公共区域',eng='Staff only',style='m',tint0=STEEL):
    # No corridor or room is built behind these closed walls.
    m=d.use(style,'Wall')
    f.box(m,0,0,h*.5,w,.194,h,GRAPH)
    for sign in (-1,1):
        u=sign*w*.246
        f.box(m,u,-.102,h*.496,w*.481,.047,h-.131,tint0)
        f.box(m,u,-.136,.102,w*.48,.028,.166,BASE)
        f.pole(m,sign*.154,-.202,.907,.478,.021,CHROME,8)
        for z in (.926,1.37):f.box(m,sign*.154,-.159,z,.033,.095,.043,CHROME)
        if sign==1:f.sign(d,u,-.129,1.65,min(w*.41,1.12),.279,text,eng,bg='#40494d',power=.82,px=85)
    d.block(f.shape(0,-.047,w,.247),'Closed',True)
def lift(d,b,x,y,a,dest,back,eng,engback,w=5.65,l=4.62,d2=None,colors=(BLUE,STEEL),ident=''):
    # Local origin on the plane of the landing doors.
    def face(deck,f,name,en,up):
        hi=deck.clear+.01
        m=deck.use('m','Lift')
        deck.block(f.shape(0,l/2-.048,w,l+.125),'Lift',check=True)
        deck.reserve(f.shape(0,-1.875,w,3.52))
        f.box(deck.use('panel','Lift'),0,l*.5,hi*.5,w,l,hi,IVORY)
        for x0 in (-1.,1.):
            f.box(m,x0*(w*.5-.14),l*.5,hi*.49,.298,l+.08,hi*.98,colors[0])
            f.box(m,x0*(w*.5-.34),-.033,hi*.5,.031,.101,hi,BRASS)
        for i in [-1,1]:
            u=i*w*.215
            f.box(m,u,-.052,1.29,1.932,.198,2.586,BASE)
            for j in [-1,1]:
                f.box(m,u+j*.442,-.127,1.205,.863,.074,2.402,colors[1])
            f.box(m,u,-.166,2.693,.544,.087,.195,GRAPH)
            f.sign(deck,u,-.214,2.693,.499,.154,deck.title.split(' · ')[0].split(' ')[-1][:3],a=0,style='single',fg='#83ffee',bg='#161d23',px=60)
            f.rect(m,u,-.196,.014,1.85,.194,STEEL)
            f.rect(deck.use('line','Lift'),u,-.901,.012,1.905,.551,mat('cdb079',.55))
        f.box(m,0,-.079,1.152,.272,.09,.563,GRAPH)
        f.sign(deck,0,-.13,1.152,.23,.449,'','',ico='lift',bg='#243951',px=90)
        ht=min(3.229,hi-.42)
        f.box(m,0,-.084,ht,w-.68,.197,.684,BLUE)
        f.sign(deck,0,-.19,ht,w-.71,.66,name,en,ico='lift',arrow='up' if up else 'down')
        f.box(deck.use('lamp','Lift'),0,-.165,ht+.365,w-.68,.167,.026,COOL)
        deck.spot(*f.xy(0,-1.68),min(hi-.13,3.86),6.,.9)
        for side in (-1,1):
            g=f.shift(side*(w*.5+.024),l*.5,a=side*90)
            g.sign(deck,0,0,1.76,1.336,1.883,'电梯','LIFT',ico='lift',bg=INK,px=192)
    f=d.frame(x,y,a)
    g=b.frame(x,y,a) if d2 is None else b.frame(*d2)
    face(d,f,dest,eng,d.z<b.z);face(b,g,back,engback,d.z>b.z)
    link(d,f.xy(0,-1.45),b,g.xy(0,-1.45),dest,back,angle=-a,angle2=180-g.a,range=2.58,info=ident)
def escalator(lo,hi,x,y,a,upper,lower,eng,engback,run=None,sides=2,cut=True,rails=True,hanging_sign=True,lane=2.18,metro=None):
    assert hi.z>lo.z
    f=lo.frame(x,y,a);base=lo.z;rise=hi.z-base
    run=run or max(8.9,round(rise*1.965,1))
    lead=1.5;reach=run+2*lead;w=sides*lane;hspan=.5*w
    m=lo.use('m','Escalator');lamp=lo.use('lamp','Escalator');glass=lo.use('glass','Escalator')
    lo.block(f.shape(0,reach*.5,w+.05,reach),'escalator',check=True)
    lo.reserve(f.shape(0,-2.2,w+1.,4.4));hi.reserve(f.shape(0,reach+2.27,w+1.,4.54))
    over=f.shape(0,reach*.5-.23,w+.24,reach-.26)
    if metro:pass  # The enclosed flight is cut at each actual slab crossing by metro.shaft.
    elif cut:hi.cut(over)
    else:hi.block(over,'escalator',True)
    for j in range(sides):
        for k in (-1,1):
            u=lane*(j+.5)-hspan+k*(lane*.5-.195)
            hi.block(f.shape(u,reach-.173,.286,.441),'return rail',True)
    if rails:
        top0=.04
        for u in [-hspan-.133,hspan+.133]:
            glassrail(hi,f.xy(u,top0),f.xy(u,reach-.154))
        glassrail(hi,f.xy(-hspan-.133,top0),f.xy(hspan+.133,top0))
    for j in range(sides):
        u=lane*(.5+j)-hspan
        g=f.shift(u);going=j%2==0
        # folded brushed aluminium stringer, radiused rubber handrails
        g.line(m,(0,lead,-.454),(0,lead+run,rise-.454),lane-.057,.852,STEEL)
        for pos,h in [(lead*.5,0),(reach-lead*.5,rise)]:
            g.box(m,0,pos,h-.374,lane-.04,lead+.12,.776,STEEL)
            g.box(m,0,pos,h+.027,lane-.597,lead,.046,BASE)
            for k in range(5):g.box(m,0,pos+(k-2)*.285,h+.052,lane-.612,.017,.012,GRAPH)
            g.box(m,0,pos+(.66 if h==0 else -.66),h+.053,lane-.581,.082,.021,GOLD)
        n=round(rise/.157)
        tread=lo.use('m','APMStep'+metro+('U' if going else 'D')) if metro else m
        for k in range(n):
            ht=(k+1)*rise/n
            t=lead+run*(k+.5)/n
            g.box(tread,0,t,ht-.132,lane-.466,run/n+.006,.319,GRAPH,cap=BASE)
            g.rect(tread,0,t-run*.43/n,ht+.03,lane-.492,.038,GOLD)
            if metro:
                for e in [-1,1]:g.rect(tread,e*(lane*.5-.288),t,ht+.031,.038,run/n-.022,GOLD)
                for t0 in [-.061,.023,.085]:g.rect(tread,0,t+t0,ht+.030,lane-.622,.007,RUBBER)
        for side in (-1,1):
            b=side*(lane*.5-.195)
            # Side panels and lit baseboards follow the actual rise.
            for v,z,v2,z2 in [(.49,0,lead,.0),(lead,.0,reach-lead,rise),(reach-lead,rise,reach-.49,rise)]:
                g.line(m,(b,v,z-.077),(b,v2,z2-.077),.312,.672,MIST)
                g.line(lamp,(b-side*.159,v,z+.195),(b-side*.159,v2,z2+.195),.021,.038,COOL)
                glass.quad(g.pt(b,v,z+.21),g.pt(b,v2,z2+.21),g.pt(b,v2,z2+1.057),g.pt(b,v,z+1.057),GLAZE)
                g.tube(m,(b,v,z+1.047),(b,v2,z2+1.047),.047,STEEL)
                g.tube(m,(b,v,z+1.092),(b,v2,z2+1.092),.061,RUBBER)
            for high in (0,1):
                v=reach-.49 if high else .49
                z=rise*high
                path=[(b,v+(.403 if high else -.403)*sin(t),z+.688+.404*cos(t)) for t in np.linspace(0,pi,11)]
                for p,q in zip(path,path[1:]):g.tube(m,p,q,.061,RUBBER,8)
                g.box(m,b,v,z+.16,.342,.605,.344,BASE)
                g.box(lamp,b,v+(.308 if high else -.308),z+.207,.189,.036,.058,mat('47fabb',.45,0,1.44) if going!=high else mat('ff3626',.45,0,1.37))
        duration=round((reach+2.28)/1.72+.547,3) if metro else round(reach/1.97+1.,2)
        note=('APM'+metro) if metro else ''
        p=g.xy(0,-1.14);q=g.xy(0,reach+1.14)
        if going or sides==1:
            link(lo,p,hi,q,upper,lower,'stairs',duration,-a,range=1.78,reverse=sides==1,mid=[lead+1.12,run],info=note)
        else:link(hi,q,lo,p,lower,upper,'stairs',duration,180-a,range=1.78,reverse=False,mid=[lead+1.12,run],info=note)
    if hanging_sign:
        for deck,pos,txt,en,arr,ang in [(lo,-.62,upper,eng,'up',a),(hi,reach+.62,lower,engback,'down',a+180)]:
            reached=(lower,engback,'','') if deck is lo else (upper,eng,'','')
            hanging(deck,*f.xy(0,pos),min(3.249,deck.clear-.509),max(w,4.69),.812,txt,en,ang,arrow=arr,back=reached)
            deck.spot(*f.xy(0,pos),min(deck.clear-.25,3.8),7.1,1.1)
    return reach
def walkway(d,x,y,a,length,w=1.635,sides=2):
    # Two parallel, oppositely driven moving belts with physical side rails.
    f=d.frame(x,y,a)
    m=d.use('m','Walkway');g=d.use('glass','Walkway');lamp=d.use('lamp','Walkway')
    pitch=w+.345
    ext=sides*pitch*.5+.184
    if not d.can(f.shape(0,0,ext*2,length+3.044),.05):return False
    d.reserve(f.shape(0,0,ext*2+.28,length+3.56))
    for k in range(sides+1):
        u=(k-sides*.5)*pitch
        f.box(m,u,0,.131,.307,length,.248,STEEL)
        f.box(g,u,0,.642,.026,length-.858,.856,GLAZE)
        f.box(m,u,0,1.059,.073,length-.857,.06,STEEL)
        f.box(m,u,0,1.116,.119,length-.84,.084,RUBBER)
        for v in np.arange(-length*.5+1.,length*.5-.79,2.354):f.pole(m,u,v,.181,.876,.017,STEEL,6)
        for s in (-1,1):
            end=(length*.5-.417)*s
            path=[(u,end+s*.351*sin(t),.767+.35*cos(t)) for t in np.linspace(0,pi,10)]
            for p,q in zip(path,path[1:]):f.tube(m,p,q,.054,RUBBER,7)
            f.box(m,u,end,.238,.313,.542,.38,BASE)
            if k<sides:f.box(lamp,u+.118,end+s*.279,.296,.058,.035,.104,mat('3bf5b3' if (s>0)==(k%2==1) else 'ff474b',.35,0,1.68))
        d.block(f.shape(u,0,.318,length),'moving walkway',True)
    for j in range(sides):
        u=(j+.5-sides*.5)*pitch
        b=f.shift(u,a=180 if j%2 else 0)
        l=length/2
        pts=[b.pt(i,t,.061) for i,t in ((-w/2,-l),(w/2,-l),(w/2,l),(-w/2,l))]
        d.use('roll','Walkway').explicit(pts,[(0,0,1)]*4,[(0,0),(w,0),(w,length),(0,length)],BASE,[(0,1,2),(0,2,3)])
        for s in [-1,1]:
            b.rect(m,0,s*(l-.2),.066,w+.04,.442,MIST)
            b.rect(m,0,s*(l-.417),.068,w+.04,.052,GOLD)
            b.rect(m,s*(w/2-.065),0,.065,.044,length-.856,GOLD)
        TRACKS.append([d.id,*pair(b.xy(0,-l)),*pair(b.xy(0,l)),w,.781])
    return True

