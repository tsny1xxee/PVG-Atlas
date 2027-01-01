"""Map parking leads to contact positions and select a repeatable illustrative occupancy."""
from fleet import *
from satellites import PLATE
from shapely.ops import nearest_points
from dataclasses import dataclass
from scipy.spatial import cKDTree
RANDOM=83308
WEST=['AC_C919_MU']*7+['AC_B738_CA']
WEST_L=['AC_A359_MU']*6+['AC_B789_FM']*5+['AC_A359_AF']*2
EAST=['AC_A20N_9C']*3+['AC_A21N_CZ']*4+['AC_B738_CA']*4
EAST_L=['AC_A333_CA']*4+['AC_B789_HO']*4
AIRLINES=WEST+EAST
LONGHAUL=WEST_L+EAST_L
GATES={}
for p in aero['gate']:
    t=min(terms,key=lambda j:terms[j].area.distance(p.g))
    nums=list(map(int,re.findall(r'\d+',p.ref)))
    for k in range(nums[0],nums[-1]+1):GATES[k]=(t,p)
assert len(GATES)==160
WALL={'T1':box(-323.5,725.7,-286.5,2099.7),'T2':sh.union_all([box(563.86,693.4,604.86,2097.4),box(551.76,693.4,616.96,804.9),box(551.76,1985.9,616.96,2097.4)]),
      'S1':PLATE.buffer(-1.4,join_style=2),'S2':PLATE.buffer(-1.4,join_style=2)}
TERMINAL=sh.union_all([*WALL.values(),box(-232.,1213,-103.,1615),box(353.5,1207,491.5,1621),box(493.,1256.,553.,1562.),box(-289,1215,-216,1269),box(-289,1550,-216,1604),box(518,1146,565,1226)])
paved=sh.from_wkb((QA/'paved.wkb').read_bytes())
taxi=sh.from_wkb((QA/'taxilane.wkb').read_bytes())
airside=sh.from_wkb((QA/'hardstand.wkb').read_bytes())
obstacles=sh.from_wkb((QA/'building_footprint.wkb').read_bytes()).union(TERMINAL).union(T3.area)
clear=obstacles.buffer(2.)
for q in (clear,paved,taxi,TERMINAL,airside):sh.prepare(q)
# Small named sections with their first unnumbered continuation between the aircraft and the labelled lead.
extensions={170:'w1122589939',171:'w1122589938',172:'w1122589937',173:'w1122589936',176:'w1122589933'}
branches=[(107,108),(109,110),(111,112),(126,127),(129,130),(158,159),(181,182)]
@dataclass
class Bay:
    ref:str
    source:str
    site:str
    p:np.ndarray                 # aircraft nose in world coordinates
    out:np.ndarray               # nose to tail
    marked:bool=True
    marker:str=''
    fixed:str=''
    anchor:np.ndarray=None
    pivot:np.ndarray=None
    key:str=''
    occupied:bool=False
    hull:object=None
    big:bool=False
    @property
    def id(self):return int(re.match(r'\d+',self.ref)[0]) if self.ref[0].isdigit() else 0
    @property
    def right(self):return left(self.out)
    @property
    def heading(self):return degrees(atan2(-self.out[0],-self.out[1]))
    @property
    def aircraft(self):return profiles[records[self.key]['type']]
    @property
    def contact(self):return self.site in WALL
    def spot(self,x,y):return self.p+self.right*x+self.out*y
    @property
    def origin(self):return self.spot(0,self.aircraft['length']*.5)
    @property
    def door(self):
        loc=records[self.key]['sockets_local_m']['SOCKET_L1_THRESHOLD']
        return fromlocal(loc,self.origin,self.heading)
    @property
    def sill(self):return records[self.key]['sockets_local_m']['SOCKET_L1_THRESHOLD'][2]+render_height(self.key)
def snap(g,q):
    return np.asarray(nearest_points(g.boundary,Point(q))[0].coords[0])
def contact(f,i):
    site,gate=GATES[i];wall=WALL[site]
    src=index[extensions[i]] if i in extensions else f
    pos=np.asarray(src.g.coords)
    if wall.distance(Point(pos[0]))>wall.distance(Point(pos[-1])):pos=pos[::-1]
    p=pos[0];out=norm2(pos[1]-p)
    if min(abs(out))<.033:out=np.sign(out)*np.round(np.abs(out))
    # Stand guides and stop marks are represented separately. The nose rests slightly before the line endpoint.
    p=p+out*(2.05 if site=='T1' and out[0]<-.98 else 1.27)
    bay=Bay(f.ref,src.uid,site,p,out,marker=gate.uid,fixed=site+'_'+f.ref)
    for a,b in branches:
        if i in [a,b]:bay.fixed=site+'_'+str(a)+'_'+str(b)
    offset=28. if i in range(6,25) or site=='T2' and out[0]>.98 or i in range(113,124) or i in range(166,176) else 21.8
    q=bay.spot(-offset,-2.25)
    if site[0]=='T' and np.linalg.norm(gate.c-q)<15 and np.dot(gate.c-p,bay.right)<-15:
        q=gate.c*.79+q*.21
    if wall.distance(Point(q))<9.:
        close=snap(wall,q);q=close+norm2(q-close)*9.5
    bay.pivot=q
    hint=(q*.68+gate.c*.32) if site[0]=='S' else q
    bay.anchor=snap(wall,hint)
    return bay
