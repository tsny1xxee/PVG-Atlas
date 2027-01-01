"""Passenger-scale set dressing and controlled, clearance-tested crowd routes."""
from inside.core import *
from inside.counters import ribbon
from inside.structure import carpet
from random import Random
types=['PhoneGuest','Reader','Photographer']
def guest(d,f,u=0,v=0,bag=True,fit=True,rot=0.,check=False):
    kind=rng.choices(types,weights=(5,4,1))[0]+str(rng.randrange(2))
    # Avoid blocking circulation, protect an arm's reach in front.
    p=f.shift(u,v,a=rot)
    if fit and not d.can(p.shape(0,.107,.632,.606),.278):return False
    if bag and fit and not d.can(p.shape(.51,0,.428,.385),.202):bag=False
    d.at(p,kind,scale=rng.uniform(.936,1.061),check=check)
    if bag:d.at(p,'CabinSpinner'+str(rng.randrange(4)),.519,0,a=rng.randrange(-19,19))
    return True
def sit(d,f,i):
    kind=rng.choice(types[:2])+str(2+(round(f.p[1])+i*3+int(f.p[0]*2))%3)
    d.at(f,kind,(i-1.5)*.611,.044,collide=False)
    d.block(f.shape((i-1.5)*.611,.406,.453,.438),'knees',True)
def row(d,x,y,a,n=0,prob=.38,fit=True,alert=False):
    f=d.frame(x,y,a)
    area=f.shape(0,.19,3.493,1.14)
    if fit and not d.can(area,.083):return None
    f=d.add('Bench'+str(n),x,y,a,dz=.014,check=alert)
    if prob>0. and rng.random()<prob:
        seat=rng.randrange(4)
        sit(d,f,seat)
        if rng.random()<.19:sit(d,f,(seat+2)%4)
        if rng.random()<.536:
            d.at(f,'Weekender0' if seat%2 else 'CabinSpinner'+str(seat),(1.41 if seat>1 else -1.41),.72,rng.randrange(-31,31),fit=True,gap=.13)
    return f
def potted(d,p,seed=None,gap=.329):
    seed=seed if seed is not None else rng.randrange(4)
    return d.add('Ficus'+str(seed),*p,a=rng.randrange(359),fit=True,gap=gap)
def trolleys(d,x,y,a,total=4,gap=.57,fit=True):
    f=d.frame(x,y,a)
    if fit and not d.can(f.shape(0,(total-1)*.5*gap,1.39,(total-1)*gap+1.32),.185):return
    for j in range(total):
        d.at(f,'TravelTrolley0',0,j*gap)
    if total>=4:
        for k in (-1,1):
            f.line(d.m,(k*.441,-.41,.146),(k*.441,(total-1)*gap+.223,.146),.072,.151,STEEL)
        f.pole(d.m,0,(total-1)*gap+.39,0.,1.711,.041,STEEL,9)
        f.box(d.m,0,(total-1)*gap+.39,1.67,1.019,.078,.508,BLUE)
        f.sign(d,0,(total-1)*gap+.343,1.662,.954,.492,'行李车','Trolleys',ico='bag',px=77)
        d.block(f.shape(0,(total-1)*.5*gap,.976,(total-1)*gap+1.12),'trolleys',True)
def waiting(d,x,y,a=0,cols=2,rows=4,n=1,chance=.366,carp=None,spacing=2.23,pairing=False,border=True,protect=True):
    f=d.frame(x,y,a)
    w=cols*3.626+.438;l=(rows-1)*spacing+2.366
    g=f.shape(0,0,w,l)
    if protect and not d.can(g,.07):return False
    if carp is not None:carpet(d,g.intersection(d.area),carp,border)
    for i in range(cols):
        u=(i-(cols-1)/2)*3.626
        for j in range(rows):
            reverse=pairing and j%2==0
            v=spacing*(j-(rows-1)/2)+(.504 if reverse else -.504) if pairing else spacing*(j-(rows-1)/2)
            row(d,*f.xy(u,v),a+180*reverse,n,chance,not protect)
    return True
def relax(d,x,y,a,w=11.,l=8.,n=0,fit=True):
    f=d.frame(x,y,a)
    g=f.shape(0,0,w,l,r=1.34)
    if fit and not d.can(g,.102):return False
    carpet(d,g,[8,3,5,6][n])
    for i in range(2):
        for j in range(max(1,int(w/3.93))):
            pos=(j-(int(w/3.93)-1)*.5)*3.891
            v=(-1 if i else 1)*(l*.5-1.63)
            d.at(f,'Table',pos,v,dz=.017)
            for side in [-1,1]:
                d.at(f,'Lounge'+str(n),pos+side*1.092,v,90*side+(13 if i else -13),dz=.015)
    for side in [-1,1]:
        potted(d,f.xy(side*(w*.5-.653),0))
    d.reserve(g)
    d.zone(g,'综合休息区')
    CTR['relax zones']+=1
    return True
