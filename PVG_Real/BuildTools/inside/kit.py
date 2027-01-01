"""Passenger scale furniture. Each kit is a local mesh shared by the instance manager."""
from inside.core import *
from inside.board import INK,YEL,WHITE0
from fleet import records,primitives
from random import Random
BAG=['e68437','bc373b','223963','74a5b7','3f514d','afb2ac','b29683','534554']
CLOTH=['39465e','797363','d07943','8f3947','1c4646','4f798a','c9bdac','a7894b','c39c5b','404454','167775','665135']
FABRICS=[mat(col,.53,.095) for col in ('282e33','283e60','63747e','903546','aa7446','9c9989')]
def characters():
    from inside.studio import Dressed
    for k,count in (('Concierge',1),('Dispatch',2),('Reader',5),('Photographer',5),('PhoneGuest',5),('FlightCrew',2)):
        for j in range(count):
            q=kit(k+str(j),62)
            Dressed(k,j).render(q.use('people'))
            if j<2 and k!='FlightCrew':
                q.block(0,.018,.44,.319,r=.137)
                if k in ('Photographer','Concierge','Dispatch'):q.block(0,.171,.54,.186,r=.074)
                if k=='Reader':
                    q.block(.115,.157,.281,.121,r=.053)
                    q.block(-.206,.215,.205,.173,r=.066)
        if k in ('PhoneGuest','Reader','Photographer'):
            from inside.travellers import movers
            movers(k)
    for k in ('CabinSpinner','Weekender','TravelTrolley'):
        name='G05R2_'+k
        f=DATA/'Passenger'/(name+'.glb')
        records[name]=dict(file='../Passenger/'+name+'.glb',sha256=hashlib.sha256(f.read_bytes()).hexdigest())
        parts=list(primitives(name))
        for j in range(4 if k=='CabinSpinner' else 1):
            q=kit(k+str(j),63)
            for nm,p,n,uv,rgb,ix in parts:
                if k=='CabinSpinner' and rgb[0]>.05 and rgb[0]>rgb[1]*1.7:rgb=mat(BAG[j],.31,.19)
                q.m.explicit(p,n,uv,rgb,ix)
            if k=='TravelTrolley':q.block(0,.01,.51,.77)
            elif k=='CabinSpinner':q.block(0,0,.385,.25)
            else:q.block(0,0,.47,.29)
def pylon(q,x,y,z=0,col=STEEL):
    m=q.m
    m.pole(x,y,z,.032,.166,BASE,16,.165)
    m.pole(x,y,z+.032,.04,.162,col,16,.067,False)
    m.pole(x,y,z+.072,.816,.033,col,12,caps=False)
    m.pole(x,y,z+.81,.146,.046,DARK,12)
    m.pole(x,y,z+.955,.011,.043,STEEL,12)
def queue():
    b=kit('Stanchion',62);pylon(b,0,0)
    b.block(0,0,.205,.205,r=.1)
    for i,col in enumerate([SKY,RED,NAVY]):
        b=kit('Ribbon'+str(i),78)
        b.m.box(0,0,.876,1.,.009,.066,col)
        b.block(0,0,1.,.028)
    q=kit('Wheelchair',64)
    m=q.m
    for s in (-1,1):
        p=arcpts(0,.315,.30,0,360,25)
        for a,b in zip(p,p[1:]):m.tube((s*.324,*a),(s*.324,*b),.022,RUBBER,6,caps=False)
        for a in p[::2]:m.tube((s*.31,0,.315),(s*.324,*a),.005,STEEL,5,caps=False)
        m.tube((s*.248,-.15,.193),(s*.24,-.237,.943),.019,CHROME,10)
        m.tube((s*.24,-.237,.943),(s*.24,-.36,.963),.023,RUBBER,10)
        m.tube((s*.24,.123,.34),(s*.233,.36,.093),.017,CHROME,8)
        m.tube((s*.19,.313,.091),(s*.262,.313,.091),.087,RUBBER,11)
        m.box(s*.246,0,.686,.063,.451,.048,DARK);m.box(s*.245,0,.574,.026,.333,.2,BLUE)
    m.box(0,.105,.464,.49,.48,.065,BLUE)
    m.box(0,-.182,.693,.46,.063,.418,SKY)
    m.box(0,.485,.123,.454,.168,.022,DARK)
    q.block(0,.1,.77,.98)
