"""Passenger areas on the linked S1 and S2 satellites, derived from the eight official floor guides."""
from inside.core import *
from inside import atrium,gates,exhibits
from inside.structure import *
from inside.mobility import lift,escalator,walkway,glassrail,curvedrail,sealed
from inside.retail import island,service,shop,washroom
from inside.people import *
from inside.counters import hanging,flights,mounted,poster,ribbon
from satellites import PLATE,roof_elevation
RAW=PLATE.buffer(-1.4,join_style=2).simplify(.037)
Y=atrium.Y
# Corresponding public lower holdrooms, grouped exactly as on the 2F graphic.
B1=[*range(109,114),*range(124,133)];B2=[*range(156,166),*range(178,183)]
def half(s):
    return RAW.intersection(box(-400.,-945.,226.844,42.) if s==1 else box(227.14,-945.,660.,42.))
def bridge_encasement(decks):
    # The original exterior bridge shells extend past the curved glazing at
    # some oblique contacts. Box in only their intruding parts up to the soffit.
    from inside import audit
    rows=json.loads((OUT/'Boarding.json').read_bytes())['meshes']
    source=[r for r in rows if r['name'].startswith(('Gates/S1/','Gates/S2/'))]
    shapes={d.id:(d.slabs,d.z) for d in decks}
    out=audit.for_box(shapes,None,source=source,head=2.662,foot=.014)
    for d in decks:
        if d.id not in out:continue
        solids=merged([x for name,x in out[d.id]])
        grouped=collections.defaultdict(list)
        for p in polys(solids):
            pos=vec(p.centroid.coords[0])
            idx=min(range(101,191),key=lambda i:np.linalg.norm(pos-gates.CONTACT[i]['anchor']))
            grouped[gates.CONTACT[idx]['bridge']].append(p)
        for name,parts in grouped.items():
            g=merged(parts).convex_hull.buffer(.134,quad_segs=2).simplify(.022).intersection(d.slabs)
            if g.area<.006:continue
            height=d.limit(g,min(4.696,d.clear))
            for p in polys(g):
                d.use('panel','BridgeTrim').extrude(p,d.z-.031,d.z+height,MIST)
                d.use('m','BridgeTrim').extrude(p.buffer(.031),d.z,d.z+.232,STEEL)
            d.block(g,'Bridge '+name,True)
            CTR['Bridge returns']+=1
def prep(s):
    city='S1' if s==1 else 'S2'
    w=s==1
    shape=half(s)
    X=-304.763 if w else 584.837
    h=Deck(city+'2',city+' 2F · 国内候机',6.90,shape,city,5.23)
    h.area=h.slabs.buffer(-.453,join_style=2)
    gshape=shape.intersection(box(-360.,-812.36,84.832,-138.6) if w else box(248.2,-763.133,660.,-176.717))
    g=Deck(city+'3',city+' 3F · 国际候机',12.90,gshape,city,5.961)
    g.area=g.slabs.buffer(-.486,join_style=2)
    # The MF ribbon follows the glazed wall, leaving the atrium open to the top.
    outer=shape.intersection(box(-365.,-806.77,214.17,15.11) if w else box(235.321,-821.842,661.,14.143))
    inner=outer.buffer(-8.481,join_style=2)
    ring=outer.difference(inner)
    mf=Deck(city+'M',city+' MF · 国际到达',9.983,ring,city,2.433)
    mf.area=ring.buffer(-.427,join_style=2)
    sh.prepare(ring)
    h.soffits=[(ring,2.693)]
    # Only the transfer hall and two passenger pods are drawn on 1F. End extensions
    # beneath the remaining commercial back-of-house surfaces stay closed.
    center=shape.intersection(box(-368.,-580.842,-100.438,-317.415) if w else box(380.442,-580.842,661.,-317.415))
    south=shape.intersection(box(X-30.,-944.,X+30.,-824.372))
    north=shape.intersection(box(X-30.,-60.001,X+30.,41.))
    low=merged([part.buffer(-2.412,join_style=2) for part in (center,south,north)])
    b=Deck(city+'1',city+' 1F · 到达与中转',.182,low,city,5.42)
    b.area=low.buffer(-.278,join_style=2)
    outside(b,b.slabs,6.386,IVORY,thin=.233)
    b.zone(center,'中转大厅');b.zone(north,'北端候机厅');b.zone(south,'南端候机厅')
    h.barrier((226.844 if w else 227.14,-478.044),(226.844 if w else 227.14,-425.14),16.24,.22)
    # Guard upper floor ends where the concourse steps down.
    for segment in lines(gshape.boundary.difference(shape.boundary.buffer(.093))):
        curvedrail(g,np.asarray(segment.coords))
    bridge_encasement([h,mf,g])
    return b,h,mf,g
