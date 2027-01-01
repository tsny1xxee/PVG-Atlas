"""Surrounds, reclaimed coast, surface water, construction, hangars and peripheral city volumes."""
from geometry import *
from airfield import piece_id,area_breakup,save_poly,union
from scipy.spatial import ConvexHull
rng=random.Random(28192)
uniform=rng.uniform
pick=rng.choice

def trees(s):
    rr=np.random.default_rng(2451)
    for j in range(8):
        height=uniform(5.1,10.8)
        width=uniform(1.38,3.25)
        tree=s.prefab('Trees/Grove%02d'%j,'Leaves',4200,True)
        base=mat(pick(['596e39','62743f','476235','49623d','465733','596132','425b38','5c723c','686c35']),.94)
        tree.pole(0,0,-.12,height*.73,.162,'514334',5,.079,False)
        for k in range(4):
            a=k*2.4
            center=np.array([cos(a)*width*(.42 if k else 0),sin(a)*width*(.44 if k else 0),height*(.78 if k==0 else uniform(.52,.74))])
            cloud=rr.normal(size=(19 if not k else 12,3));cloud/=np.linalg.norm(cloud,axis=1)[:,None]
            cloud=cloud*np.array([width*.84,width*.84,height*.27])*uniform(.78,1.07)+center
            hull=ConvexHull(cloud)
            for ii,ids in enumerate(hull.simplices):
                a0,b0,c0=cloud[ids]
                if np.cross(b0-a0,c0-a0).dot(a0-center)<0:b0,c0=c0,b0
                f=uniform(.73,1.1)*max(.32,((a0[2]+b0[2]+c0[2])/(3*height))*1.32)
                tree.tri(a0,b0,c0,tint(base,f))
        from foliage import crown
        crown(tree,j,height,width,base)
    for typ in ['Fir','Low']:
        t=s.prefab('Trees/'+typ,'Leaves',2100,True)
        t.pole(0,0,-.13,2.8,.10,'655646',4,caps=False)
        if typ=='Fir':
            for j in range(3):t.pole(0,0,.69+1.3*j,3.3,1.3-.25*j,mat(['3b5234','465b36','506743'][j]),7,.08)
        else:t.pole(0,0,.6,2.15,1.4,'648142',8,1.)
def tree(s,p,size=1):
    name='Trees/Grove%02d'%rng.randint(0,7)
    s.place(name,*p,-.11,uniform(0,360),size)
def rectangular(p):
    q=np.asarray(p.minimum_rotated_rectangle.exterior.coords)
    x=q[1]-q[0];y=q[2]-q[1]
    if np.linalg.norm(x)<np.linalg.norm(y):x,y=y,x
    return q[:4].mean(0),np.linalg.norm(x),np.linalg.norm(y),atan2(x[1],x[0])
