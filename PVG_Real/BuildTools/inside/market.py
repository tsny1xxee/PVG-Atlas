"""Public, landside street grid, modelled within the two roof courts."""
from inside.core import *
from inside.arrivals import PASSAGES
from inside.structure import rim,civic,column,carpet
from inside.mobility import lift,sealed
from inside.people import auto_paths,guest,waiting,potted,trolleys
from inside.retail import service,shop,washroom
from inside.counters import hanging,mounted,poster
from random import Random
NAMES=('五洲南路','五洲中路','五洲北路')
EN=('Wuzhou South','Wuzhou Central','Wuzhou North')
STREETS=('美洲街','大洋洲街','欧洲街','非洲街','亚洲街')
LATIN=('America','Oceania','Europe','Africa','Asia')
AXES=(162.48,174.441,186.663,198.91,211.153)
PAINT=('#54418a','#16626b','#31638c','#855027','#953642')

def bus_lobby(d,base,j,y):
    s=1 if j==0 else -1
    a=0 if s>0 else 180
    key=('South','Central','North')[j]
    x=192.087
    f=base.frame(x,y+9.376*s,a)
    r=base.frame(x,y+4.107*s,a)
    q=d.frame(f.x,f.y,f.a)
    # Quiet stretch on the pedestrian island below the transverse bridge.
    g=r.shape(0,0,10.889,20.664)
    base.area=base.area.union(g.buffer(-.231,join_style=2))
    base.slabs=base.slabs.union(g)
    base.parts='Coach'
    for side in (-1,1):
        rim(base,r.xy(side*5.344,-10.246),r.xy(side*5.344,10.246),4.92,2.56,.091,STEEL,True,.394)
        base.barrier(r.xy(-5.436,side*10.239),r.xy(5.436,side*10.239),5.16,.196)
    lift(base,d,f.x,f.y,f.a,'2F   '+NAMES[j],'1F   机场巴士',EN[j],'Airport Bus',l=4.517,ident='Airport Bus')
    base.zone(g,'T2  机场巴士 · '+NAMES[j])
    base.mark('Coach'+key,'T2  机场巴士 · '+NAMES[j],*r.xy(.671,2.377),-a+168.,'transit',3.19)
    d.mark('BusLift'+key,'机场巴士电梯 · '+NAMES[j],*q.xy(-1.042,-6.762),-a+9.,'transfer',4.71)
    # Glazed waiting room ends at the boarding curb. Exterior traffic is not navigable.
    p=r.shift(0,-10.022,a=180)
    p.box(base.m,0,-.114,2.868,9.87,.23,2.92,BLUE)
    p.sign(base,0,-.236,3.522,9.818,1.367,'浦东机场   /   机场巴士','Pudong Airport     /     Airport Bus',ico='bus',px=144)
    p.sign(base,0,-.236,2.092,9.818,1.36,'机场四线    七线    八线    环一线    守航夜宵线','4       7       8       Airport Ring       Night Bus',px=177,bg='#0f496a')
    base.block(p.shape(0,-.12,9.88,.286),'Coach information')
    for u in [-1,1]:
        for v in [-5.725,-1.803,2.104]:
            b=r.shift(4.171*u,v,a=-u*90+180)
            base.at(b,'Bench0',fit=True)
        potted(base,r.xy(u*4.341,-8.627))
        potted(base,r.xy(u*4.149,6.646))
        base.add('Recycle1',*r.xy(u*3.046,-8.427),r.a+180,fit=True)
    for u in [-1,1]:guest(base,r,u*1.912,-5.164,rot=157.)
    hanging(base,*r.xy(0,1.533),3.662,5.94,.817,NAMES[j]+'  /  T2',EN[j]+'    Terminal 2',r.a,top=4.801,back=('机场巴士','Airport Bus','bus','up'),ico='lift',arrow='up')
    hanging(d,*q.xy(0,-2.074),4.194,5.937,.835,'机场巴士','Airport Bus',q.a,5.41,ico='lift',arrow='down',back=('五洲步道','Wuzhou Walk','air','up'))
    base.spot(*r.xy(0,-5.15),3.861,7.932,1.783)
    base.parts='Landside'
    # Passenger-side bus silhouette, fully outside the glass boundary.
    if j!=1:
        coach(base,201.76,r.y+(.8 if j else -1.7),j)