def bagcases():
    for j,c in enumerate(BAG):
        q=kit('Case'+str(j),70);m=q.m
        col=mat(c,.315,.26)
        bevel(m,0,0,.153,.465,.645,.264,.055,col,base=True)
        for z in (.067,.16,.18,.254):
            bevel(m,0,0,z,.469,.65,.016,.057,RUBBER if z<.21 else tint(col,.88))
        for u in np.linspace(-.16,.16,7):
            m.box(u,0,.288,.018,.515,.015,tint(col,.73))
        m.box(0,.328,.179,.192,.03,.026,DARK)
        for u in (-.167,.167):
            m.tube((u-.024,-.33,.072),(u+.024,-.33,.072),.039,RUBBER,9)
        m.box(.109,.21,.303,.063,.202,.005,PAPER,radians(-15.))
        for i in range(6):m.box(.107+i*.006,.241,.307,.003,.064,.002,BASE)
        q.block(0,0,.47,.65)
def squircle(mesh,x,s,col):
    # A bent steel bucket with a continuous seat pan and separately upholstered padding.
    side=[(.32,.471),(.292,.481),(.142,.446),(-.039,.426),(-.108,.432),(-.166,.46),(-.197,.538),(-.229,.702),(-.30,.89),(-.306,.945)]
    pts=[(x+a*s,y,z) for y,z in side for a in (-.5,.5)]
    for i in range(len(side)-1):
        for side0 in (-1,1):
            u=x+side0*(s/2+.002)
            mesh.beam((u,*side[i]),(u,*side[i+1]),.027,.029,MIST)
        a,b=side[i];c,d=side[i+1]
        mesh.quad((x-s*.5,a,b),(x-s*.5,c,d),(x+s*.5,c,d),(x+s*.5,a,b),col)
        mesh.quad((x-s*.49,a,b-.025),(x+s*.49,a,b-.025),(x+s*.49,c,d-.025),(x-s*.49,c,d-.025),tint(col,.58))
    mesh.tube((x-.5*s,-.308,.937),(x+.5*s,-.308,.937),.018,col,8)
    mesh.tube((x-.5*s,.317,.463),(x+.5*s,.317,.463),.019,col,8)
def seats():
    for j,c in enumerate(FABRICS):
        q=kit('Bench'+str(j),133)
        m=q.m
        m.box(0,-.025,.338,2.94,.144,.12,STEEL)
        for u in [-.936,.936]:
            for v in [-1,1]:
                m.beam((u,-.025,.346),(u,v*.275,.057),.089,.105,CHROME)
                m.box(u,.274*v,.038,.132,.132,.047,RUBBER)
        for i in range(4):
            x=(i-1.5)*.611
            squircle(m,x,.54,c)
            m.box(x,-.033,.384,.393,.212,.064,GRAPH)
        for j0 in range(5):
            x=(j0-2)*.61
            m.tube((x,.14,.384),(x,.244,.644),.015,CHROME,7)
            m.tube((x,.244,.644),(x,-.217,.644),.018,MIST,8)
            m.tube((x,-.158,.644),(x,-.065,.347),.018,STEEL,7)
            m.box(x,.018,.659,.047,.399,.033,DARK)
        for u in (-1.48,1.48):
            m.box(u,.015,.422,.442,.59,.035,MIST,cap=IVORY)
            m.box(u,.131,.365,.338,.147,.095,GRAPH)
            for v in (-1,1):
                m.box(u+v*.084,.207,.365,.11,.012,.054,WHITE)
                for w in (-1,1):m.box(u+v*.084+w*.017,.214,.364,.011,.004,.022,DARK)
            m.box(u+.027,.23,.444,.108,.062,.005,STEEL)
        q.block(0,0,3.373,.634)
    for j in range(4):
        q=kit('Lounge'+str(j),92);m=q.m
        fabric=mat(['406c6e','516885','984b46','b7935f'][j],.76)
        for u in (-.408,.408):
            for v in (-.31,.31):m.pole(u,v,0,.155,.033,STEEL,9)
        bevel(m,0,0,.249,1.11,.875,.294,.111,fabric)
        bevel(m,0,.09,.395,.97,.692,.163,.103,tint(fabric,1.16))
        bevel(m,0,-.342,.66,1.093,.233,.648,.095,fabric)
        for u in (-.48,.48):bevel(m,u,.064,.51,.135,.74,.329,.058,fabric)
        m.beam((-.306,-.17,.455),(-.306,-.248,.81),.322,.133,mat('ccbf97',.89))
        q.block(0,0,1.11,.887,r=.109)
    q=kit('Table',82);m=q.m
    m.pole(0,0,.014,.042,.242,STEEL,24,.227)
    m.pole(0,0,.05,.666,.047,CHROME,15)
    m.pole(0,0,.702,.061,.473,WALNUT,36,.491);m.disc(0,0,.766,.479,OAK,36)
    m.pole(.078,.145,.77,.181,.042,WHITE,12,.06)
    m.pole(.078,.145,.941,.018,.069,RUBBER,12)
    q.block(0,0,.935,.935,r=.45)
    for i in (0,1):
        q=kit('Delta'+str(i),123);m=q.m
        tri=Polygon([(-2.22,-1.1),(2.16,-1.1),(.17,1.92)]).buffer(.55,quad_segs=9)
        m.extrude(tri.buffer(-.123),0,.09,BASE)
        m.extrude(tri,.085,.422,IVORY,WHITE)
        for j in range(3):
            a=120*j
            top=af.rotate(Polygon([(-1.83,-1.4),(1.83,-1.4),(.53,-.37),(-.53,-.37)]),a,origin=(0,0)).intersection(tri.buffer(-.196)).buffer(-.072).buffer(.088)
            m.extrude(top,.418,.457,[BLUE,SKY,NAVY,GOLD,BRASS,TEAL][j+i*3])
        q.blocks.append(tri.simplify(.04))