def mf_finish(mf,g,h,b,s):
    west=s==1;X=-304.763 if west else 584.837
    ring=mf.slabs
    # A glazed divider separates arrivals from the double-height domestic hall.
    border=ring.boundary.difference(h.slabs.boundary.buffer(.141))
    for line in lines(border):
        for p,q in zip(line.coords,list(line.coords)[1:]):
            if np.linalg.norm(vec(p)-q)>.02:rim(mf,p,q,2.621,2.732,.057,STEEL,True,.669)
    # When only MF exists, the ceiling follows the gallery rather than closing the G end void.
    civic(mf,ring,2.466,(6.28,5.816),panels=True,lampstyle='rail')
    full=list(range(101,148)) if west else list(range(148,191))
    down=B1 if west else B2
    for no in full:
        if no in down:continue
        rec=gates.CONTACT[no]
        angle=-bearing(rec['normal'])
        f=mf.frame(*rec['anchor'],angle)
        if no in (108,173,183):continue
        # Put an arrival threshold on the inner side of the glazing where the
        # guide shows an international flow, including convertible stands.
        q=f.shift(0,-.787)
        if not mf.can(q.shape(0,-.138,3.08,.52),.025):
            q=gates.candidate(mf,f.p,angle,3.618,1.84)
        if q is None:continue
        sealed(mf,q,2.738,2.069,'国际抵达','International Arrivals')
        mounted(mf,*q.xy(0,-.176),2.206,3.191,.344,'到达   '+str(no),'Arrivals',angle,ico='land',px=62)
        mf.mark(mf.city+'in'+str(no),str(no)+' 号口到达',*q.xy(0,-2.744),180.-q.a,'arrivegate')
    xx=-320.24 if west else 600.508
    # Both spines point passengers back to the rail connection at the centre.
    for y in np.arange(-777.,-16.,49.7):
        if abs(y-Y)<45.:continue
        a=0 if y<Y else 180
        hanging(mf,xx,y,2.219,4.79,.403,'国际到达  /  捷运','Arrivals   Shuttle',a,ico='train',arrow='up')
        if mf.can(bounds(xx,y,2.634,28.),.4):walkway(mf,xx,y,a,22.957,1.42,1)
    for p in polys(ring):
        for line in lines(p.buffer(-3.51,quad_segs=2).boundary):
            n=max(1,round(line.length/53.))
            for dt in np.arange(n):
                v=line.interpolate((dt+.387)/n,normalized=True)
                t=line.interpolate((dt+.432)/n,normalized=True)
                vec0=vec(t.coords[0])-v.coords[0]
                if vec0.dot(vec0)<.002:continue
                if abs(v.x-xx)<4.:continue
                if not ring.contains(v.buffer(2.33)):continue
                direct=-bearing(norm2(vec0))
                diff=vec(X,Y)-v.coords[0]
                if np.dot(diff,vec0)<0:direct+=180
                hanging(mf,v.x,v.y,2.205,4.066,.409,'到达  /  捷运','Arrivals   Shuttle',direct,ico='train',arrow='up')
        # One set of lamps is installed along the middle of the arms too.
        for row in lines(p.buffer(-4.01,join_style=2).boundary):
            for j in np.arange(4.,row.length,10.469):
                p1=row.interpolate(j);p2=row.interpolate(j+.218)
                angle=-bearing(vec(p2.coords[0])-p1.coords[0])
                f=mf.frame(*p1.coords[0],angle)
                if mf.slabs.contains(f.shape(0,0,.736,3.)):
                    f.box(mf.use('lamp','Track'),0,0,2.394,.091,2.836,.023,LED)
    for y1,y2 in [(-781.,-507.),(-405.,-32.)]:auto_paths(mf,(xx+s*1.634,y1),(xx+s*1.634,y2),49.)
    # Solid lift core on the intervening H floor. Doors open to passengers at B and MF only.
    for k,y in enumerate((Y-48.949,Y+47.839)):
        f=mf.frame(X-s*12.142,y,90*s)
        # face is near the inner edge of the MF gallery
        xx2=-317.754 if west else 598.104
        ang=90*s
        low=b.frame(xx2,y,ang)
        high=mf.frame(xx2,y,ang)
        # On MF the cabin is inboard. The door faces the exterior aisle.
        ang=-90*s
        lift(b,mf,xx2,y,ang,'MF  国际到达','1F  到达 / 捷运','Arrivals','Arrivals   Shuttle',w=5.122,l=3.727)
        mid=h.frame(xx2,y,ang)
        mid.box(h.use('panel','Lift'),0,1.859,1.496,5.122,3.727,3.247,MIST)
        h.block(mid.shape(0,1.859,5.122,3.727),'arrival lift core',True)
    # Bilingual identifiers behave as jump destinations and as plan labels.
    mf.mark(mf.city+'intlArr',mf.city+' · 国际到达',xx,Y+18.17,180,'arrival',1.387)
    picture(mf,50 if west else 51,'国际到达换乘',(xx,Y+21.3,1.648),(xx,Y-4.,1.73),79)