def coach(b,x,y,n):
    m=b.use('m','Coach');g=b.use('glass','Coach');l=b.use('lamp','Coach')
    f=b.frame(x,y,180 if n else 0)
    col=mat('295889' if not n else '166a7d',.32,.422)
    for z,h,w,a,c in [(.652,.653,2.427,11.87,col),(1.346,.761,2.488,11.94,WHITE),(2.316,1.264,2.455,11.903,GRAPH),(3.104,.349,2.426,11.93,col),
                    (3.278,.113,2.32,11.74,WHITE),(3.409,.194,1.873,4.1,MIST)]:
        bevel(m,x,y,b.z+z,w,a,h,.221,c,a=f.a)
    for side in (-1,1):
        p=f.shift(side*1.228,0,a=-90*side)
        p.box(m,0,.026,1.474,11.781,.054,.054,col)
        for j in range(8):
            u=(j-3.5)*1.411
            p.box(m,u,.028,2.333,1.365,.066,1.142,mat('182e39',.107,.648))
            p.box(g,u,.066,2.334,1.321,.014,1.112,GLAZE)
        p.sign(b,0,.058,1.171,4.171,.418,'机场巴士    AIRPORT BUS',a=180,style='single',bg='#f6f7f6',fg='#115182',px=104)
        for u in (-3.611,3.781):
            p.tube(m,(u,-.28,.474),(u,.082,.474),.474,RUBBER,24)
            p.tube(m,(u,.083,.474),(u,.126,.474),.272,STEEL,24)
            p.tube(m,(u,.127,.474),(u,.159,.474),.126,CHROME,16)
        for v in (-5.69,-2.982,-1.613,1.61,2.981,5.69):p.box(m,v,.023,.699,.026,.02,.504,BASE)
    for side in (-1,1):
        p=f.shift(0,side*5.955,a=180 if side==1 else 0)
        p.box(m,0,0,2.274,2.304,.062,1.294,mat('182535',.11,.57))
        p.box(g,0,-.055,2.221,2.205,.014,1.11,GLAZE)
        p.sign(b,0,-.05,2.817,1.989,.279,'机场巴士  AIRPORT BUS',style='single',bg='#1d2326',fg='#ffd455')
        for u in (-.871,.871):p.box(l,u,-.026,.916,.357,.081,.136,LED if side==1 else mat('f12a22',.2,.04,1.83))

