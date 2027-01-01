"""Render the clipped OSM carriageway graph, interpolating approximate bridge ramps at shared nodes."""
from geometry import *
from roadqa import supports,filter_traffic
from profiles import fit,gallery,zrail
import kerbside, maglev
from airfield import piece_id
from collections import defaultdict
from scipy.spatial import cKDTree
R=random.Random(140)
lane_color=mat('e1dfd3',.83)
steel=mat('b7b8b3',.48,.32)
kerb=mat('adafab',.85)
rubber=mat('222627',.81)
lamp=mat('ffefd2',.21,0,6)
green=mat('166049',.58)
lights=mat('fff1d2',.29,0,3.2)
geot=sh.from_wkb((QA/'paved.wkb').read_bytes())
border=sh.from_wkb((QA/'water.wkb').read_bytes())
footprints=sh.from_wkb((QA/'building_footprint.wkb').read_bytes())
for g in [border,geot,field,footprints]:sh.prepare(g)
HI={'motorway','trunk','primary','motorway_link','primary_link','trunk_link','secondary','tertiary'}
width_defaults={'motorway':3,'trunk':3,'primary':2,'secondary':2,'tertiary':2,'unclassified':2,'residential':2,
 'motorway_link':2,'trunk_link':1,'primary_link':1,'secondary_link':1,'tertiary_link':1,'construction':2}
HUB=box(-190,459,420,2228)
ACCESS={'w204306701','w332394478','w332394480','w864112881','w1290378291'}
tarmac=mat('5c6063',.84)
def carfleet(s):
    for idx,col in enumerate(['d9dbd7','dcdedc','36414c','33373d','78929b','c3c3c2','894a44','cec88b','385675','73a0af','f4f3ea','5d6b75']):
        bus=idx>=10
        m=s.prefab('Traffic/V%02d'%idx,'Finish',1050 if not bus else 1700,True)
        from vehicles import vehicle
        vehicle(m,idx,col)
    for xf in [0,1]:
        name='Traffic/DualLamp' if xf else 'Traffic/CurbLamp'
        m=s.prefab(name,'Finish',2050,True)
        m.pole(0,0,0,9.34,.125,steel,7,.081,False)
        m.pole(0,0,0,.79,.22,'727978',6)
        for sign in ([-1,1] if xf else [1]):
            m.tube((0,0,8.85),(2.44*sign,0,9.95),.093,steel,6,.068,False)
            m.box(2.57*sign,0,9.94,1.18,.41,.14,steel)
            m.box(2.57*sign,0,9.83,1.08,.38,.09,lamp)
    stop=s.prefab('Traffic/Gantry','Finish',1400,True)
    for x in [-6.82,6.82]:stop.pole(x,0,0,7.9,.156,steel,7)
    for h in [6.55,7.75]:stop.beam((-6.9,0,h),(6.9,0,h),.22,.22,steel)
    stop.box(0,0,7.09,12.75,.24,2.66,steel)
    for x,txt in [(-3.15,'T1'),(3.15,'T2')]:
        stop.box(x,-.159,7.09,6.19,.09,2.48,green)
        letters(stop,txt,(x+.48,-.22,7.14),(2.19,0,0),(0,0,1.27),lights)
        stop.box(x-1.68,-.222,7.0,.128,.031,1.32,lights)
        stop.tri((x-2.128,-.25,7.36),(x-1.23,-.25,7.36),(x-1.68,-.25,7.88),lights)
def basic(f):
    t=f.t;h=f.h
    lane=round(tagnum(t.get('lanes'),width_defaults.get(h,1)));lane=max(1,min(lane,7))
    core=f.g.intersects(HUB)
    if h in ('primary','trunk') and t.get('bridge') and core and f.uid not in ACCESS and not t.get('lanes'):lane=2
    default=3.6*lane+1.46
    if h in ('motorway','trunk'):default=3.72*lane+2.3
    if h in ('primary_link','trunk_link','tertiary_link','secondary_link'):default=max(6,3.5*lane+1.8)
    if h in ('residential','unclassified'):default=6.36
    if h=='track':default=3.4
    if h in ['footway','path','pedestrian','steps','cycleway']:default=2.55
    if h=='service':default=5.6 if not f.t.get('oneway') else 4.45
    if h=='construction':default=8.
    width=max(2.1,min(tagnum(t.get('width'),default),35.))
    if f.uid in ACCESS:
        lane=4 if h=='primary' else 2
        width=(16.9 if '1号' in f.name else 15.2) if lane==4 else 7.55
    layer=tagnum(t.get('layer'))
    elevated=t.get('bridge','no')!='no' or layer>0
    underground=t.get('tunnel','no')!='no' or layer<0
    z=0.069+R.uniform(0,.007)
    if underground:z=-5.38 if layer>=-1 else -9.5
    elif elevated:
        z=5.84*max(1.,layer)+.52
        if core and layer==2:z=12.04 if f.c[0]<116 else 12.93
        if core and layer==1:z=5.85
        if not core and h in ('residential','tertiary','service','unclassified','track') and f.g.length<120:z=1.03
    return lane,width,core,z