def path_person(d,p,q,kind='',speed=1.2,push=True):
    gap=np.linalg.norm(vec(q)-p)
    if gap<6:return False
    swept=LineString([p,q]).buffer(.482,quad_segs=2)
    if not d.area.contains(swept):return False
    if not hasattr(d,'_moving') or len(d.obstacles)!=d._moving_n:
        d._moving=sh.STRtree([b.area for b in d.obstacles])
        d._moving_n=len(d.obstacles)
    if len(d._moving.query(swept,predicate='intersects')):return False
    name=kind or rng.choice(types)
    fraction=rng.random()
    xy=vec(p)+(vec(q)-p)*fraction
    asset='Pace'+name
    index=CTR[asset]
    d.add(asset,*xy,-bearing(vec(q)-p),collide=False)
    ACTIVITY.append(dict(level=d.id,key=asset,idx=index,u=pair(p),v=pair(q),t=round(fraction,4),s=speed,kind='walk'))
    return True
def auto_paths(d,p,q,pitch=36,stagger=False):
    length=np.linalg.norm(vec(q)-p)
    h=(vec(q)-p)/length
    r=left(h)
    for i in np.arange(0,length-8.,pitch):
        k=(-1)**int(i/pitch)
        for j,dy in enumerate(([0.,1.142] if stagger else [0.])):
            base=vec(p)+r*dy
            start=i+1.1;stop=min(i+pitch-1.6,length-1.)
            for length0 in (stop-start,(stop-start)*.66,(stop-start)*.446):
                mid=rng.uniform(start+length0/2,stop-length0/2)
                if path_person(d,base+h*(mid-length0*k*.5),base+h*(mid+length0*k*.5),speed=round(rng.uniform(.985,1.438),3)):break
            k=-k


def refine_routes():
    """Trim moving figures after every shop, plant, post and lift has been added."""
    before=len(ACTIVITY)
    keep=[];moved=[];deleted=[]
    segments={}
    for row in ACTIVITY:
        if row['kind']=='walk':segments.setdefault(row['level'],[]).append(row)
    for lev,walkers in segments.items():
        d=FLOORS[lev]
        shapes=[ob.area for ob in d.obstacles]
        boxes=sh.STRtree(shapes)
        for item in walkers:
            p,q=item['u'],item['v']
            line=LineString([p,q]);swept=line.buffer(.483,quad_segs=4)
            hits=boxes.query(swept,predicate='intersects')
            if not len(hits) and d.area.contains(swept):continue
            free=line
            if not d.area.contains(swept):free=free.intersection(d.area.buffer(-.523,quad_segs=5))
            for i in sorted(hits):free=free.difference(shapes[i].buffer(.537,quad_segs=5))
            ok=[v for v in lines(free) if v.length>=5.95]
            if not ok:
                item['discard']=True
                deleted.append([lev,p,q]);continue
            v=max(ok,key=lambda v:v.length)
            moved.append([lev,p,q,pair(v.coords[0]),pair(v.coords[-1])])
            item['u'],item['v']=pair(v.coords[0]),pair(v.coords[-1])
            check=LineString([item['u'],item['v']]).buffer(.479,quad_segs=4)
            assert d.area.contains(check) and not len(boxes.query(check,predicate='intersects')),(lev,p,q)
    from inside import travellers
    travellers.divide(segments,deleted,moved)
    retained={}
    for a in ACTIVITY:
        if a['kind']!='walk':
            keep.append(a);continue
        if a.get('discard'):continue
        asset=a['key']
        assert len(ASSETS[asset].items)==1
        mesh=next(iter(ASSETS[asset].items.values()))
        old=S.places[mesh.name][a['idx']][:]
        p,q=vec(a['u']),vec(a['v'])
        old[:2]=pair(p+(q-p)*a['t'])
        old[3]=round(float(bearing(q-p)),4)
        new=travellers.variety(a,old,len(keep))
        entries=retained.setdefault(new,[])
        a['idx']=len(entries);entries.append(old)
        keep.append(a)
    for key,entries in retained.items():
        mesh=next(iter(ASSETS[key].items.values()))
        S.places[mesh.name]=entries
        CTR[key]=len(entries)
    ACTIVITY[:]=keep
    crossing=[]
    for floor in FLOORS.values():
        lanes=[LineString([a['u'],a['v']]) for a in keep if a['kind']=='walk' and a['level']==floor.id]
        if not lanes:continue
        hits=sh.STRtree(lanes).query(lanes,predicate='dwithin',distance=1.04)
        crossing.extend([(floor.id,int(i),int(j)) for i,j in hits.T if i<j])
    assert not crossing,crossing[:10]
    file_json(BUILD/'PeopleQA.json',dict(removed=deleted,shortened=moved,kept={k:len(v) for k,v in retained.items()},active=len(keep),crossings=crossing,clearance=1.04),True)
    print('Pedestrians',sum(map(len,retained.values())),'corrected',len(moved),'removed',len(deleted),flush=True)
