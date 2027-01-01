"""Large-span linings, curtain walls, service ceilings and tactile paths."""
from inside.core import *
from inside.counters import poster,hanging
from inside.mobility import sealed
SOFTSKY=mat('c0e4ff',.21,.012,2.08)
WARM=mat('ffe8c2',.38,.1,3.643)
COOLWHITE=mat('effaff',.28,.1,3.97)
CARPET=[mat(col,.82,.03) for col in ['244474','2a5489','64513c','766654','455061','4e686c','3c4e67','537686','638980','653343','bf9863','627890']]
def column(d,x,y,h=None,r=.557,c=IVORY,check=True):
    h=h or d.clear+.14
    f=d.frame(x,y);m=d.use('m','Framework')
    f.pole(m,0,0,0,h,r,c,20)
    for z,l,r2,co in [(0,.22,.051,BASE),(.207,.21,.031,STEEL),(.431,.026,.024,CHROME),(h-.159,.158,.098,MIST)]:
        f.pole(m,0,0,z,l,r+r2,co,20)
    d.block(Point(x,y).buffer(r+.05,quad_segs=4),'column',check=check)
    return f
def banded(d,g,h=1.39,c=SKY):
    m=d.use('m','Wall')
    for row in lines(g.boundary):
        path=np.asarray(row.coords)
        pathbeam(m,path,d.z+h,.091,.106,c)
        pathbeam(m,path,d.z+h-.099,.088,.028,MIST)
def tactile(d,p,q,w=.325):
    if np.linalg.norm(vec(p)-q)<.08:return
    f=d.frame(*p,-bearing(vec(q)-p))
    dist=np.linalg.norm(vec(q)-p)
    m=d.use('line','Tactile')
    pts=[f.pt(u,v,.009) for u,v in [(-w/2,0),(w/2,0),(w/2,dist),(-w/2,dist)]]
    m.explicit(pts,[(0.,0.,1.)]*4,[(-w/2,0),(w/2,0),(w/2,dist),(-w/2,dist)],mat('cca653',.574,.14),[(0,1,2),(0,2,3)])
    for t in [0,dist]:f.rect(m,0,t,.012,.515,.515,mat('dfb951',.61))
def carpet(d,g,n=0,edge=True,at=.014):
    if g.is_empty:return
    patch(d.use('carpet','Lounge'),g,d.z+at,CARPET[n],36)
    if edge:
        m=d.use('m','Lounge')
        for p in polys(g):
            pts=np.array(p.exterior.coords)
            m.polyline(pts,d.z+at+.003,.046,BRASS if n in (2,3,10) else MIST)
def rim(d,p,q,h=None,space=2.84,w=.085,tint=STEEL,glass=True,base=.34,z=0.,div=True):
    m=d.use('m','Framework');p=vec(p);q=vec(q);h=h or d.clear
    start=d.z+z
    if glass:wallface(d.use('glass','Framework'),p,q,start,h,GLAZE)
    if base:m.beam(join(p,start+base*.5),join(q,start+base*.5),.154,base,BASE)
    for n,t in ([(1.09,.038),(1.18,.091),(2.87,.09),(h-.076,.14)] if div else [(h-.076,.14)]):
        if n<h:m.beam(join(p,start+n),join(q,start+n),w*1.31,t,tint)
    for pos in np.linspace(p,q,1+ceil(np.linalg.norm(p-q)/space)):
        m.box(*pos,start+h*.5,w,w,h,tint)
    if not z:d.block(LineString([p,q]).buffer(w),'window',True)
def cuts(g,intervals,x=False):
    for lo,hi in intervals:g=g.difference(box(lo,-5000,hi,5000) if x else box(-5000,lo,5000,hi))
    return g
def partitions(d,x,y0,y1,openings,h=None,width=.241,tone=IVORY,kind='panel',axis=1,glaze=False,detail=False):
    line=LineString([(x,y0),(x,y1)]) if axis==1 else LineString([(y0,x),(y1,x)])
    part=cuts(line,openings,axis==0)
    for path in lines(part):
        p,q=vec(path.coords[0]),vec(path.coords[-1]);dist=np.linalg.norm(p-q)
        if dist<.02:continue
        if glaze:rim(d,p,q,h)
        else:d.barrier(p,q,h,width,tone,kind)
        if detail and dist>3.:
            a=0 if axis==0 else -90
            for t in np.arange(6.7,dist-4.6,15.17):
                u=p+(q-p)*t/dist
                for side in [-1,1]:
                    f=d.frame(*u,a if side<0 else a+180).shift(0,-width*.5-.077)
                    if int(t/15)%4!=0:poster(d,*f.p,1.906,4.681,2.201,f.a,(int(t*.1)+side)%5)
                    else:sealed(d,f,2.47)
def outside(d,region,h=None,tone=IVORY,skip=None,glass=False,thin=.196):
    border=region.boundary
    if skip is not None:border=border.difference(skip)
    for c in lines(border):
        for p,q in zip(c.coords,list(c.coords)[1:]):
            if np.linalg.norm(np.subtract(p,q))<.025:continue
            if glass:rim(d,p,q,h)
            else:d.barrier(p,q,h,thin,tone)