def nature():
    for j in range(4):
        q=kit('Ficus'+str(j),80);m=q.m;l=q.use('leaf')
        form(m,[(0,0,.02,.257,.257),(0,0,.062,.31,.31),(0,0,.60,.415,.415),(0,0,.69,.421,.421),(0,0,.72,.401,.401),(0,0,.72,.365,.365),(0,0,.65,.359,.359)],WHITE if j!=1 else STEEL,24)
        m.disc(0,0,.67,.371,mat('443827'),24)
        m.pole(0,0,.025,.103,.255,GRAPH,18)
        rand=Random(12+j)
        for ii in range(16 if j!=3 else 6):
            a=rand.uniform(0,2*pi)
            fac=rand.uniform(.4,1.)
            h=(2.15 if j!=3 else 1.)*rand.uniform(.49,1.15)
            p=np.array([cos(a)*.19*fac,sin(a)*.19*fac,.68])
            b=p.copy()+np.array([cos(a)*.412*fac,sin(a)*.412*fac,h])
            m.tube(p,b,.016,mat('796241'),6,.007,False)
            for k in range(10):
                phi=rand.uniform(0,tau)
                vv=np.array([cos(phi),sin(phi),rand.uniform(-.34,.9)])
                width=rand.uniform(.051,.106)
                t=np.array([-sin(phi),cos(phi),0])*width
                c=p*(1.-k/18-.394)+b*(k/18+.394)
                d=vv*rand.uniform(.20,.42)
                scol=mat(rand.choice(['3a6535','426431','658643','2f653a','53904e','527837','294a31','839e44']),.59)
                v=c+d*.42+np.array((0.,0.,.046))
                # Keep the crown narrower at head height. The high foliage can spread.
                def trim(point):
                    radius=.638+.34*np.clip((point[2]-2.03)/.91,0.,1.)
                    xy=point[:2]*min(1.,radius/max(.001,np.linalg.norm(point[:2])))
                    return np.r_[xy,point[2]]
                l.quad(c,trim(v-t),trim(c+d),trim(v),tint(scol,.84))
                l.quad(c,trim(v),trim(c+d),trim(v+t),scol)
        q.block(0,0,.788,.788,r=.388)
    for j in range(2):
        q=kit('Recycle'+str(j),76);m=q.m
        for i in (-1,1):
            x=i*.239
            bevel(m,x,0,.44,.462,.459,.88,.072,STEEL,base=True)
            bevel(m,x,0,.879,.465,.461,.093,.076,SKY if i<0 else GRAPH)
            m.disc(x,0,.927,.149,DARK,18,.109)
            q.sign(x,-.235,.53,.361,.175,'可回收物' if i<0 else '其他垃圾','Recyclable' if i<0 else 'Other waste',bg='#176da9' if i<0 else '#343937',px=71)
        q.block(0,0,.959,.478)
def create_kit():
    queue();seats();bagcases();nature();characters()