def endrooms(b,h,s):
    west=s==1;X=-304.763 if west else 584.837
    for low,delta,base,no0,count in [(True,-1,-828.78,124 if west else 156,9 if west else 10),(False,1,-55.234,109 if west else 178,5)]:
        offset=0. if low else .15
        y1=base+delta*18.864
        a=0 if low else 180
        # The same bank seen from the large H floor gives access to each end lounge.
        escalator(b,h,X,y1,a,'2F   H 区 / 捷运','1F   北端候机' if not low else '1F   南端候机','Shuttle   Gates','Bus Gates',run=13.227)
        lift(b,h,X+6.314,base+delta*8.842,180 if low else 0,'2F  捷运 / 中转','1F  候机厅','Shuttle','Gates',w=5.312,l=4.466)
        front=base-delta*1.727
        letter='H%d – H%d'%(no0,no0+count-1)
        hanging(h,X,front,3.749,7.241,.925,letter,'Boarding Gates   1F',180 if low else 0,ico='air',arrow='down',top=5.293)
        h.mark(h.city+'Lower'+str(no0),letter+' 下行',X+1.143,base-delta*4.112,180 if low else 0,'transfer',-5.927)
        # Gate order around the tips. A nearest-on-the-wall projection maintains the physical contact.
        for no in range(no0,no0+count):
            rec=gates.CONTACT[no]
            if low:
                k=no-no0
                # Stands run down the outside, around the southern cap, and back up.
                if west:seq=[(1,-857.),(1,-877.),(1,-898.),(1,-918.),(0,-8.74),(0,7.88),(-1,-919.),(-1,-896.),(-1,-867.)]
                else:seq=[(1,-853.),(1,-876.),(1,-897.),(1,-916.),(0,10.241),(0,-.905),(0,-11.02),(-1,-915.),(-1,-895.),(-1,-869.)]
                side,position=seq[k]
                if west:side=-side
                if side:pt=(X+s*17.824*side,position);ang=-90*s*side
                else:pt=(X+position,-937.324);ang=180
            else:
                i=no-no0
                if i in [0,1,2]:pt=(X+s*(11.-i*11.),31.238);ang=0
                else:pt=(X-17.09*s,12.71-(i-3)*19.317);ang=90*s
            gates.gate(b,no,'H',override=(pt,ang),compact=True)
        for xx in (-1,1):
            washroom(b,X+xx*10.173,base+delta*14.817,-90*xx,l=6.217,fit=True)
        for j,y in enumerate(np.arange(-924.,-852.,7.64) if low else np.arange(-25.,20.,7.48)):
            for dx in (-9.,0.,9.):
                waiting(b,X+dx,y,180 if j%2 else 0,2,2,n=1 if west else 0,chance=.392,carp=0 if west else 3,pairing=True)
        for y in ([-902.,-869.] if low else [-14.,8.]):
            potted(b,(X+4.625,y))
            b.add('Totem0',X-4.517,y,0,fit=True)
        hanging(b,X,base+delta*33.,3.587,7.74,.864,letter,'Boarding Gates',180 if low else 0,back=('捷运 / 中转','Transfer   Shuttle','train','up'),ico='air')
        b.zone(bounds(X,base+delta*49,42,106),letter)
        auto_paths(b,(X-4.37,base+delta*17.),(X-4.37,base+delta*75.),32.)
    picture(b,52 if west else 53,'卫星厅 · 端部候机厅',(X+4.22,-869.34,1.645),(X-7.822,-893.7,2.72))

