"""Derive usable seats from the placed chair models, after laying out all obstacles."""
from inside.core import *
def register(d,f,asset):
    if not hasattr(d,'_seats'):d._seats=[]
    row=asset.startswith('Bench')
    for u in ((-.9165,-.3055,.3055,.9165) if row else (0.,)):
        # Ground approach, then eye above the free cushion. The body stays on its accessible island.
        d._seats.append([*f.xy(u,.819 if row else .956),*f.xy(u,.051 if row else .072),1.187 if row else 1.146])
def available(d):
    records=np.array(getattr(d,'_seats',[]))
    if not len(records):return []
    x,y=records[:,0],records[:,1]
    ok=np.zeros(len(x),bool)
    for p in d.major:ok |= sh.contains_xy(p,x,y)
    records=records[ok]
    if not len(records):return []
    # The collision radius covers the path to the front edge. Also exclude feet
    # of seated people, baggage and any other geometry very close to this chair.
    tests=sh.points(records[:,2:4]*.4+records[:,0:2]*.6)
    tree=sh.STRtree([b.area for b in d.obstacles])
    hit=tree.query(tests,predicate="dwithin",distance=.143)
    keep=np.ones(len(records),bool)
    keep[hit[0]]=False
    seats=records[keep].round(4)
    CTR['Available chairs']+=len(seats)
    return seats.tolist()
def assign():
    targets=[('T1_9','SitT1','9 · 临窗候机'),('T2_C77','SitT2','C77 · 候机座席'),
             ('S1_H105','SitS1','H105 · 候机座席'),('S2_G171','SitS2','G171 · 候机座席')]
    result={}
    for k,d in FLOORS.items():
        d.seats=available(d)
        result[k]=len(d.seats)
    for gate,identifier,label in targets:
        ref=next((t for t in LOCATIONS if t['id']==gate),None)
        if not ref:continue
        d=FLOORS[ref['level']]
        base=vec(ref['p'])
        goal=(-1. if base[0]<0 else 1.)
        candidates=[]
        inside=next((p for p in d.major if p.contains(Point(base))),None)
        sight=sh.STRtree([block.area for block in d.obstacles if
            block.tag.startswith(('Bench','Reader','Phone','Photographer','Ficus','Lounge','Totem','Fids','Wheelchair','Bistro')) or
            block.tag in ('knees','Boarding','Wall','Gate','Privacy suite')])
        for a,b,x,y,h in d.seats:
            dist=float(np.linalg.norm(vec(a,b)-base))
            if dist>96.:continue
            if inside and not inside.contains(Point(a,b)):continue
            forward=vec(a-x,b-y);forward/=np.linalg.norm(forward)
            score=dist+(1.-goal*forward[0])*26.
            eye=vec(a,b)
            side=left(forward)
            # A seat in the first row sees the glass, without another row of
            # chairs or a line of waiting passengers in front.
            for z,weight in [(1.84,59.),(4.6,37.),(8.44,10.)]:
                g=Polygon([eye+.402*side,eye+forward*z+side*(.404+.285*z),
                    eye+forward*z-side*(.404+.285*z),eye-.402*side])
                if len(sight.query(g,predicate='intersects')):score+=weight
            if inside and not inside.contains(Point(eye+forward*1.18)):score+=21.
            candidates.append((score,a,b,x,y,h))
        assert candidates,(gate,'no open seats')
        _,a,b,x,y,h=min(candidates)
        d.mark(identifier,label,a,b,bearing(vec(x-a,y-b)),'rest',-22.176,0.,89.)
        result[identifier]=[a,b,x,y,h]
    file_json(BUILD/'Seats.json',result,True)