def subdiv(p,step=8):
    a=np.asarray(p)
    if len(a)<2:return a
    lens=np.linalg.norm(np.diff(a,axis=0),axis=1)
    out=[a[0]]
    for i,k in enumerate(lens):
        if k<.005:continue
        if k<step:out.append(a[i+1]);continue
        n=ceil(k/step)
        out.extend(a[i]+j/n*(a[i+1]-a[i]) for j in range(1,n+1))
    return np.array(out)
def portal(deck,hand,axis,width,key,seen):
    for j in np.flatnonzero(np.diff((axis[:,2]<-.155).astype(int))):
        p,q=axis[j:j+2]
        if p[2]<q[2]:p,q=q,p
        d=norm2(q[:2]-p[:2])
        a=p[:2]+(q[:2]-p[:2])*((-0.155-p[2])/(q[2]-p[2]))-d*3.24
        pt=Point(a)
        if geot.intersects(pt) or footprints.intersects(pt):continue
        if any(np.linalg.norm(a-v)<(width+w)*.5+.74 for v,w in seen):continue
        pen=left(d)
        if any(supports.blocked(join(a+pen*side*(width*.5+.22),.04),key,.23) for side in [-1,1]):continue
        seen.append((a,width))
        angle=atan2(d[1],d[0])
        h=4.82 if width>7.4 else 3.91
        for i in (-1,1):
            edge=a+pen*i*(width/2+.34)
            deck.box(*edge,h/2-.27,8.43,.61,h+.59,kerb,angle)
            for k in range(4):
                v=edge+d*(k*1.72-3.1)-pen*i*.34
                hand.box(*v,1.08,1.64,.053,.31,'cab453',angle)
            v=a+pen*i*(width*.5-.83)
            hand.box(*v,h-.067,8.37,.18,.12,lights,angle)
        deck.box(*a,h+.36,8.77,width+1.45,.78,kerb,angle)
        deck.box(*(a+d*3.74),h*.5-.22,.38,width+.13,h+.6,mat('25292c'),angle)
        hand.box(*(a-d*4.37),h+.24,.095,width*.84,.182,'d8bc61',angle)
def rail(s,lines0,name,width,slab,structure,hand,pillars=True,root_height=-.15,barrier=True):
    rails=rail_sides(lines0,width)
    if rails is None:return
    L,U=rails
    low=np.array([0.,0.,slab])
    for i in range(1,len(L)):
        for ps in [L,U]:
            a,b=ps[i-1],ps[i]
            if max(a[2],b[2])>.12:
                structure.quad(a,b,b-low,a-low,kerb)
        if min(L[i][2],L[i-1][2])>.1:
            structure.quad(L[i-1]-low,U[i-1]-low,U[i]-low,L[i]-low,'73797b')
    if barrier:
        for side,arr in [(1,U),(-1,L)]:
            for a,b in zip(arr,arr[1:]):
                if min(a[2],b[2])<.19 or any(supports.blocked(a*(1-i)+b*i,name) for i in [.085,.5,.915]):continue
                d=np.array([0.,0.,.56])
                structure.quad(a,b,b+d,a+d,kerb)
                hand.beam(a+d,b+d,.296,.16,steel)
                hand.beam(a+d*1.76,b+d*1.76,.116,.139,steel)
            for p,d in sampleline(arr,5,.8):
                if p[2]<.19 or supports.blocked(p,name):continue
                hand.pole(*p,1.08,.064,steel,4,caps=False)
    if not pillars:return
    for p,d in sampleline(lines0,30.5,13.6):
        if p[2]<2:continue
        if -104.<p[0]<355. and any(abs(p[1]-v)<12.94 for v in (1264.,1409.6,1554.)):continue
        if name=="line" and 106.<p[0]<157.4 and 1209.<p[1]<1602.:continue
        ht=p[2]-slab
        a=atan2(d[1],d[0])
        candidates=[]
        for i in ([-.28,.28] if width>=8.6 else [0]):
            q=p[:2]+left(norm2(d[:2]))*width*i
            if supports.approved(p,q,name):candidates.append(q)
        if not candidates:continue
        structure.box(*p[:2],ht-.51,2.26,width*.87,1.16,kerb,a)
        for q in candidates:structure.pole(*q,root_height,ht-.42-root_height,.66,mat('a4a39b'),8,.81,False)