def passenger_gates(h,g,s):
    west=s==1
    lower=B1 if west else B2
    for d in (h,g):
        isH=d==h
        d.parts='Gates'
        nums=[n for n in (range(101,148) if west else range(148,191)) if n not in lower] if isH else (gates.S1G if west else gates.S2G)
        group={107:[107,108],172:[172,173]} if isH else {}
        for no in nums:
            if no in (108,173):continue
            small=no in (106,107,177,183,184)
            gateheight=2.671 if isH else 4.2
            ov={107:((-294.28,33.06),0.),177:((604.98,3.45),-90.),183:((565.13,19.126),90.),184:((564.961,-4.06),90.)}.get(no)
            f=gates.gate(d,no,'H' if isH else 'G',group=group.get(no),override=ov,compact=small,cap=gateheight)
            if no in (105,119,139,148,170,177):
                # Gate-specific services and rest areas take precedence over generic seat banks.
                if no in (105,139,148,177):
                    caption=('H' if isH else 'G')+str(no)
                    if caption in ['H105','G139','G148','H177']:
                        placed=False
                        for dy in (-16.,16.,-20.17,20.17,-25.08,25.08):
                            x,y=f.xy(dy,-4.75)
                            if exhibits.overnight(d,x,y,f.a,0 if west else 3,caption,4):
                                placed=True;break
                        if not placed:print('Review rest area',caption,flush=True)
                if no in (119,170):
                    f0=f.shift(18.088,-12.159)
                    for pos in [f0,f.shift(-17.85,-11.916),f.shift(-23.48,-12.148)]:
                        if service(d,*pos.p,f.a,4,w=7.93,fit=True):break
            if no==171 and not isH:
                gates.exchange(d,f,171)
            # A glass wall under the arrival deck leaves about 2.75 metres for the gate.
            if isH:
                for off in (-5.453,5.453):
                    potted(d,f.xy(off,-1.662))
    # Directional retail runs with individual rooms and real white entrance frames.
    for d in (h,g):
        d.parts='HighStreet'
        for i,(y,ang) in enumerate([(-538.98,180.),(-362.79,0.)]):
            for k,x0 in enumerate(([2.,20.,38.,56.] if s==1 else [2.,20.,38.,56.])):
                x=-303.7+x0*s if s>0 else 584.47+x0*s
                typ=[1,8,0,3,5,11,4,7][i*4+k]
                # Recess the two storefronts behind the new escalator landings.
                # Preserve their original relative order and all legacy location IDs.
                frontage=y
                if k==2 and (not i or d==h):frontage=-551.58 if not i else -354.42
                shop(d,x,frontage,ang,16.247,8.116,2 if typ==7 and d==h else typ,fit=True)
        for k,(u,y) in enumerate([(78.,-420.9),(82.,-494.4),(43.,-556.),(55.,-333.)]):
            lx= -324.7+s*u if s==1 else 605.4+s*u
            washroom(d,lx,y,0 if y>Y else 180,w=12.741,l=6.37,fit=True)
        island(d,(-324.6 if s==1 else 605.3)+s*139.78,Y+1.81,90*s,1,fit=True)