def connect(d,base):
    """Fitted streets between the published Wuzhou crossings."""
    state=rng.getstate()
    d.parts='ShopsAndTransit';m=d.m;l=d.use('lamp')
    for j,y in enumerate(PASSAGES):
        bus_lobby(d,base,j,y)
        for s in (-1,1):
            if (j==0 and s<0) or (j==2 and s>0):continue
            for x in (183.,214.):
                p=d.frame(x,y+s*10.8,0. if s>0 else 180.)
                column(d,p.x,p.y,5.56,.832,MIST)
                p.pole(m,0,0,1.97,.83,.846,BLUE,20)
                for hj in (1.933,2.793):p.pole(l,0,0,hj,.034,.854,COOL,24)
                p.sign(d,0,-.857,2.451,.917,.441,'T2','',style='single')
        for x in [169.,205.287]:
            p=d.frame(x,y,90.)
            text='磁浮   /   地铁   /   T1'
            hanging(d,x,y,3.622,7.995,.856,text,'Maglev   Metro   Terminal 1',90,5.365,
                ico='metro',arrow='up',back=('2 号航站楼   T2','Terminal 2','air','up'))
        for i in (-1,1):
            a=0 if i==1 else 180
            if (i==1 and j==2) or (i==-1 and j==0):continue
            for k,(x,label) in enumerate(zip(AXES,STREETS)):
                p=d.frame(x,y+i*11.053,a)
                hanging(d,p.x,p.y,3.747,5.418,.902,label,LATIN[k]+' Street',p.a,5.344,bg=PAINT[k],arrow='up',back=(NAMES[j],EN[j],'air','up'))
                for side in (-1,1):
                    p.rect(m,side*2.597,.972,.047,.059,4.941,BRASS)
                    p.rect(m,side*2.713,.972,.047,.129,4.941,mat(PAINT[k],.381,.212))
    for region in range(2):
        low=PASSAGES[region]+9.01
        high=PASSAGES[region+1]-9.01
        area=box(159.027,low,214.66,high)
        for x in (159.089,214.564):
            d.barrier((x,low),(x,high),5.597,.165,MIST)
        civic(d,area,5.361,steps=(6.139,7.852),warm=True,lampstyle='rail')
        mid=(low+high)*.5
        for i,(x,name,en) in enumerate(zip(AXES,STREETS,LATIN)):
            d.zone(box(x-3.16,low,x+3.164,high),name+'   /   '+en+' Street')
            d.mark('Street'+str(i)+'SN'[region],name+' · '+('近五洲南路' if not region else '近五洲北路'),x+.37,low+3.17 if not region else high-4.29,0. if not region else 180.,'transit',2.795,0,84)
            for e in (-1,1):
                xx=x+2.575*e
                q=d.frame(xx,mid)
                q.box(m,0,0,5.091,.224,high-low,.312,BRASS)
                q.box(l,0,0,4.918,.136,high-low,.044,LED)
                q.rect(m,0,0,.019,.092,high-low,mat(PAINT[i],.35,.142))
                q.rect(m,-.226*e,0,.023,.045,high-low,BRASS)
            for off in [-28.881,26.81]:
                hanging(d,x,mid+off,3.711,4.726,.837,NAMES[region+1],EN[region+1],0,top=5.231,back=(NAMES[region],EN[region],'air','up'),bg=PAINT[i],arrow='up')
            for y in np.arange(low+9.1,high-5.,11.07):d.spot(x,y,4.367,9.12,1.281,'fff1de')
        # Four narrow retail islands leave five continuous streets and three cross-aisles.
        for i,(x0,x1) in enumerate(zip(AXES,AXES[1:])):
            x=(x0+x1)*.5
            for j in range(6):
                y=low+14.518+j*((high-low-29.2)/5)
                s=1 if (i+j+region)%2 else -1
                p=d.frame(x,y,90*s)
                # The rear elevation has an art/light box, a plinth and seating.
                q=p.shift(0,-3.181)
                kind=(3*i+j*5+region*7)%12
                if kind==7:kind=3
                built=False
                if i==3 and j==0 and not region:
                    built=service(d,*q.p,q.a,4,w=9.39,l=5.724,fit=True)
                elif i==3 and j==2 and not region:
                    built=washroom(d,*q.p,q.a,12.39,5.859,'nursery',True)
                elif i==0 and j==4 and region:
                    built=washroom(d,*q.p,q.a,12.113,5.83,'wc',True)
                elif i==1 and j==4 and not region:
                    built=service(d,*q.p,q.a,3,w=10.03,l=5.899,fit=True)
                elif i==2 and ((j==0 and region) or (j==5 and not region)):
                    built=shop(d,*q.p,q.a,13.781,6.36,3,fit=True)
                    if built:
                        q.sign(d,0,-.274,4.621,12.947,.746,'上海品牌广场','Shanghai Brands',bg='#7c2434',px=103)
                        q.box(m,0,-.166,4.636,13.047,.189,.857,mat('792133'))
                        d.mark('Brands'+str(region),'非洲街 · 上海品牌广场',*q.xy(2.472,-5.159),-p.a-21.,'shop',6.339)
                elif (i*3+j+region)%5==3:
                    built=waiting(d,x,y,p.a,2,3,2,.393,4,2.019,True)
                else:
                    built=shop(d,*q.p,q.a,13.511,6.36,kind,fit=True)
                if built and i+j!=0:
                    b=p.shift(0,3.477,a=180)
                    if not d.can(b.shape(0,-.583,9.08,.879),.017):continue
                    poster(d,*b.p,2.314,8.731,2.627,b.a,(j*2+i+region)%5)
                    b.box(m,0,.141,1.786,9.015,.188,3.573,BASE)
                    d.block(b.shape(0,.087,9.046,.338),'Street displays',True)
                    if j%2==0:
                        for off in (-3.967,3.967):potted(d,b.xy(off,-.939))
                        d.at(b,'Bench1',0,-.88,180,fit=True)
                for off in (-7.522,7.522):potted(d,p.xy(off,0))
                if j%3==2:d.at(p,'Recycle0',6.983,.931,fit=True)
                if j%3==1:d.at(p,'Totem2',-7.602,1.24,-90,fit=True)
            for j in range(5):
                y=low+14.518+(j+.5)*((high-low-29.2)/5)
                d.add('Drinking' if j%2 else 'Ficus2',x,y,90.,fit=True,gap=.907)
        for i,x in enumerate(AXES):
            for side in (-1,1):
                sx=x+side*.72
                auto_paths(d,(sx,low+1.17),(sx,high-1.14),32.28)
            for k,cy in enumerate(np.arange(low+3.21,high-5.2,21.083)):
                guest(d,d.frame(x-.979,cy+(i%2)*3.12,90 if k%2 else -90),rot=rng.uniform(-41,41))
        for x,angle in [(159.38,90),(214.284,-90)]:
            for i,v in enumerate(np.linspace(low+9.41,high-9.41,7)):
                f=d.frame(x,v,angle)
                if i==3:sealed(d,f,2.653,2.641,'非公共区域','Staff only')
                elif i%2:poster(d,*f.p,2.117,8.299,2.852,angle,(i+region)%5)
                else:
                    for off in (-1.,1.):d.at(f,'Bench2',off*1.92,-1.218,180,fit=True)
                    potted(d,f.xy(-4.73,-1.099))
    rng.setstate(state)
