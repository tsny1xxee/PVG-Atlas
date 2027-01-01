"""S1 and S2 public atria, project-specific colour, rounded concourses and skylights."""
from inside.core import *
from inside.structure import *
from inside.counters import hanging,poster,flights
from inside.mobility import escalator,lift,glassrail,curvedrail
from inside.people import *
from inside.retail import shop,island
from inside.board import INK,YEL
from crown import outline
from satellites import roof_elevation
Y=-451.2
def plan(s):
    x=-324.6 if s==1 else 605.3
    depth=sqrt(160.**2-90.**2)
    raw=[vec(x,Y-90.),vec(x+depth*s,Y),vec(x,Y+90.)]
    g=outline(*raw if s==1 else reversed(raw)).buffer(-8.05)
    return g,x,vec(x+46.967*s,Y)
def crownlight(d,s):
    g,x,c=plan(s)
    origin=vec(g.centroid.coords[0])
    roof_base=39. if s==1 else 36.05
    def roof(u,v):
        a=(u-x)*s
        b=v-Y
        r=((a-41.)/96.)**2+(b/94.)**2
        return roof_base-2.186-(4.63 if s==1 else 3.21)*r+.222*((a-41.)/74.)*(b/72.)
    def height(a,b):
        return roof(a,b)-.74*min(1.,(hypot(a-origin[0],b-Y)/61.)**3)
    # Thin concave three-pointed web between the blue or gold petal panels.
    pts=[]
    tips=[vec(x+s*10.97,Y-75.),vec(x+s*119.,Y),vec(x+s*10.97,Y+75.)]
    for i,t1 in enumerate(tips):
        t2=tips[(i+1)%3]
        p1=.895*origin+.123*t1-.018*t2;p2=.894*origin-.018*t1+.124*t2
        for k in np.linspace(0,1,71,endpoint=False):
            pts.append(t1*(1-k)**3+p1*3.*k*(1.-k)**2+p2*3.*k*k*(1.-k)+t2*k**3)
    white=Polygon(pts).buffer(2.1,quad_segs=8).intersection(g)
    color=mat('1156ab',.41,.203,.04) if s>0 else mat('e2a432',.42,.151,.073)
    glow=mat('fff4cb',.372,.12,5.636)
    m=d.use('m','Atrium');pan=d.use('panel','Vault')
    l=d.use('lamp','Atrium');light=d.use('sky','Vault')
    patch(pan,g,roof,color,4.7,True)
    patch(pan,white,lambda u,v:height(u,v)-.715,mat('fff4e2',.39,.116,.21),3.15,True)
    # Fins radiate down each cove and accent the raised longitudinal seams.
    for i in range(3,85):
        shrink=g.buffer(-i*.433,quad_segs=5)
        if shrink.is_empty:break
        line=shrink.boundary.difference(white.buffer(.07))
        for curve in lines(line):
            path=np.array(sh.segmentize(curve,2.17).coords)
            path3=[join(p,roof(*p)-.039) for p in path]
            for p,q in zip(path3,path3[1:]):
                if np.linalg.norm(np.subtract(p,q))>.01:m.beam(p,q,.023,.062,tint(color,.463))
    for line in lines(white.boundary):
        path=np.array(sh.segmentize(line,1.291).coords)
        for p,q in zip(path,path[1:]):
            if np.linalg.norm(q-p)<.003:continue
            u=height(*p);v=height(*q)
            m.quad(join(p,u-.684),join(q,v-.684),join(q,roof(*q)+.109),join(p,roof(*p)+.109),IVORY)
            l.tube(join(p,u-.753),join(q,v-.753),.194,glow,9,caps=False)
            m.tube(join(p,u-.869),join(q,v-.869),.064,WHITE,8,caps=False)
    for a in np.arange(g.bounds[0],g.bounds[2],2.716):
        for b in np.arange(g.bounds[1],g.bounds[3],2.617):
            if white.contains(Point(a,b)):
                v=height(a,b)
                m.pole(a,b,v-.853,.135,.197,MIST,12)
                l.pole(a,b,v-.898,.068,.178,LED,12)
    # Clerestory runs round the whole high lantern. The glazed band is lit by daylight only.
    coords=np.array(sh.segmentize(g.buffer(.017).exterior,2.813).coords)
    for n,(p,q) in enumerate(zip(coords,coords[1:])):
        if np.linalg.norm(q-p)<.002:continue
        a=roof_elevation(*p,-2.448);b=roof_elevation(*q,-2.448)
        h=roof(*p);j=roof(*q)
        light.quad(join(p,a-.171),join(p,a+3.57),join(q,b+3.57),join(q,b-.171),mat('b5dcf3',.1,.1,2.756))
        light.quad(join(q,b-.171),join(q,b+3.57),join(p,a+3.57),join(p,a-.171),mat('b5dcf3',.1,.1,2.756))
        for dz in [-.153,1.51,3.584]:
            m.beam(join(p,a+dz),join(q,b+dz),.176,.123,STEEL)
        m.pole(*p,a-.14,3.854,.071,BASE,7)
        # A curved soffit tucks under the lower surface at the perimeter.
        for k in range(7):
            def pos(uv,c0,c1,k):
                t=k/7.
                v=uv+(origin-uv)*.037*(1.-cos(t*pi*.5))
                return join(v,c0+3.58+(c1-c0-3.63)*sin(t*pi*.5))
            p0,p1=pos(p,a,h,k),pos(p,a,h,k+1);q0,q1=pos(q,b,j,k),pos(q,b,j,k+1)
            pan.quad(p0,p1,q1,q0,color)
            pan.quad(q0,q1,p1,p0,color)
        m.beam(join(p,a-.503),join(q,b-.509),.677,1.028,WHITE)
        l.tube(join(p,a-.981),join(q,b-.981),.069,glow,7,caps=False)