def end_ceiling(g,h,mf,s):
    c,x,cen=atrium.plan(s)
    lower=h.slabs
    v=lower.difference(c.buffer(-.015))
    ceilings=h.use('panel','Framework')
    t=lambda a,b:roof_elevation(a,b,-1.428)
    patch(ceilings,v,t,IVORY,9.018,True)
    m=h.use('m','Vault');l=h.use('lamp','Vault');sky=h.use('sky','Vault')
    X=-304.78 if s==1 else 584.83
    # White panel bays and warm trough lights follow the changing roof elevation.
    for i,y in enumerate(np.arange(-934.,33.,8.018)):
        for side in [1,-1]:
            for span in [(2.4,16.847)]:
                p=X+side*span[0];q=X+side*span[1]
                if c.intersects(LineString([(p,y),(q,y)])):continue
                for u0,u1 in [(p,q)]:
                    m.beam((u0,y,t(u0,y)-.059),(u1,y,t(u1,y)-.059),.438,.129,BASE)
                    l.beam((u0,y,t(u0,y)-.128),(u1,y,t(u1,y)-.128),.153,.033,COOLWHITE)
                if i%2==0:
                    lx=X+side*5.026
                    pts=[(lx+dx,y+3.855+dy) for dx,dy in [(-1.73,2.108),(1.73,2.108),(1.73,-2.108),(-1.73,-2.108)]]
                    sky.quad(*[(a,b,t(a,b)-.17) for a,b in pts],SOFTSKY)
                deck=g if g.slabs.contains(Point(p,y)) else h
                z=t(p,y)-deck.z-.341
                deck.spot(X+side*7.108,y,min(7.141,z),max(6.18,min(z*2.221,16.11)),1.674 if z>5.774 else .898,'f4faff' if s>0 else 'fff3dd')
    for xx in (np.arange(-245.,224.31,8.7) if s>0 else np.arange(230.762,530.12,8.7)):
        if c.intersects(LineString([(xx,Y-18.44),(xx,Y+18.44)])):continue
        for a,b in [(Y-18.44,Y-.65),(Y+.65,Y+18.44)]:
            m.beam((xx,a,t(xx,a)-.07),(xx,b,t(xx,b)-.07),.381,.141,GRAPH)
            l.beam((xx,a,t(xx,a)-.144),(xx,b,t(xx,b)-.144),.113,.042,LED)
        for r in (-10.,10.):g.spot(xx,Y+r,7.43,16.44,2.337,'eff7ff' if s>0 else 'fff5e7')
    # Private areas above the lower gallery remain closed where there is no upper floor.
    civic(h,g.slabs.difference(mf.slabs),5.289,(7.8,7.272),g.holes,panels=True,warm=s<0)
    civic(h,mf.slabs,2.702,(6.472,7.735),panels=True,warm=s<0)