def mesh_surface(m,xs,ys,top,col,up=False):
    path=np.array([[(x,y,top(x,y)) for x in xs] for y in ys])
    for j in range(len(ys)-1):
        for i in range(len(xs)-1):
            p,q,r,s=path[j,i],path[j,i+1],path[j+1,i+1],path[j+1,i]
            if up:m.quad(p,q,r,s,col)
            else:m.quad(s,r,q,p,col)
def civic(d,g,h=None,steps=(7.57,7.62),holes=None,warm=False,panels=True,columns=None,align=(0,0),lampstyle='rail',intensity=1.):
    # Public ceiling with actual openings above lift and escalator routes.
    h=h or d.clear;z=d.z+h
    roof=g.difference(merged(holes)) if holes else g
    if roof.area<1.:return
    x0,y0,x1,y1=roof.bounds
    m=d.use('m','Framework');l=d.use('lamp','Ceiling')
    if panels:
        soffit=d.use('panel','Shell')
        patch(soffit,roof,z,IVORY if not warm else mat('e8ddcc',.45,.09),42,True)
        soffit.sides(roof,z,z+.121,STEEL)
    light=WARM if warm else COOLWHITE
    d0,d1=steps
    if columns:
        a,b=columns
        for x in np.arange(x0+a*.5,x1-1.,a):
            for y in np.arange(y0+b*.5,y1-1.,b):
                p=Point(x,y).buffer(1.12)
                if roof.contains(p) and d.can(p,1.06):column(d,x,y,h)
    ox,oy=align
    xwidth=x1-x0;ywidth=y1-y0
    countX=max(1,round(xwidth/d0))
    countY=max(1,round(ywidth/d1))
    d0=xwidth/countX;d1=ywidth/countY
    sh.prepare(roof)
    for k in range(countX):
        x=x0+(k+.5)*d0+ox
        for j in range(countY):
            y=y0+(j+.5)*d1+oy
            ll=min(4.841,d1*.761)
            if not roof.contains(box(x-.703,y-ll*.5,x+.703,y+ll*.5)):continue
            if lampstyle=='rail':
                m.box(x,y,z-.051,.465,ll+.073,.117,BASE)
                l.box(x,y,z-.125,.199,ll-.06,.033,light)
                if k%2==0 and j%2==1:
                    m.box(x+.55,y,z-.029,.317,.96,.061,GRAPH)
                    for n in range(5):m.box(x+.409+.068*n,y,z-.072,.034,.928,.055,STEEL)
            elif lampstyle=='disk':
                for a in (-1,1):
                    for b in (-1,1):
                        m.pole(x+a*d0*.241,y+b*d1*.25,z-.069,.092,.214,BASE,9)
                        l.pole(x+a*d0*.241,y+b*d1*.25,z-.086,.026,.172,light,9)
            else:
                m.box(x,y,z-.102,1.32,2.524,.223,BASE)
                for xx in (-.303,.303):
                    l.box(x+xx,y,z-.217,.553,2.394,.027,light)
            d.spot(x,y,h-.237,max(7.177,min(14.,h*1.989)),intensity,'ffeed8' if warm else 'fffafa')
def t1top(x,y=0):
    if x<-200.2:
        t=(x+252.)/51.8
        return 24.3+7.*4*t*(1-t)-1.1*t
    if x<-191.8:return 23.9
    t=(x+191.8)/88.8
    return 25.1+10.4*4*t*(1-t)+1.4*t
def t2top(x,y):
    t=(x-305.)/211.
    return 23.6+10.8*4*t*(1-t)+3.65*(.5-.5*cos((y-1207.)*tau/46.))*(1-.45*t)+1.54*t