def inkband(d,g,delta,slot,col,z=.018):
    outer=g.buffer(delta,quad_segs=19)
    inside=g.buffer(delta-slot,quad_segs=19)
    patch(d.use('floor','AtriumTrim'),outer.difference(inside),d.z+z,mat(col,.239,.093),9.)
def central(h,g,s):
    crown,x,cen=plan(s)
    u0,y=cen
    opening=rounded(u0,y,52.61,20.977,7.93)
    g.cut(opening)
    g.reserve(opening.buffer(4.8))
    c=Blue=(mat('0c66a5',.294,.16) if s>0 else mat('cc973c',.28,.18))
    inkband(g,opening,2.197,2.197,'3797a6' if s>0 else 'e3a437')
    inkband(g,opening,6.226,3.905,'c0765f' if s>0 else 'f4d59d')
    inkband(g,opening,6.364,.057,'9e7547')
    inkband(g,opening,2.223,.055,'dbdcd5')
    # Rounded corners, laminated glass, brushed handrails and a continuous lighting gap.
    railcurve=opening.buffer(.084).boundary.difference(box(u0-27.,y-2.683,u0+27.,y+2.683))
    for line in lines(railcurve):
        coords=np.asarray(line.coords)
        curvedrail(g,coords)
        pathbeam(g.use('m','Atrium'),coords,g.z-.586,.329,.771,IVORY)
        rail(g.use('lamp','Atrium'),coords,g.z-.923,.049,LED)
        pathbeam(g.use('wood','Atrium'),coords,g.z-.811,.349,.304,OAK)
    # Two opposing banks with an uninterrupted line of sight to the lower hall.
    for sign in (-1,1):
        shift=(26.305-3.-12.136)
        xx=u0+sign*shift
        escalator(h,g,xx,y,-90*sign,'3F   国际中转 / G 区','2F   国内中转 / H 区','International Transfer','Domestic Transfer',
                   run=12.136,cut=False,rails=False,hanging_sign=False)
        for dest in [h,g]:
            door=xx-sign*1.75 if dest is h else u0+sign*28.06
            title='国际中转    G 区' if dest is h else '国内中转    H 区'
            f=dest.frame(door,y,(-90 if dest is h else 90)*sign)
            for t in (-1,1):
                f.pole(dest.use('m','Atrium'),t*2.736,0,0.,3.67,.072,STEEL)
                dest.block(f.shape(t*2.736,0,.162,.162),'post',True)
            hanging(dest,door,y,3.316,5.737,.818,title,'International Transfer' if dest is h else 'Domestic Transfer',f.a,top=-1.,ico='air',arrow='up' if dest is h else 'down',back=True)
    # Each side has a unique route and colour name. Small clipped plots avoid the atrium void.
    for deck in [h,g]:
        deck.parts='Atrium'
        deck.zone(opening.buffer(14.81),deck.city+' 中庭')
        for sy in [-1,1]:
            if deck is g:
                for xx in [-22.011,21.616]:
                    lx=u0+xx;ly=y+sy*15.884
                    r=rounded(lx,ly,8.564,1.382,.67)
                    deck.m.extrude(r,deck.z+.027,deck.z+.45,WHITE)
                    deck.m.extrude(r.buffer(-.12),deck.z+.45,deck.z+.521,mat('524536'))
                    deck.block(r,'Atrium flower bed')
                    for j in range(8):deck.add('Ficus'+str((j+1)%3),lx-3.269+.951*j,ly,rng.randint(0,360),dz=.33,scale=rng.uniform(.451,.728),collide=False)
            else:
                for u in [-6.237,7.171]:
                    deck.add('Delta'+str(int(s<0)),u0+u,y+sy*5.917,180*int(sy>0))
                    potted(deck,(u0+u+3.338,y+sy*6.261))
            for dx in [-32.,-17.,0.,17.,32.]:
                deck.spot(u0+dx,y+sy*12.47,7.619 if deck==g else 4.97,16.1 if deck==g else 11.72,2.141,'ffefd3')
        for j,sy in enumerate((-1.,1.)):
            xa=u0+s*(3.106 if j else -2.67)
            island(deck,xa,y+sy*(21.988 if deck==g else 16.891),0 if sy>0 else 180,1,lantern=False)
        for i,sy in enumerate((-1,1)):
            angle=0 if sy>0 else 180
            for k,dx in enumerate((-16.,1.,18.,35.)):
                xx=u0+s*dx;yy=y+sy*(32.575 if deck==g else 27.66)
                storefront=deck.frame(xx,yy,angle)
                n=(i*2+k*3+(0 if s>0 else 1))%12
                if n==7 and deck==h:n=11
                if shop(deck,xx,yy,angle,w=15.734,l=8.47,n=n,h=4.346,fit=True):
                    # Recessed mezzanine shop windows and gold edging emulating the two-storey frontage.
                    if deck==g:
                        f=storefront
                        m=deck.use('m','AtriumShops')
                        f.box(m,0,4.147,6.431,15.78,8.579,4.017,IVORY)
                        f.box(m,0,-.171,6.589,14.684,.169,2.684,BASE)
                        for z in (5.31,8.086):
                            f.box(deck.use('lamp','AtriumShops'),0,-.318,z,14.78,.079,.083,LED)
                        for ii in range(6):
                            f.box(deck.use('glass','AtriumShops'),-5.937+ii*2.386,-.304,6.687,2.31,.043,2.401,GLAZE)
                            f.box(m,-7.093+ii*2.386,-.352,6.687,.046,.114,2.49,BRASS)
                        poster(deck,*f.xy(0,-.494),6.659,9.98,2.179,angle,(k+i)%5)
                        f.box(m,0,4.117,9.379,15.786,8.589,1.987,IVORY)
                for offset in [-7.37,7.37]:potted(deck,storefront.xy(offset,-1.412))
            auto_paths(deck,(u0-30.,y+sy*18.51),(u0+49.,y+sy*18.51),28.)
    # Accessible lift avoids the window-level arrivals loop.
    lift(h,g,u0+s*38.175,y-15.541,-90*s,'3F  国际中转','2F  国内中转','International Transfer','Domestic Transfer')
    crownlight(g,s)
    suffix=0 if s>0 else 4
    g.mark(g.city+'heart',g.city+' · 中庭',u0+s*38.03,y-9.773,-83.*s,'landmark',11.63,0,90)
    h.mark(h.city+'lower',h.city+' · H 区',u0-s*4.,y-11.49,19.*s,'landmark',12.47)
    picture(g,41+suffix,'中庭 · 环廊',(u0+s*31.87,y+11.344,1.685),(u0-s*8.966,y-5.647,7.417),91)
    picture(g,42+suffix,'中庭 · 高窗',(u0-s*29.61,y-7.379,1.695),(u0+s*17.303,y+4.236,10.001),89)
    picture(h,43+suffix,'中庭 · 下层',(u0+s*2.73,y+9.674,1.678),(u0-s*15.407,y,12.234),90)
    picture(g,44+suffix,'中庭 · 望向捷运',(u0+7.113,y-11.693,1.645),(u0-s*8.511,y,1.937),85)