def longarms(h,g,s):
    west=s>0;X=-304.77 if west else 584.83
    # Direction markers use the public ranges for each end of the two satellites.
    for d in h,g:
        high=d==g
        col=0 if west else 3
        tone=1 if west else 0
        lo,hi=(d.slabs.bounds[1]+1.8,d.slabs.bounds[3]-1.8)
        # The travelling strip leaves the oval central space clear and breaks before each lift bank.
        reg=[(lo,-620.),(-269.77,hi)]
        for y0,y1 in reg:
            if y1-y0<16.:continue
            gates.carpets(d,X,y0,y1,19.426,col)
            if high and west:nn,ss=('G101 – G102','G115 – G123')
            elif high:nn,ss=('G170 – G190','G150 – G169')
            elif west:nn,ss=('H101 – H114','H121 – H132')
            else:nn,ss=('H171 – H190','H153 – H169')
            if high:
                def ceiling(u,v):return roof_elevation(u,v,-1.487)-d.z
            else:
                def ceiling(u,v):return 5.29 if g.slabs.contains(Point(u,v)) else roof_elevation(u,v,-1.402)-d.z
            # Service rooms on wide middle bays, low profiles below the upper arrival strip.
            for j,y in enumerate(np.arange(y0+19.8,y1-12.35,71.64)):
                side=1 if j%2 else -1
                x0=X+side*6.48
                if high:
                    if j%3==1:
                        shop(d,x0,y,-90*side,10.73,6.417,[0,2,8,9][j%4],fit=True)
                    else:washroom(d,x0,y,-90*side,w=10.217,l=5.76,fit=True)
            if y0>Y:
                low=max(y0,-269.)
                high0=min(y1,-54. if not high else y1)
            else:low=max(y0,-816. if not high else y0);high0=y1
            gates.guided(d,X,low,high0,nn,ss,ceiling,step=64.159)
            gates.bands(d,X,y0,y1,n=tone,width=19.551,shops_ok=False,intl=high,frequency=13.196)
        # The transverse concourse changes to the other terminal behind a closed partition.
        r0,r1=(max(-122.,d.area.bounds[0]),d.area.bounds[2]-2.25) if west else (d.area.bounds[0]+2.12,min(408.471,d.area.bounds[2]))
        direction=('G133 – G140' if high else 'H137 – H147') if west else ('G148 – G151' if high else 'H148 – H151')
        for k,x0 in enumerate(np.arange(r0+16.,r1-8.24,51.34)):
            hanging(d,x0,Y,3.541,7.1,.875,direction,'Boarding Gates',-90*s,top=5.285 if not high else roof_elevation(x0,Y,-1.423)-d.z,
                    back=(d.city+'  捷运','Shuttle','train','up'),ico='air',arrow='up')
            if x0-14.>r0 and x0+14.<r1:walkway(d,x0,Y,-90*s,26.378)
            if k%2==0:
                q=d.frame(x0+5.2,Y+8.04)
                if high:shop(d,*q.p,0,w=11.37,l=7.117,n=2+k%4,fit=True)
                else:washroom(d,*q.p,0,w=11.273,l=6.476,fit=True)
        for side in (-1,1):
            g0=box(r0,min(Y+side*7.93,Y+side*23.76),r1,max(Y+side*7.93,Y+side*23.76))
            carpet(d,g0.intersection(d.area).difference(merged(d.holes)),col)
            for i,xx in enumerate(np.arange(r0+4.17,r1-3.817,8.25)):
                for off in (11.58,19.285):
                    waiting(d,xx,Y+off*side,-90 if i%2 else 90,2,2,tone,chance=.338,spacing=1.918,pairing=True)
                if i%3==0:potted(d,(xx,Y+side*7.47))
            auto_paths(d,(r0,Y+side*4.349),(r1,Y+side*4.349),38.)
        # Seating close to the apron walls that curve around the Y-junction.
        for i in range(2 if high else 1):
            offset=14.116 if i==0 else 8.951
            near=half(s).buffer(-offset).boundary.intersection(box(-350.,-622.,-117.,-270.) if west else box(411.,-622.,626.,-270.))
            for p in lines(near):
                for u in np.arange(2.,p.length-1.9,4.329):
                    xy=vec(p.interpolate(u).coords[0]);direction=vec(p.interpolate(u+.379).coords[0])-xy
                    angle=degrees(atan2(direction[1],direction[0]))
                    # No furniture in the high atrium void or on diagonal approach routes.
                    if d.can(bounds(*xy,3.93,2.2,angle),.427):row(d,*xy,angle,tone,.382)
        for dx in (-7.15,7.15):
            for y in (-579.,-364.):
                potted(d,(X+dx,y))
                d.add('Totem0',X+dx,y+2.76,90 if dx<0 else -90,fit=True)
        for y in (-604.46,-560.04,-341.37,-285.55):
            n='H' if not high else 'G'
            title=({(True,True):('101 – 102','115 – 123'),(True,False):('101 – 117','118 – 132'),(False,True):('171 – 190','153 – 170'),(False,False):('171 – 190','153 – 170')}[(west,high)])
            hanging(d,X,y,3.411,6.81,.844,n+title[0],'Boarding Gates',0,top=8.4 if high else 5.326,
                ico='air',arrow='up',back=(n+title[1],'Boarding Gates','air','up'))
    picture(h,54 if west else 55,'卫星厅 · 国内候机区',(X+4.562,-669.78,1.646),(X-8.761,-636.,2.749),85)
    picture(g,56 if west else 57,'卫星厅 · 国际候机区',(X-3.96,-685.08,1.645),(X+6.66,-616.72,5.465),83)