def city(s):
    core=box(-335,397,642,2198)
    footprint=[]
    run=sh.from_wkb((QA/'paved.wkb').read_bytes())
    sh.prepare(run)
    for f in F:
        t=f.t;g=f.area
        if t.get('man_made')=='storage_tank':continue
        if g is None or (not t.get('building') and f.a!='hangar') or f==T3 or f.a=='terminal' or f.uid=='w958378356':continue
        if g is not None and T3.area.buffer(10).intersects(g) and f!=T3:continue
        if core.contains(g.centroid) and (g.area>7100 or f.uid in ['w469352132','w469352128','w469352130','w469352134','w469352263','w469352275','w469352277']):continue
        if g.area<7 or not g.centroid.within(domain):continue
        if t.get('location')=='underground' or float(tagnum(t.get('layer')))<0:continue
        if run.contains(g.centroid) and g.area>1000 and f.a!='hangar' and g.centroid.distance(T3.area)>150:continue
        sector=piece_id(f.c)
        building=s.mesh('Districts/Blocks_'+sector,'Facade')
        raised=s.mesh('Districts/Roofscape_'+sector,'Roof',6200)
        window=s.mesh('Districts/Ribbon_'+sector,'Glass',3400)
        marks=s.mesh('Districts/Details_'+sector,'Finish',2400)
        paths=s.mesh('Districts/Plinths_'+sector,'Stone',5500,False)
        role=t.get('building')
        for part in polys(g):
            if part.area<6:continue
            p=part.simplify(.24);area=p.area
            if p.geom_type!='Polygon':continue
            big=area>4300 or f.a=='hangar'
            near=-3030<f.c[0]<3270 and -6050<f.c[1]<4600
            if role in ['apartments','residential','hotel']:levels=pick([5,6,7,9,11])
            elif role=='house' or area<185:levels=pick([1,2,2,3])
            elif '宾馆' in f.name or '酒店' in f.name:levels=pick([7,9,12])
            elif big:levels=pick([3,4,4])
            else:levels=pick([2,3,4,5])
            ht=float(tagnum(t.get('height'),tagnum(t.get('building:levels'),levels)*(3.38 if not big else 4.36)))
            if f.a=='hangar':ht=max(ht,26)
            ht=max(2.,min(86.,ht))
            walls=mat(pick(['ada797','b0ac9f','9c9994','c5c4bd','c5bba7','aca296','abb0aa','b4b6af','a9aaab','abaaa0']),.82)
            if role=='house':
                roof=mat(pick(['836353','75625d','646269','a25e48','8d735c','6f6b68']))
            else:
                roof=mat(pick(['999d9b','aeb6b8','bcbcba','84999f','a2adae','bbbbba','928d83','a4a5a7','bec3c2','818e93']))
                if big:roof=mat(pick(['c6c8c2','bbc1bf','d1d4d2','a6b8bf','b7c1c3']),.46,.26)
            annex=-413<f.c[0]<645 and 510<f.c[1]<2660 and 56<area<4350 and f.a!='hangar'
            if annex and 'height' not in t and not t.get('building:levels'):
                ht=4.32 if area<190 else 8.11 if area<640 else 11.89 if area<1160 else 10.14
            if annex:
                walls=mat('aeb7b7',.51,.23)
                from annex import build
                build(s,p,ht,f.uid)
            building.extrude(p,-.18,ht,walls,roof)
            footprint.append([f.uid,round(ht,2),bool(t.get('height'))])
            cc,w,l,ang=rectangular(p)
            ca,sa=cos(ang),sin(ang)
            def place(x,y):return cc+np.array((ca*x-sa*y,sa*x+ca*y))
            if area>260 and near:
                paths.face(p.buffer(min(6,l*.14),join_style=2),-.086-(int(f.uid[1:])%9)*.0015,mat('8e9090'))
                raised.polyline(p.exterior.coords,ht+.13,.38,mat('e0dfd7'))
            if annex:continue
            if (big or (area>430 and near)) and l>4 and w>6:
                height_count=1 if big else min(5,max(1,round(ht/3.65)))
                for ix,(a,b) in enumerate(zip(list(p.exterior.coords),list(p.exterior.coords)[1:])):
                    side=np.array(b)-a;long=np.linalg.norm(side)
                    if long<9:continue
                    side/=long;out=left(side)*(-1 if p.exterior.is_ccw else 1)
                    u=a+side*.67+out*.1;v=b-side*.67+out*.1
                    for tier in range(height_count):
                        z=ht-1.85-(ht/height_count)*tier
                        window.quad(join(u,z-1.54),join(v,z-1.54),join(v,z),join(u,z),mat('40535d',.28,.14,.08))
                    if big and long>30:
                        for step in np.arange(7,long-5,14):
                            post=a+side*step+out*.25
                            marks.box(*post,ht*.5,.36,.42,ht,'abaeaf',ang,False)
                if area/(w*l)>.70:
                    if big:
                        for x in np.arange(-w/2+10,w/2-5,13.6):
                            v=place(x,0)
                            if p.contains(Point(v)):
                                raised.box(*v,ht+.31,1.95,l*.66,.54,mat('cbd1d0'),ang,False,mat('849da7',.26,.33))
                    else:
                        for i in range(2):
                            v=place((i-.5)*min(w*.3,18),.5)
                            if p.contains(Point(v)):raised.box(*v,ht+.85,min(w*.21,13),min(l*.30,7),1.7,'bdb6a8',ang,False)
                    if f.a=='hangar' or (big and w>74 and abs(f.c[0])<2550):
                        for sign in [-1,1]:
                            p1=place(0,sign*l*.5)
                            if p1[0]**2+p1[1]**2>np.dot(cc,cc):continue
                            for q in range(6):
                                v=place((q-2.5)*w*.126,sign*(l*.5+.15))
                                raised.box(*v,ht*.38,w*.122,.36,ht*.76,'89969d',ang,False)
            elif area>110 and area/(w*l)>.91 and role=='house':
                a,b,c,d=[place(i*w/2,j*l/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
                v0,v1=join((a+d)/2,ht+1.7),join((b+c)/2,ht+1.7)
                raised.quad(join(a,ht),join(b,ht),v1,v0,roof)
                raised.quad(v0,v1,join(c,ht),join(d,ht),roof)
                raised.tri(join(b,ht),join(c,ht),v1,walls)
                raised.tri(join(d,ht),join(a,ht),v0,walls)
    s.info['footprints']=footprint
def earth(s):
    sea=s.mesh('Terrain/Estuary','Water',0,False)
    sea.rect(0,0,-2.1,170000,170000,mat('687979',.29,.08))
    # The projection grid is independent of the vector map and underlays only the earth.
    coast=sh.from_wkb((QA/'seawall.wkb').read_bytes())
    coast_poly=sh.from_wkb((QA/'land.wkb').read_bytes())
    ground=coast_poly.intersection(box(-24000,-24000,24000,24000))
    shader=s.mesh('Terrain/LowerYangtze','Earth',0,False)
    area_breakup(shader,ground,-.21,mat('77754f',.95),1536,29,.06)
    # The same coast is used on the distant land. The two sheets overlap right to the waterline.
    s.mesh('Terrain/ContinentalHorizon','Grass',0,False).face(coast_poly,-1.50,'76724d')
    for part in lines(coast.intersection(box(-21800,-21800,21800,21800))):
        s.mesh('Terrain/Revetment','Stone',0,True).sides(part.buffer(1.67),-2.3,-.21,'79736a')
        s.mesh('Terrain/Seawall','Stone',0,True).polyline(part.coords,-.115,15,mat('92897b',.9))
    grass=s.mesh('Terrain/Infield','Grass',0,False)
    gardens=s.mesh('Terrain/Gardens','Grass',0,False)
    soil=s.mesh('Terrain/Earthworks','Dirt',0,False)
    stone=s.mesh('Terrain/Estate','Stone',0,False)
    canals=s.mesh('Terrain/Channels','Water',0,False)
    bank=s.mesh('Terrain/CanalBanks','Stone',0,False)
    paved=sh.from_wkb((QA/'paved.wkb').read_bytes())
    # Only the flight zone and recorded grass surfaces replace the optical mosaic.
    inside=union([field,box(-1903,1988,-1640,3096),box(1800,-1910,2209,-1156),
                 box(-838,-1287,1050,400),box(-839,365,1003,2280)])
    area_breakup(grass,inside,-.146,mat('75804c',.94),210,45,.095)
    basin=[]
    green=[]
    extra=[]
    buildings=[]
    for f in F:
        p=f.area;g=f.g;t=f.t
        use=t.get('landuse')
        if p is not None and 'building' in f.t:buildings.append(p)
        if p is not None and (t.get('natural')=='water' or t.get('water') in ['reservoir','canal','pond','lake']):basin.append(p)
        elif t.get('waterway') in ['river','canal','ditch','drain','stream'] and g.geom_type=='LineString':
            w=tagnum(f.t.get('width'),dict(river=32,canal=14,ditch=3.5,drain=4,stream=4.5)[t['waterway']])
            basin.append(g.buffer(.5*min(104.,w),quad_segs=3))
        if p is not None and use=='grass' and f.g.distance(field)<1400:green.append(p)
        if p is not None and t.get('amenity')=='parking':extra.append(p)
        if p is not None and use=='construction' and f.c[1]>-3400:
            soil.face(p,-.132,mat('968467',.93))
    lake=union(basin).intersection(domain.buffer(900))
    lake=mclean(lake.difference(paved.buffer(.01)),.4)
    water=mat('3b5456',.31,.16)
    for p in polys(lake):
        if p.area>850:bank.face(p.buffer(2.35,quad_segs=3),-.106,mat('666956'))
        if p.area>15:canals.face(p,-.089,tint(water,uniform(.78,1.18)))
    save_poly('water',lake)
    area_breakup(gardens,union(green),-.128,mat('7d814f',.91),190,92,.12)
    lots=union(extra)
    save_poly('lots',lots)
    area_breakup(stone,lots,-.064,'868888',156,33,.06)
    # recorded T3 earthworks parcel, south of the active satellite complex
    works=Polygon([(-397,-2956),(-395,-2376),(-278,-2197),(-253,-1453),(365,-1450),(527,-1526),(808,-1774),(822,-2460),(757,-2827),(619,-2980)])
    works=union([works,T3.area.buffer(50,quad_segs=4)]).difference(paved)
    area_breakup(soil,works,-.067,'a09176',72,645,.16)
    mark=s.mesh('Terrain/Landside','Stone',0,False)
    mark.face(box(-133,1056,375,1684),-.032,'93948e')
    # A few landscaped bands between the transport decks.
    for x1,y1,x2,y2 in [(-13,742,115,1029),(153,742,260,1027),(42,1610,80,1774),(191,1623,231,1760)]:
        p=box(x1,y1,x2,y2).buffer(-18).buffer(18)
        gardens.face(p,-.021,'567139')
    save_poly('building_footprint',union(buildings))
    s.info.update(landscape_m=domain.bounds,water_features=len(basin),source='Copernicus Sentinel-2B 2026-11-30, WGS84 and OpenStreetMap contributors')
def mclean(g,t):return clean(g.simplify(t))
def planting(s):
    trees(s)
    shadeless=sh.from_wkb((QA/'paved.wkb').read_bytes()).buffer(46)
    water=sh.from_wkb((QA/'water.wkb').read_bytes())
    roofs=sh.from_wkb((QA/'building_footprint.wkb').read_bytes())
    for g in [shadeless,water,roofs,field]:sh.prepare(g)
    def test(p):
        return not any(sh.contains_xy(g,*p) for g in [field,shadeless,water,roofs])
    n=0
    for f in F:
        if f.g.geom_type!='LineString':continue
        if not f.h in ('motorway','primary','secondary','trunk','tertiary') and not f.t.get('waterway') in ['canal','river']:continue
        if f.g.length<70 or f.t.get('tunnel') or f.t.get('bridge'):continue
        if f.c[0]>3750 or f.c[1]<-5980:continue
        if f.g.distance(Point(0,0))>6200 and rng.random()>.18:continue
        if f.h and rng.random()>.62:continue
        m=(float(tagnum(f.t.get('lanes'),2))*1.8+7 if f.h else 16)*pick([-1,1])
        for p,d in sampleline(f.g.coords,uniform(11,16),8):
            top=p+left(d)*(m+uniform(-2,2))
            if rng.random()>.81 or not test(top):continue
            tree(s,top,uniform(.65,1.19));n+=1
    for f in F:
        if f.area is None or f.t.get('landuse') not in ('forest','park') and f.t.get('natural')!='wood':continue
        p=f.area.intersection(domain)
        if p.is_empty:continue
        a,b,c,d=p.bounds
        for j in range(min(600,int((c-a)*(d-b)/48))):
            q=(uniform(a,c),uniform(b,d))
            if sh.contains_xy(p,*q) and test(q):tree(s,q,uniform(.72,1.31));n+=1
    for x in [-149,8,29,191,251,384]:
        for j in range(45):
            p=(x+uniform(-4,4),uniform(714,1053) if j<26 else uniform(1662,1750))
            if not sh.contains_xy(water,*p):tree(s,p,uniform(.70,1.06))
    for k in range(0):
        for j in range(49):
            x=(-56 if k==0 else 315)+uniform(-4,4);y=1217+j*8.26
            s.place('Trees/Fir',x,y,-.06,uniform(0,360),uniform(.72,1.24))
    s.info['road_trees']=n
if __name__=='__main__':
    s=Scene('Landscape')
    earth(s);s.flush()
    print('base terrain ready',flush=True)
    import sys
    if '--terrain-only' in sys.argv:sys.exit(0)
    city(s);s.flush()
    print('structures ready',len(s.info['footprints']),flush=True)
    from periphery import surrounds,tree_trim
    surrounds(s);s.flush()
    planting(s);tree_trim(s);s.save()
