"""Terrain-contact layers for all mapped paved areas, clipped junctions and stand leads."""
from geometry import *
from shapely.ops import nearest_points
import time
import supplement as extra_data

chalk=mat('f1f0e7',.78);yellow=mat('f9b629',.64);dark=mat('4b4843',.88)
white_light=mat('fff3db',.36,0,11)
green_light=mat('1aff94',.36,0,12)
blue_light=mat('3193f2',.36,0,11)
red_light=mat('ff4921',.36,0,10)
gold_light=mat('ffbb40',.36,0,12)
concrete=mat('b0aaa0',.83)
def save_poly(name,g):
    (QA/(name+'.wkb')).write_bytes(sh.to_wkb(g))
def mclean(g,t=.15):
    return clean(g.simplify(t,preserve_topology=True))
def union(gg):
    return sh.union_all(list(gg),grid_size=.015)
def fillet(g,r):
    return mclean(g.buffer(r,quad_segs=5).buffer(-r,quad_segs=6),.12)
def area_breakup(mesh,g,z,color,step=480,seed=44,var=.045,delta=0):
    rng=random.Random(seed)
    x,y,X,Y=g.bounds
    sh.prepare(g)
    for u in np.arange(floor(x/step)*step,X,step):
        for v in np.arange(floor(y/step)*step,Y,step):
            tile=box(u,v,u+step,v+step)
            if not g.intersects(tile):continue
            piece=g.intersection(tile)
            for p in polys(piece):
                if p.area<.01:continue
                mesh.face(p,z,tint(color,rng.uniform(1-var,1+var)))