def transfer(b,h,mf,g,s):
    _,x,c=atrium.plan(s)
    west=s==1
    def X(u):return x+s*u
    tone=SKY if west else GOLD
    b.parts='Transfer'
    # The footprint follows the public outline. The two lounges are divided from
    # the central exchange by a solid wall with an opening towards their own lift.
    c0=501 if west else 601
    longname='H%d – H%d'%(c0,c0+1)
    gname='G%d – G%d'%(c0+50,c0+51)
    partitions(b,X(136.),Y-64.,Y+64.,[(Y-5.76,Y+5.76)],5.702)
    for dy in [-59.,59.]:
        b.barrier((X(136.),Y+dy),(X(158.),Y+dy),5.738)
    b.barrier((X(32.181),Y-39.),(X(32.181),Y+9.473),5.73)
    b.barrier((X(3.022),Y+9.473),(X(32.181),Y+9.473),5.73)
    b.barrier((X(3.022),Y-39.),(X(32.181),Y-39.),5.73)
    # An enclosed vertical transfer landing. Only the public side is modelled.
    for route,xx,yy,hi,t,ret,ang in [('G',X(20.121),Y-33.0,g,gname,'3F  国际候机',180.),
                                     ('H',X(157.433),Y+5.7,h,longname,'2F  国内候机',-90*s)]:
        lift(b,hi,xx,yy,ang,ret,'1F  '+t,'Boarding Gates','Bus Gates')
        if route=='G':
            f=h.frame(xx,yy,ang)
            f.box(h.use('panel','Structure'),0,2.3,2.725,5.65,4.638,5.58,MIST)
            h.block(f.shape(0,2.3,5.67,4.648),'Bus gate core',True,check=True)
            for a in [90.,-90.]:
                poster(h,*f.shift(0,2.25,a).xy(0,-2.908),1.885,3.851,2.225,a+ang,2)
        f=hi.frame(xx,yy,ang)
        hi.mark(hi.city+route+'bus',t+' 下行',*f.xy(0,-6.2),-ang,'transfer')
    for j in range(2):
        for angle,u,y0,tag,num in [(90*s,3.741,-7.15-j*14.,'G',c0+50),(-90*s,220.388,(-1 if j else 1)*10.517,'H',c0)]:
            gates.podium(b,b.frame(X(u),Y+y0,angle),tag+str(num+j),num+j,remote=True)
    for i in range(4):
        waiting(b,X(20.132),Y-22.2+i*7.75,90*s,2,3,1,.38,0 if west else 3,spacing=1.968,pairing=True)
    for k in range(3):
        for j in range(4):
            waiting(b,X(173.761+12.24*k),Y-15.793+10.481*j,90*s,2,4,1,.334,0 if west else 3,pairing=True)
    for off in [-1,1]:
        washroom(b,X(153.18),Y+off*21.91,0 if off>0 else 180,11.72,6.411,fit=True)
        service(b,X(190),Y+off*21.85,0 if off>0 else 180,5 if off<0 else 7,fit=True)
    for a0 in (X(86.),X(134.74),X(168.4),X(204.18)):
        hanging(b,a0,Y,3.43,6.488,.753,longname,'Bus Gates',-90*s,back=('中转  /  捷运','Transfer   Shuttle','train','up'),ico='air',arrow='up')
    flights(b,X(213.77),Y,2.7,-90*s,1,5.658,2.499,posts=True)
    b.zone(bounds(X(178.88),Y,83.,59.),'国内远机位候机厅')
    b.zone(bounds(X(18.1),Y-15.,31.,47.),'国际远机位候机厅')
    for k,sg in enumerate([-1,1]):
        high='2F   H 区  /  捷运'
        escalator(b,h,X(49.6),Y+sg*63.8,180 if sg>0 else 0,high,'1F  中转服务','Domestic Gates','Transfer Services',run=13.152)
        lift(b,h,X(62.78),Y+sg*55.27,-90*s,high,'1F  中转服务','Domestic Gates','Transfers')
        # A broad angled walk from the arrivals lifts to two transfer banks.
        for j,u in enumerate([18.42,38.916,75.766,115.394]):
            if u<40.:
                px,py=X(u),Y+sg*81.698
                if k:shop(b,px,py,0,15.344,7.921,j+1,fit=True)
                else:service(b,px,py,180,6 if j==0 else 5,w=13.719,fit=True)
            elif u<90.:
                washroom(b,X(u),Y+sg*79.,0 if sg>0 else 180,12.558,6.13,fit=True)
            else:
                shop(b,X(u),Y+sg*51.683,0 if sg>0 else 180,13.87,7.871,k*2,fit=True)
        for j,xx in enumerate([19.,33.84,48.298,62.775]):
            waiting(b,X(xx),Y+sg*107.27,180*int(sg<0),3,4,1,chance=.317,carp=0 if west else 3,pairing=True)
            potted(b,(X(xx),Y+sg*100.216))
            poster(b,X(xx),Y+sg*126.36,2.267,8.708,2.968,0 if sg>0 else 180,(k*3+j)%5)
        for d0 in [89.718,108.931]:
            for dist in [21.854,37.009,63.63]:
                waiting(b,X(d0),Y+dist*sg,90*s,3,4,1,chance=.382,carp=0 if west else 3,pairing=True)
        for j,dy in enumerate([42.884,72.761,93.724]):
            name=['国内中转  /  捷运','中转服务','转机休息区'][j]
            en=['Domestic Transfer   Shuttle','Transfer Services','Transit Seating'][j]
            hanging(b,X(49.77),Y+sg*dy,3.653,7.335,.858,name,en,0 if sg>0 else 180,ico='train' if j==0 else 'air',arrow='up',back=('捷运  /  国际中转','Shuttle   International Transfer','train','up'))
        for i,u in enumerate([69.76,94.17,119.64]):
            txt=['国际中转','国内中转','中转问讯'][i]
            en=['International Transfer','Domestic Transfer','Information'][i]
            f=b.frame(X(u),Y+sg*(8.871 if i else 23.268),0 if sg>0 else 180)
            if i<2:
                for j in range(-3,4):
                    b.at(f,'EGate0',j*1.617,fit=True,gap=.103)
                hanging(b,*f.p,3.748,8.221,.91,txt,en,f.a,ico='air',arrow='up')
                for side in [-1,1]:
                    b.at(f,'TransferPod',side*7.277,fit=True)
                    b.at(f,'Dispatch0',side*7.277,1.,180.,fit=True)
            else:island(b,*f.p,f.a,1,title=txt,fit=True)
        service(b,X(121.92),Y+sg*30.785,-90*s,6,w=13.712,fit=True)
        for xx in [41.32,74.,103.95,127.664]:
            for dy in [11.22,34.532,68.271,92.886]:
                lx=X(xx);ly=Y+dy*sg
                if b.can(bounds(lx,ly,2.042,2.042),.529):
                    column(b,lx,ly,5.524,.579)
                    f=b.frame(lx,ly)
                    f.pole(b.m,0,0,3.421,.346,.588,tone,20)
                    f.pole(b.use('lamp','Transfer'),0,0,3.776,.063,.59,COOL,20)
        for u in [13.636,37.94,85.111]:
            auto_paths(b,(X(u),Y+sg*43.893),(X(u),Y+sg*116.54),37.)
    for off in [-1,1]:
        flights(b,X(38.33),Y+off*18.34,2.762,90*s,2 if off>0 else 1,5.733,2.591,posts=True)
        island(b,X(63.761),Y+off*11.967,0 if off>0 else 180,1,fit=True)
        for j in (42.6,53.8,81.32,111.742,142.963,168.74):
            potted(b,(X(j),Y+off*6.7))
    auto_paths(b,(X(45.86),Y+2.11),(X(196.241),Y+2.11),32.87)
    hanging(b,X(51.19),Y,3.534,8.7,.854,'国际到达  /  捷运','International Arrivals   Shuttle',90*s,ico='train',arrow='up')
    b.mark(b.city+'Transfer',b.city+' · 中转大厅',X(76.823),Y+1.615,-90*s,'transfer',2.568)
    picture(b,58 if west else 59,'中转大厅',(X(60.79),Y-8.412,1.645),(X(83.09),Y+8.041,2.71),81)
    civic(b,b.slabs,5.376,(7.44,7.408),h.holes,panels=True,warm=s<0)
def assemble(a,e,mid,a1,e1,upper):
    from inside import shuttle
    for s in [1,-1]:
        b,h,mf,g=prep(s)
        atrium.central(h,g,s)
        endrooms(b,h,s)
        mf_finish(mf,g,h,b,s)
        shuttle.connect(a,e,mid,upper,b,h,g,s)
        transfer(b,h,mf,g,s)
        passenger_gates(h,g,s)
        end_ceiling(g,h,mf,s)
        longarms(h,g,s)