def remote(f):
    n=int(re.match(r'^\d+',f.ref)[0])
    if f.g.geom_type=='Point':return Bay(f.ref,f.uid,'CargoWest',f.c+np.array([4.2,0.]),np.array([1.,0.]))
    pos=np.array(f.g.coords)
    if 401<=n<=407:rev=pos[0,0]<pos[-1,0]
    elif 408<=n<=415:rev=pos[0,0]>pos[-1,0]
    elif 621<=n<=626:rev=pos[0,0]>pos[-1,0]
    else:rev=True
    if rev:pos=pos[::-1]
    out=norm2(pos[1]-pos[0])
    if min(abs(out))<.066:out=np.round(out)
    site='StandWest' if n<300 else 'StandNorth' if n<400 else 'StandSouth' if n<500 else 'StandSatellite' if n<600 else 'CargoEast' if n<700 else 'StandEast'
    return Bay(f.ref,f.uid,site,pos[0]+out*2.6,out)
def all_bays():
    contact_bays=[];remote_bays=[];odd=[]
    for f in sorted(aero['parking_position'],key=lambda f:f.ref):
        if not f.ref:continue
        n=int(re.match(r'^\d+',f.ref)[0])
        if n in GATES:contact_bays.append(contact(f,n))
        elif n not in (513,514) or f.ref[-1].isdigit():remote_bays.append(remote(f))
    for f in aero['parking_position']:
        if f.ref or f.g.geom_type!='LineString' or f.g.length<30:continue
        for a in [np.array(f.g.coords),np.array(f.g.coords)[::-1]]:
            x,y=a[0]
            if (34<x<53 and -137<y<119) or (202<x<230 and -132<y<130) or (855<x<897 and -1020<y<115) or (-632<x<-595 and -342<y<135):
                d=norm2(a[1]-a[0])
                if abs(d[0])<.91 or (x>500 or 0<x<100) and d[0]>0 or (x<0 or 100<x<300) and d[0]<0:continue
                if any(np.linalg.norm(b.p-a[0])<24 for b in remote_bays+odd):continue
                odd.append(Bay('U'+f.uid[1:],f.uid,'StandSatellite',a[0]+d*2.1,np.round(d),False))
    # Additional paved areas identified in the dated raster. No fictitious gate numbers.
    # 9 SW and 4 east in the public AD 2.20 remote apron inventory. Coordinates are estimates.
    for k,(name,centres,direction) in enumerate([
        ('WestCargoNorth',[(-1864.,y) for y in np.arange(2071.,3000,78.)],[1.,0.]),
        ('EastRemote',[(2023.,y) for y in np.arange(-1780.,-1470.,80.)],[1.,0.]),
        ('SouthwestRemote',[(-725.,y) for y in np.arange(-2823.,-2395.,76.)],[1.,0.]),
        ('SouthwestRemote',[(-897.,y) for y in np.arange(-2811.,-2585.,76.)],[1.,0.])]):
        for j,(x,y) in enumerate(centres):
            if k==0 and j==4:y=2358.
            if k==0 and j==3:y=2286.
            if k==0 and j==2:y=2215.
            odd.append(Bay('P%d_%d'%(k,j),name,name,np.array([x,y]),np.array(direction),False))
    for a,b in branches:
        p,q=[next(u for u in contact_bays if u.id==j) for j in (a,b)]
        v=snap(WALL[p.site],(p.anchor+q.anchor)*.5)
        p.anchor=v;q.anchor=v
    # Separate the jambs along the facade at mapped corner gates; a perpendicular nearest-point
    # projection alone would place several entries exactly on the same corner.
    jambs={50:(560.4,2097.4),52:(551.76,2090.2),53:(608.,2097.4),55:(616.96,2087.2),
           93:(616.96,701.6),95:(608.1,693.4),94:(551.76,705.5),96:(559.25,693.4),
           126:(-325.,-924.9),127:(-325.,-924.9),128:(-314.2,-939.4),
           157:(564.5,-924.),158:(575.9,-939.5),159:(575.9,-939.5),
           160:(591.9,-939.),161:(602.3,-939.),162:(605.,-927.9),163:(605.,-907.1),
           178:(605.,24.6),179:(597.2,33.8),180:(585.35,33.8)}
    for b in contact_bays:
        if b.id in jambs:b.anchor=snap(WALL[b.site],jambs[b.id])
    return contact_bays+remote_bays+odd