def hall_crown(d):
    west=d.id=='T13';glass=d.use('sky','Vault');m=d.use('m','Vault')
    lamp=d.use('lamp','Vault');panel=d.use('panel','Vault');wood=d.use('wood','Vault')
    if west:
        c=mat('244670',.329,.405)
        for x0,x1,ct,span in [(-231.,-200.2,7,1),(-191.8,-103.,20,2)]:
            yvals=np.linspace(1207.7,1620.3,47)
            xs=np.linspace(x0,x1,ct+1)
            surf=lambda x,y:t1top(x,y)-1.259
            mesh_surface(panel,xs,yvals,surf,c)
            # The square rooflights and hanging white stays are a principal feature of T1.
            for i,y in enumerate(yvals[:-1]):
                for j,x in enumerate(xs[:-1]):
                    v=xs[j+1];dx=v-x
                    if i%2==0:
                        m.tube((x,y,surf(x,y)-.28),(v,y,surf(v,y)-.28),.179,WHITE,9)
                    if (i+j)%2==0:continue
                    u=x+dx*.5;yc=y+4.41
                    top=surf(u,yc)
                    def pp(k,b,z):return (u+k,yc+b,top+((surf(v,yc)-surf(x,yc))/dx)*k+z)
                    # Square reveal, glowing centre and a tapered suspension rod.
                    for wid,col,part,off in [(1.362,WHITE,m,-.106),(1.133,BASE,m,-.167),(.968,SOFTSKY,glass,-.192)]:
                        part.quad(*[pp(a*wid,b*wid,off) for a,b in [(-1,1),(1,1),(1,-1),(-1,-1)]],col)
                    depth=2.161+1.677*(1.-abs(2*j/ct-1.))
                    tip=pp(.15,0,-depth)
                    m.tube(pp(0,0,-.092),tip,.131,WHITE,9,.073)
                    m.pole(tip[0],tip[1],tip[2]-.146,.209,.151,STEEL,9)
                    lamp.pole(tip[0],tip[1],tip[2]-.165,.041,.135,COOLWHITE,10)
                    for side in [-1,1]:
                        m.tube(pp(dx*.47*side,side*4.417,-.31),tip,.021,MIST,5,caps=False)
                    if j<ct-2:m.tube(tip,(u+dx*2+.15,yc,surf(u+dx*2,yc)-2.161-1.677*(1.-abs(2*(j+2)/ct-1.))),.022,CHROME,5,caps=False)
        mesh_surface(glass,[-200.25,-191.75],np.linspace(1213,1615,40),lambda x,y:23.283,SOFTSKY)
        for y in np.linspace(1213,1615,76):m.beam((-200.3,y,23.153),(-191.69,y,23.153),.151,.26,WHITE)
        for x in [-200.,-197.5,-194.81,-192.]:
            m.beam((x,1213,23.11),(x,1615,23.11),.159,.39,WHITE)
        for i,y in enumerate(np.linspace(1224.,1604.,21)):
            f=column(d,-194.45,y,10.7,.578,MIST)
            for s in (-1,1):
                f.tube(m,(0,0,5.774),(s*5.91,.0,11.126),.226,WHITE,9,.16)
            if i%2:
                f.sign(d,.614,0,2.68,1.031,.511,'出发','Departures',90,ico='air')
    else:
        # Warm slatted lining following the surveyed wave, plus the paired lens rooflights.
        top=lambda x,y:t2top(x,y)-1.548
        xs=np.linspace(353.4,491.67,32)
        ys=np.linspace(1206.93,1621.07,154)
        mesh_surface(wood,xs,ys,top,mat('ca985e',.471,.076))
        for i in range(9):
            cy=1207.+46*i+22.95
            for offset in (-20.,-14.,-8.,0,8.,14.,20.):
                v=cy+offset
                for x,x2 in zip(xs,xs[1:]):
                    m.tube((x,v,top(x,v)-.311),(x2,v,top(x2,v)-.311),.174 if offset else .243,WHITE,8,caps=False)
            for a,b in [(326.,403.),(418.,494.)]:
                for j in range(25):
                    u=a+(b-a)*j/25.;v=a+(b-a)*(j+1)/25.
                    ra=max(.14,4.05*(1.-((u-(a+b)*.5)/((b-a)*.5))**2));rb=max(.14,4.05*(1.-((v-(a+b)*.5)/((b-a)*.5))**2))
                    if v<353.5:continue
                    u=max(u,353.5)
                    for k in [-1,1]:
                        glass.quad(*[(x,y,top(x,y)-.246) for x,y in [(u,cy+ra*(k+1)/2),(v,cy+rb*(k+1)/2),(v,cy+rb*(k-1)/2),(u,cy+ra*(k-1)/2)]],SOFTSKY)
                        m.tube((u,cy+ra*k,top(u,cy+ra*k)-.29),(v,cy+rb*k,top(v,cy+rb*k)-.29),.173,WHITE,8)
                    m.beam((u,cy-ra,top(u,cy-ra)-.325),(u,cy+ra,top(u,cy+ra)-.325),.116,.189,WHITE)
            for u in [363.,379.,410.,449.,474.3]:
                for v in [cy-17.,cy-5.76,cy+5.76,cy+17.]:
                    m.pole(u,v,top(u,v)-.382,.406,.337,BASE,14)
                    lamp.pole(u,v,top(u,v)-.401,.029,.29,LED,14)
        for x in [364.3,458.8]:
            for y in np.arange(1213.,1620.,23.):
                if x<400 and 1392<y<1401:y=1391.18
                f=column(d,x,y,4.748,.528,WHITE)
                for dy in [-8.86,8.86]:
                    end=x-4.82 if x<400 else x+5.214
                    m.tube(f.pt(0,0,4.152),(end,y+dy,top(end,y+dy)-.106),.441,WHITE,12,.161)
                    m.tube(f.pt(0,0,4.361),(x,y+dy*.54,top(x,y+dy*.54)-.427),.214,WHITE,10,.101)
                m.tube(f.pt(0,0,4.116),(x,y,top(x,y)),.284,WHITE,10,.136)
    # Rows of point light anchors. Only the closest ones are allocated by the runtime.
    for x in ([-111.,-121.,-139.,-159.,-180.,-194.,-206.,-221.] if west else [359.,372.,389.,417.,447.,466.,482.]):
        for y in np.arange(1219.,1615.,12.5):d.spot(x,y,7.64,16.,2.71,'f0f7ff' if west else 'ffe5c7')