def lamp_grid(rw):
    """Static optical approximation. Measured axes, nominal spacing and directional colour families.
    Unknown offsets remain illustrative. No aeronautical light operation is simulated."""
    L,W=rw.L,rw.W
    step=30. if rw.ref in ('17R/35L','15/33') else 15.
    for y in np.arange(-(L//120)*60,L/2-.2,60.):
        gap=L/2-abs(y)
        if gap<1.:continue
        for side in (-1,1):
            yield rw.p(side*(W/2+1.7),y),white_light,.31,7.45,1.28,3*copysign(1.,y) if gap<600 else 0.
    for i in range(-floor((L*.5-1.)/step),floor((L*.5-1.)/step)+1):
        y=i*step;gap=L/2-abs(y)
        tone=2*copysign(1.,y) if gap<300 or gap<900 and abs(i)%2 else 0.
        yield rw.p(0.,y),white_light,.165,5.43,1.03,tone
    for side in (-1,1):
        for x in np.linspace(-W/2.+1,W/2.-1,round(W/3.)+1):
            yield rw.p(x,side*(L/2-.48)),green_light,.274,6.3,1.12,side
        for u in [-1,1]:
            for k in range(5):
                yield rw.p((W/2+1.19+k*1.63)*u,side*(L/2-.48)),green_light,.246,6.02,1.,side
            if rw.ref in ('17L/35R','16R/34L'):
                for q in np.arange(30.,901.,30.):
                    for x in (9.28,10.78,12.28):
                        yield rw.p(x*u,side*(L/2-q)),white_light,.167,4.26,.797,4*side

def runway(s,rw,run_mask):
    rid=rw.ref.replace('/','_')
    n='Runways/'+rid
    deck=s.mesh(n+'_Pavement','Runway',0,False)
    edge=s.mesh(n+'_Shoulders','Asphalt',0,False)
    paint=s.mesh(n+'_Markings','Paint',0,False)
    tyre=s.mesh(n+'_Touchdown','Runway',0,False)
    lights=s.mesh(n+'_Lights','Beacon',6500,False)
    ang=atan2(rw.r[1],rw.r[0])
    W,L=rw.W,rw.L
    lengths={}
    for side in [-1,1]:
        f=min(aero['stopway'],key=lambda f: f.g.distance(Point(rw.p(0,side*L/2))))
        assert f.g.distance(Point(rw.p(0,side*L/2)))<8
        lengths[side]=dict(uid=f.uid,metres=round(f.g.length,3),width_m=float(f.t['width']))
    ext1,ext2=[lengths[i]['metres'] for i in [-1,1]]
    pad=7.5 if rw.ref!='17L/35R' else 3.5
    col=mat('797a78',.88) if rw.ref!='17L/35R' else mat('74777a',.88)
    edge.face(rw.rect(0,(ext2-ext1)*.5,W+2*pad,L+ext1+ext2),.019,mat('96948e',.91))
    deck.face(rw.polygon,.045,col)
    def rect(x,y,w,h,c,z=.069):
        paint.rect(*rw.p(x,y),z,w,h,c,ang)
    for position,c,rad,_,_,direction in lamp_grid(rw):
        lights.disc(*position,.101,rad,c,8)
    # Centreline modules extend along the strip between the designation markings.
    blocks=max(3,round((L-283.)/60.))
    for y in np.linspace(-L/2+143,L/2-143,blocks+1):rect(0.,y,.95,30.,chalk)
    for sign in [-1,1]:
        ver=lengths[sign]['metres']
        rect(sign*(W/2-.5),0,.84,L,chalk)
        for y in np.arange(-L/2+61,L/2-40,100):
            rect((W/2+pad*.47)*sign,y,pad*.91,.18,mat('807e76',.86),.028)
        # stopways are a distinct surface, outside the nominal landing strip length
        for u in np.arange(12,ver-5,20):
            for side in [-1,1]:
                p1=rw.p(0,sign*(L/2+u-5));p2=rw.p((W/2-2)*side,sign*(L/2+u+4))
                paint.strip(join(p1,.04),join(p2,.04),.77,yellow)
        count=8 if W>=55 else 6
        for side in [-1,1]:
            for i in range(count):
                rect((2.6+i*3.41)*side,sign*(L/2-21),1.74,30,chalk)
            for m,how in [(153,3),(302,3),(600,2),(750,1),(900,1)]:
                for i in range(how):
                    rect(side*(9.7+i*2.56),sign*(L/2-m),1.85,22.5,chalk)
            rect(side*11,sign*(L/2-408),6.2,46,chalk)
        top=rw.ref.split('/')[int(sign<0)]
        for j,d in enumerate(top[:2]):
            axistext(paint,d,join(rw.p((.5-j)*11.8*sign,sign*(L/2-97)),.072),9.2,30,chalk,ang+(pi if sign>0 else 0),'ARIALNB.TTF')
        if len(top)>2:axistext(paint,top[2],join(rw.p(0,sign*(L/2-60)),.072),12,24,chalk,ang+(pi if sign>0 else 0),'ARIALNB.TTF')
        # numerous discontinuous rubber deposits instead of one dark painted bar
        rng=random.Random(840+round(rw.mid[0])+sign)
        for j in range(135):
            y=rng.uniform(225,770);x=rng.choice([-1,1])*rng.gauss(4.25,1.78)
            ll=rng.uniform(14,132)
            tyre.strip(join(rw.p(x,sign*(L/2-y)),.05+rng.random()*.008),
                       join(rw.p(x+rng.uniform(-.55,.55),sign*(L/2-y-ll)),.054),
                       rng.uniform(.16,.75),tint(col,rng.uniform(.54,.90)))
    return dict(id=rw.f.uid,ref=rw.ref,nominal=[L,W],mapped_axis_m=rw.f.g.length,source_width_m=int(rw.f.t['width']),stopway_extension=lengths,polygon=list(rw.polygon.exterior.coords),centre=rw.mid.tolist())

def piece_id(c):
    return ('W' if c[0]<-400 else 'C' if c[0]<700 else 'E' if c[0]<2150 else 'Coast')+('North' if c[1]>1080 else 'South' if c[1]<-1460 else 'Mid')
def lines_draw(s):
    rng=random.Random(792)
    run=union([r.polygon for r in runways])
    s.info['runways']=[runway(s,r,run) for r in runways]
    # OSM only provides centreline data on this snapshot. Width overrides are keyed by way.
    overrides=json.loads((DATA/'widths.json').read_text('utf8')) if (DATA/'widths.json').exists() else {}
    taxi=aero['taxiway']
    widths=np.array([overrides.get(f.uid,extra_data.width_for(f)) for f in taxi],float)
    guides=[f.g for f in taxi]
    print('taxi union',flush=True)
    lane=fillet(union([*sh.buffer(guides,widths/2,quad_segs=6),extra_data.EXTENSION.buffer(11.5)]),11)
    apron=union(f.area for f in aero['apron'])
    # Bridge triangular gaps between stands, service strips and terminals.
    lead=union(sh.buffer([f.g for f in aero['parking_position'] if f.g.geom_type=='LineString'],8,quad_segs=4))
    hub=union([terms[k].area.buffer(16 if k.startswith('S') else 14,quad_segs=5) for k in terms])
    fillers=union([box(-361,691,-250,2125),box(532,648,644,2122),
                   box(-354,-978,-264,70),box(544,-978,639,64),
                   box(-107,-511,349,-396)])
    extra=fillet(union([lead,hub,fillers,apron,*extra_data.FILL.values()]),12)
    shoulder=fillet(union([lane.buffer(11.8,quad_segs=5),extra]),8)
    # extend curved lead-ins on both sides of the satellite. All source aprons kept intact.
    allpaved=union([shoulder,run])
    for name,g in [('apron',apron),('hardstand',extra),('taxilane',lane),('shoulder',shoulder),('paved',allpaved),('rwys',run)]:
        save_poly(name,g)
    print('paving',round(allpaved.area),flush=True)
    for f in aero['apron']:
        area_breakup(s.mesh('Aprons/Pad_'+f.uid,'Slabs',0,False),f.area,.001,mat('b4b2ad',.88),100,round(f.c[0]),.065)
    margins=union([apron,*extra_data.FILL.values()])
    margin=extra.difference(margins)
    for key,g in extra_data.FILL.items():
        area_breakup(s.mesh('Aprons/'+key,'Slabs',0,False),g.difference(apron),.001,mat('c7bfb3',.88),92,22,.065)
    s.info['supplement_aprons']={k:dict(polygon=list(g.exterior.coords),area_m2=g.area) for k,g in extra_data.FILL.items()}
    s.mesh('Taxiways/L15North','Paint',3900,False).polyline(extra_data.EXTENSION.coords,.051,.29,yellow)
    area_breakup(s.mesh('Taxiways/Asphalt_insets','Asphalt',0,False),extra_data.asphalt(),.013,mat('777a79',.88),185,11,.055)
    area_breakup(s.mesh('Aprons/Service_pads','Slabs',0,False),margin,-.004,mat('a5a7a4',.8),100,58,.065)
    area_breakup(s.mesh('Taxiways/Base_aggregate','Asphalt',0,False),shoulder.difference(extra),-.029,mat('898d8a',.86),200,36,.06)
    area_breakup(s.mesh('Taxiways/Concrete','Slabs',0,False),lane,.009,mat('abaaa6',.86),170,30,.06)
    # individual sorted segments at crossing nodes; edge lines stop at apron flares and runway shoulders
    boundary=lane.buffer(-.7,quad_segs=4).boundary.difference(union([extra.buffer(2),run.buffer(8)]))
    for part in lines(boundary):
        if part.length<3:continue
        zon=piece_id(part.centroid.coords[0])
        m=s.mesh('Taxiways/ShoulderStripe_'+zon,'Paint',3000,False)
        for ofs in [-.22,.22]:m.polyline(part.coords,.023,.16,mat('dfad44',.82),ofs)
        for p,d in sampleline(part.coords,45,5):
            s.place('Fittings/TaxiBlue',*p,.052)
    s.prefab('Fittings/TaxiBlue','Beacon',3500,False).pole(0,0,0,.30,.16,blue_light,5)
    s.prefab('Fittings/TaxiGreen','Beacon',2600,False).disc(0,0,0,.20,green_light,6)
    records=[]
    # Include connector arcs; footprints of shared crossings are unioned so they cannot z-fight.
    buffered=run.buffer(-2,quad_segs=4)
    for f,w in zip(taxi,widths):
        zon=piece_id(f.c)
        m=s.mesh('Taxiways/Guides_'+zon,'Paint',4100,False)
        z=.031+rng.random()*.001
        for seg in lines(f.g.difference(buffered)):
            m.polyline(seg.coords,z,.44,dark)
            m.polyline(seg.coords,z+.007,.235,yellow)
            for p,d in sampleline(seg.coords,32,15):
                s.place('Fittings/TaxiGreen',*p,.061)
        records.append(extra_data.trace(f,w,m.name,f.uid in overrides))
    print('leads',flush=True)
    sh.prepare(allpaved)
    for f in aero['parking_position']:
        if f.g.geom_type!='LineString':continue
        zon=piece_id(f.c)
        m=s.mesh('Aprons/Parking_guides_'+zon,'Paint',3000,False)
        m.polyline(f.g.coords,.0245+rng.random()*.001,.32,mat('5e5141',.85))
        m.polyline(f.g.coords,.029,.18,mat('efb72c',.81))
    s.info['taxiways']=records
    (QA/'taxi_matches.json').write_text(json.dumps(extra_data.taxi_summary(records),indent=2),encoding='utf8')
    s.info['aprons']=[dict(id=f.uid,area=round(f.area.area,2),ref=f.ref,name=f.name,in_airport=field.intersects(f.area),mesh='Aprons/Pad_'+f.uid) for f in aero['apron']]
    s.info['pad_area_m2']=round(apron.area,2)
    s.info['extra_hardstand_m2']=round(margin.area,2)
    s.info['position_lines']=[f.uid for f in aero['parking_position'] if f.g.geom_type=='LineString']
    s.info['position_points']=[f.uid for f in aero['parking_position'] if f.g.geom_type=='Point']
    hold=s.mesh('Taxiways/Hold_paint','Paint',2300,False)
    for f in aero['holding_position']:
        road=min(taxi,key=lambda u:u.g.distance(f.g))
        l=road.g;v=l.project(f.g)
        a=np.array(l.interpolate(max(0,v-4)).coords[0]);b=np.array(l.interpolate(min(v+4,l.length)).coords[0])
        d=norm2(b-a);side=left(d)
        if f.g.distance(l)>24:continue
        for i in [-1.2,-.5,.35,1.1]:
            p=f.c+i*d
            if i<0:hold.strip(join(p-side*11,.061),join(p+side*11,.061),.32,yellow)
            else:
                for k in range(-10,11,2):hold.strip(join(p+side*k,.061),join(p+side*(k+1.17),.061),.36,yellow)
        if f.ref:
            a=atan2(d[1],d[0])-pi/2
            hold.rect(*f.c,.066,8,3,mat('333633'),a)
            axistext(hold,f.ref,join(f.c,.075),6,2.35,yellow,a)
    print('pavements finished',flush=True)
if __name__=='__main__':
    s=Scene('Airfield')
    lines_draw(s);s.save()