def layout():
    bays=all_bays()
    branch=[LineString([b.anchor,b.pivot]).buffer(2.78) for b in bays if b.contact]
    fixed=sh.union_all(branch)
    big_ids=set(range(6,25))|set(range(57,92,2))|set(range(113,123))|{129,131,132,133,134,135,136,137,138,139,140,148,149,150,151,152,153,154,155,156,166,167,168,169,170,173,174,175,189,190}
    r=random.Random(RANDOM)
    blocked=[];hulls=[]
    no=[]
    planned={6:'AC_A359_MU',7:'AC_B789_FM',8:'AC_C919_MU',12:'AC_A359_AF',14:'AC_B789_FM',16:'AC_A359_MU',17:'AC_C919_MU',19:'AC_A359_MU',21:'AC_C919_MU',22:'AC_B789_FM',23:'AC_A359_AF',24:'AC_C919_MU',51:'AC_A20N_9C',55:'AC_A21N_CZ',57:'AC_B789_HO',65:'AC_A333_CA',71:'AC_B789_HO',73:'AC_A333_CA',75:'AC_A21N_CZ',77:'AC_B738_CA',79:'AC_B789_HO',87:'AC_A333_CA',113:'AC_A359_MU',115:'AC_C919_MU',117:'AC_A359_MU',118:'AC_B789_FM',119:'AC_C919_MU',121:'AC_A359_MU',122:'AC_B789_FM',148:'AC_A333_CA',152:'AC_B789_HO',154:'AC_A333_CA',166:'AC_B789_HO',169:'AC_A333_CA',173:'AC_A21N_CZ',175:'AC_A333_CA'}
    for b in bays:
        i=b.id
        if b.contact:
            west=b.site[-1]=='1';usebig=i in big_ids
            group=WEST if west else EAST
            long=WEST_L if west else EAST_L
            opts=[planned[i]] if i in planned else []
            occ=i in planned or (r.random()<.59 and i not in [9,15,20,63,69,81,116,120,168])
        else:
            usebig=(b.site in ['CargoWest','WestCargoNorth','EastRemote','SouthwestRemote'] or i in [204,205,206,207,208,209,210,211,411,412,413,414,415,416,417,418,509,510,511,513,514,515,557,558,611,612,613,614,615,616,617,618,619,620,806,807,808,809,810,811,814])
            group=AIRLINES;long=['AC_B77F_CK']*10+['AC_A333_CA'] if b.site.startswith('Cargo') or b.site=='WestCargoNorth' else LONGHAUL
            occ=r.random()<(.49 if b.site.startswith('Cargo') else .38)
            if b.ref in ('301','303','305','P1_0','P1_2','P0_2','P0_10','P3_1','P3_2'):occ=True
            opts=[]
        large=r.choice(long);small=r.choice(group)
        if usebig and not opts and r.random()<(.70 if b.contact else .82):opts.append(large)
        if not opts:opts.append(small)
        opts+=[small,'AC_A20N_9C']
        b.big=usebig
        for key in dict.fromkeys(opts):
            b.key=key
            if not occ:break
            hull=outline(key,b.origin,b.heading)
            if any(hull.distance(u)<4.2 for u in hulls):continue
            if clear.intersects(hull) or hull.distance(fixed)<2.45:continue
            if hull.intersection(taxi).area>.04:continue
            # A wing tip may overhang the shoulder. Wheels and the fuselage stay over pavement.
            if hull.difference(paved).area>min(hull.area*.015,7):continue
            b.hull=hull;hulls.append(hull);b.occupied=True;break
        if occ and not b.occupied:no.append(b.ref)
    print('Deferred',len(no),' '.join(no))
    return bays
def constraints(bays):
    contacts=[b for b in bays if b.contact]
    print('contact',len(contacts),'fixed',len({b.fixed for b in contacts}),'other',len(bays)-len(contacts))
    print('occupied',sum(p.occupied for p in bays),collections.Counter(b.site for b in bays if b.occupied),collections.Counter(b.key for b in bays if b.occupied))
    print('shortest & longest spans',*[np.percentile([np.linalg.norm(getattr(p,k)-p.pivot) for p in contacts],[0,50,100]).round(1) for k in ['anchor','door']])
    def links(b):
        return LineString([b.anchor,b.pivot,b.door if b.occupied else b.spot(-9.2,5.1)])
    collisions=[];cross=[];all_planes=[q for q in bays if q.occupied]
    for b in contacts:
        m=links(b)
        for q in all_planes:
            if b!=q and m.distance(q.hull)<2.09:collisions.append((b.ref,q.ref))
        for k in contacts:
            if b.id<k.id and b.fixed!=k.fixed and m.distance(links(k))<4.4:cross.append((b.ref,k.ref,round(m.distance(links(k)),1)))
    print('aircraft crossings',collisions,'bridge crossings',cross)
    print('lowest separation',round(min(q.hull.distance(r.hull) for q in all_planes for r in all_planes if q!=r),2))
    return collisions,cross
if __name__=='__main__':
    bays=layout();constraints(bays)