def transport(s):
    railbase=s.mesh('Transport/Rail','Stone')
    structure=s.mesh('Transport/Rail_structure','Finish')
    hand=s.mesh('Transport/Rail_details','Finish',1700)
    wheel=s.mesh('Transport/Rails','Finish',2600,False)
    tracks=[]
    for f in F:
        if f.t.get('railway') not in ('rail','monorail','subway','light_rail') or f.g.geom_type!='LineString':continue
        mon=f.t['railway']=='monorail';metro=f.t['railway']=='subway'
        underground='tunnel' in f.t or tagnum(f.t.get('layer'))<0
        for line in lines(f.g.intersection(domain)):
            if line.length<.4:continue
            z=-12.4 if underground else (8.32 if mon else 6.75 if metro else 1.04)
            if not underground and not f.t.get('bridge') and not mon and not metro and line.intersects(field):z=-7.3
            xy=subdiv(line.coords,22)
            if len(xy)<2:continue
            a=np.c_[xy,np.full(len(xy),z)]
            if not underground and (mon or metro):a[:,2]=zrail(f,a[:,0],a[:,1])
            railbase.polyline(a,0,3.86 if mon else 4.02,mat('999d9b'))
            if z>4:
                rail(s,a,'line',3.92,1.46,structure,hand,True,barrier=False)
            for ofs in (-1.25,1.25) if mon else (-.73,.73):
                wheel.polyline(a,.12,.51 if mon else .18,mat('585d62',.45,.38),ofs)
            tracks.append([f.uid,f.t['railway'],round(line.length,1),z])
    maglev.express(s)
    s.info['rail']=tracks
def roads(s):
    carfleet(s)
    items=[]
    for f in F:
        if not f.h or f.h in ['platform','proposed','bus_stop','services','elevator'] or f.g.geom_type not in ('LineString','MultiLineString'):continue
        lane,w,hub,z=basic(f)
        for c in lines(f.g.intersection(domain)):
            if c.length<.14:continue
            name=piece_id(f.c)
            if hub:name='Terminal'
            items.append((f,c,lane,w,hub,z,name))
    profiles=fit(items)
    count=0;records=[];axes=[];seen=[]
    supports.prepare(items,profiles)
    for (f,c,lanes,w,hub,z,area),axis in zip(items,profiles):
        elevated=z>.24;underground=z<0
        t=f.t;length=c.length;h=f.h
        arterial=h in HI
        major=h in ['motorway','primary','trunk']
        road=s.mesh('Roads/Surface_'+area,'Road',0,False)
        line=s.mesh('Roads/Marking_'+area,'Paint',3400,False)
        deck=s.mesh('Roads/Bridge_'+area,'Stone')
        hand=s.mesh('Roads/Guard_'+area,'Finish',2100,False)
        raised=axis[:,2].max()>.16
        covered_path=gallery(f)
        axes.append(dict(id=f.uid,xyh=axis.round(4).tolist(),w=w))
        center=axis[len(axis)//2]
        style=tint(tarmac if not underground else mat('3a4045'),R.uniform(.945,1.067))
        if h in ('footway','path','pedestrian','cycleway'):style=mat('a09d99')
        if h=='construction':style=mat('988c7a')
        if h=='service' and field.intersects(c) and not elevated:style=mat('878887',.86)
        road.polyline(axis,0,w,style)
        if raised and not covered_path:
            rail(s,axis,f.uid,w,.98 if hub else 1.28,deck,hand,pillars=True,root_height=-.22,barrier=f.uid not in ACCESS)
        if axis[:,2].min()<-.155:
            portal(deck,hand,axis,w,f.uid,seen)
        if h not in ('track','footway','cycleway','pedestrian','path','construction') and length>6:
            if f.uid not in ACCESS and (arterial or hub or elevated or field.intersects(c)):
                for sign in [-1,1]:line.polyline(axis,.024,.164,lane_color,sign*(w/2-.35))
            if lanes>1 and (arterial or hub or elevated) and f.uid not in ACCESS:
                for j in range(1,lanes):
                    off=w*(j/lanes-.5)
                    if not t.get('oneway') and j*2==lanes and not major:
                        line.polyline(axis,.024,.16,mat('e5bd54'),off)
                    else:
                        for a,b in splitline(axis,10.5,4.1,.72):
                            line.strip(vadd(a,(0,0,.028)),vadd(b,(0,0,.028)),.171,lane_color,off)
            if length>82 and arterial and not underground:
                step=33 if hub else 61 if major else 82
                for p,d in sampleline(axis,step,19.):
                    dd=norm2(d[:2]);right=-left(dd)
                    pt=p[:2]-right*(w*.5-.22 if elevated else w*.5+1.)
                    if p[2]<.015 or geot.contains(Point(pt)) or (hub and 1200<p[1]<1620) or supports.blocked(join(pt,p[2]),f.uid):continue
                    if not hub and R.random()>.64:continue
                    s.place('Traffic/CurbLamp',*pt,p[2],degrees(atan2(dd[0],dd[1])))
            if length>180 and major and not underground and (hub or f.name in ('迎宾高速','迎宾大道','迎宾高速公路')) and 1840<f.c[1]<4800 and w>8:
                u=next(iter(sampleline(axis,1000,length*.47)),None)
                if u:
                    p,d=u;s.place('Traffic/Gantry',*p,degrees(atan2(d[0],d[1])))
        if not underground and length>42 and h in HI|{'residential','unclassified','service'}:
            for p,d in sampleline(axis,R.uniform(19,41) if hub else R.uniform(66,142),R.uniform(12,28)):
                side=R.choice([-1,1])
                d2=norm2(d[:2]);pt=p[:2]-left(d2)*side*min(w*.24,w/2-1.2)
                if not elevated and (geot.contains(Point(pt)) or border.contains(Point(pt))):continue
                if hub and h=='service' and f.uid not in ACCESS:continue
                if (h=='service' or not hub) and R.random()>.44:continue
                if h=='service' and not elevated and footprints.contains(Point(pt)):continue
                # Through-traffic is illustrative, apart from the measured road geometry.
                yaw=degrees(atan2(d2[0],d2[1]))+(180 if side<0 and t.get('oneway')!='yes' else 0)
                idx=R.randint(0,9 if not major or w<8 or R.random()<.85 else 11)
                if p[2]<.025 or abs(d[2])>.029 or (idx>=10 and abs(d[2])>.012):continue
                if f.uid in ACCESS:
                    t1=pt[0]<100.
                    if any(abs(p[1]-yc)<(9 if idx>=10 else 5.5) for _,yc in kerbside.entrances('T1' if t1 else 'T2')):continue
                    if t1 and pt[0]<-84.5:continue
                    if not t1 and pt[0]>338.35:continue
                s.place('Traffic/V%02d'%idx,*pt,p[2]+.009,yaw)
        records.append(dict(id=f.uid,road=f.name,category=h,length_m=round(length,2),level=t.get('layer','0'),width_m=w,source_width='width' in t,z=round(z,3),mesh=road.name,z_min_m=round(float(axis[:,2].min()),3),z_max_m=round(float(axis[:,2].max()),3),gallery=bool(covered_path)))
        count+=1
    s.info['portal_count']=len(seen)
    s.info['trimmed_guard_elements']=supports.railcuts
    (QA/'road_graph.json').write_text(json.dumps(axes,separators=(',',':')),encoding='utf8')
    s.info['links']=records
    s.info['total_km']=round(sum(a['length_m'] for a in records)/1000,3)
    print('road km',s.info['total_km'],'segments',count,'bridges',sum(i['z']>.24 for i in records),'tunnels',sum(i['z']<0 for i in records),flush=True)
    # Widened curb decks cover the irregular drop-off lanes beneath the long canopies.
    curb=s.mesh('Roads/TerminalCurbs','Road')
    deck=s.mesh('Roads/TerminalSupports','Stone')
    marking=s.mesh('Roads/Zebra','Paint',1200)
    for x1,x2,y1,y2,zt,side in [(-96.4,-68.7,1209.,1619.,12.04,-1),(321.6,346.6,1206.,1623.,12.93,1)]:
        curb.rect((x1+x2)/2,(y1+y2)/2,zt-.048,x2-x1,y2-y1,tarmac)
        deck.box((x1+x2)/2,(y1+y2)/2,zt-.78,x2-x1,y2-y1,1.4,'a2a3a0')
        kerbside.median(s,'T1' if side==-1 else 'T2',zt)
        k=x2 if side==-1 else x1
        deck.box(k,(y1+y2)/2,zt+.48,.46,y2-y1,1.07,kerb)
    # Public parking areas away from the terminal garages
    for f in F:
        if f.t.get('amenity')!='parking' or not f.area or not 800<f.area.area<152000 or f.t.get('building') or f.area.intersects(field):continue
        if max(abs(f.c[0]),abs(f.c[1]))>5200:continue
        g=f.area.buffer(-3.4)
        if g.is_empty:continue
        sh.prepare(g)
        a,b,c,d=g.bounds
        for y in np.arange(b+1,d,15.6):
            for x in np.arange(a+1,c,3.1):
                if R.random()>.41 or not sh.contains_xy(g,x,y):continue
                s.place('Traffic/V%02d'%R.randint(0,9),x,y,-.038,R.choice([0,180]))
    transport(s)
    filter_traffic(s)
if __name__=='__main__':
    s=Scene('Access')
    roads(s);s.save()
