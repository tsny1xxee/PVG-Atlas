"""Extract a physical centre-space collision mesh and prove connectivity of public destinations."""
from inside.core import *
from collections import deque
from shapely.geometry import mapping
BODY=.292
WALKFILE=RDATA/'PVG_Walk.json'
def nodes(g):
    return sorted([p for p in polys(g) if p.area>.368],key=lambda p:-p.area)
def simplify(d):
    shape=d.area
    # precision before union avoids spurious paths down abutting wall edges
    solid=merged([b.area for b in d.obstacles])
    free=trimgeo(sh.difference(shape,solid,grid_size=.001),.001)
    pad=free.buffer(-BODY,quad_segs=3).simplify(.012)
    return nodes(pad)
def ring(o):
    return np.round(np.asarray(o.coords)[:-1].astype(float),3).ravel().tolist()
def rings(p):
    return [ring(o) for o in [p.exterior,*p.interiors]]
def to_plan(g):
    return [r for p in polys(g) for r in rings(p)]
def resolve_ids():
    used=set()
    for mark in LOCATIONS:
        key=mark['id']
        if key=='Start':number=100
        elif key=='EastStart':number=101
        elif key.startswith('view') and key[4:].isdigit():number=110+int(key[4:])
        else:continue
        assert number not in used,number
        used.add(number);mark['shot']=number
    for num,mark in enumerate(LOCATIONS):
        if 'shot' not in mark:mark['shot']=1000+num
    LOCATIONS.sort(key=lambda x:(x['shot']))
def approach(d,t):
    # Face the entrance from an unobstructed, accessible point. Never snap through
    # a shopfront divider to the nearer point around the back of the same shop.
    if '_approach' not in t:return
    x,y,a,ideal=t.pop('_approach')
    p=d.frame(x,y,a)
    options=sorted([(u*u*.649+(dep-ideal)**2,dep,u)
                 for dep in (ideal,ideal-.612,ideal+.642,ideal-1.341,ideal-2.147,ideal-2.797,1.636,1.081)
                 for u in (0,-.941,.941,-1.761,1.761,-2.903,2.903,-3.686,3.686)])
    for offset in [.612,1.296]:
        anchor=Point(p.xy(0,-offset))
        for ref in d.tree.query(anchor,predicate='within'):
            for _,depth,u in options:
                q=p.xy(u,-depth)
                if not d.centres[ref].contains(Point(q)):continue
                if not d.major[ref].contains(LineString([q,anchor.coords[0]])):continue
                t['p']=pair(q)
                t['yaw']=round(-a-np.degrees(np.arctan2(u,depth+.312)),3)
                t['pitch']=round(np.degrees(np.arctan2(.226,depth)),3)
                t['fov']=87 if depth>=4.39 else 93
                return
def navigation(check=True):
    if 'S13' in FLOORS and 'T11' in FLOORS:
        from inside.schedule import verify
        verify(LOCATIONS)
    floor_dict={};corrections=[];destinations={}
    for key,d in FLOORS.items():
        d.components=segments=simplify(d)
        assert len(segments),key
        # Don't admit isolated pockets behind counters or between nested shopfronts.
        d.major=[p for p in segments if p.area>17.6]
        if not d.major:d.major=[segments[0]]
        d.centres=[p.buffer(-.061,quad_segs=2) for p in d.major]
        d.tree=sh.STRtree(d.centres)
        for p in d.major:sh.prepare(p)
    from inside import seating
    seating.assign()
    if 'T1B' in FLOORS:
        from inside import metro
        metro.finish()
    resolve_ids()
    def snap(level,pt,id):
        d=FLOORS[level];src=Point(pt)
        index=int(d.tree.nearest(src))
        tgt=nearest_points(src,d.centres[index])[1]
        gap=src.distance(tgt)
        if gap>.016:corrections.append([level,id,round(gap,3),pair(pt),pair(tgt.coords[0])])
        return pair(tgt.coords[0]),(level,index)
    graph=collections.defaultdict(set)
    anchor={}
    for i,t in enumerate(LINKS):
        t['p'],source=snap(t['src'],t['p'],'departure '+t['title'])
        t['q'],target=snap(t['dst'],t['q'],'landing '+t['title'])
        graph[source].add(target)
        anchor[(i,'p')]=source;anchor[(i,'q')]=target
    nodes_by_loc={}
    for t in LOCATIONS:
        approach(FLOORS[t['level']],t)
        t['p'],node=snap(t['level'],t['p'],t['id'])
        t['h']=float(t.get('h',EYE))
        if t['id'] in nodes_by_loc:raise ValueError(t['id'])
        nodes_by_loc[t['id']]=node
        destinations.setdefault(node,[]).append(t['id'])
    # Describe repeated facilities relative to the closest passenger landmark on
    # the same connected part of the floor, not the other side of a divider.
    refs=collections.defaultdict(list)
    for t in LOCATIONS:
        if t['type'] in ['gate','door','exit','belt','transit','island','arrivegate']:
            name=t['title'].split(' 登机口')[0].replace(' 号行李转盘','号转盘').replace(' 号出发门','号门').replace(' 号门 · 地面交通','号门').replace(' 号口到达','号口')
            name=name.split(' · ')[-1].removeprefix('近')
            if t['type']=='gate' and name.isdigit():name+='号登机口'
            refs[nodes_by_loc[t['id']]].append((name,vec(t['p'])))
    for t in LOCATIONS:
        if t['type'] in ['eat','shop','care','baggage','wc','desk']:
            q=vec(t['p']); group=refs[nodes_by_loc[t['id']]]
            if group:
                a,label=min((np.linalg.norm(q-p),u) for u,p in group)
                if a<105 and len(label)<10:t['title']+=' · 近'+label
    def flood(src,g):
        out={src};todo=deque([src])
        while todo:
            for b in g[todo.popleft()]:
                if b not in out:todo.append(b);out.add(b)
        return out
    root=nodes_by_loc.get('Start',(next(iter(FLOORS)),0))
    reached=flood(root,graph)
    rev=collections.defaultdict(set)
    for s,ends in graph.items():
        for b in ends:rev[b].add(s)
    returned=flood(root,rev)
    orphans=[key for key,n in nodes_by_loc.items() if n not in reached or n not in returned]
    dead=[(n,LINKS[n]['src'],LINKS[n]['title']) for (n,k),m in anchor.items() if k=='p' and (m not in reached or anchor[n,'q'] not in returned)]
    summary=[];zones=[];outlines=[];debug={}
    for key,d in FLOORS.items():
        spaces=[]
        for g,title in d.spaces:
            spaces.append([title,*[round(n,3) for n in g.bounds]])
        allowed=[];result=[]
        for j,p in enumerate(d.major):
            node=(key,j);valid=node in reached and node in returned
            include=valid or not check
            if include:allowed.append(p)
            if p.area>65. or node in destinations:
                result.append([j,round(p.area,2),valid,pair(p.centroid.coords[0]),destinations.get(node,[])])
        paths=[]
        for p in allowed:paths.extend(rings(p))
        walkable=sum(p.area for p in allowed)
        summary.append(dict(key=key,z=d.z,area=round(d.area.area,2),free=round(walkable,2),collision_items=len(d.obstacles),components=result))
        d.valid=allowed
        seats=[]
        if d.seats:
            arr=np.asarray(d.seats)
            indices=np.zeros(len(arr),bool)
            for p in d.valid:indices |= sh.contains_xy(p,arr[:,0],arr[:,1])
            seats=arr[indices].tolist()
            CTR['Available chairs']-=len(d.seats)-len(seats)
        floor_dict[key]=dict(id=key,title=d.title,z=d.z,city=d.city,loops=paths,zones=spaces,seats=seats,
                             outer=to_plan(d.area.simplify(.087)),bounds=[round(n,2) for n in d.area.bounds])
        print(key,'clearance',round(walkable),'m²','accessible',len(allowed),'large cells',[(j,round(s),v) for j,s,v,_,_ in result[:5]],flush=True)
        debug[key]=dict(holes=to_plan(merged(d.holes)),barriers=[[b.tag,to_plan(b.area)] for b in d.obstacles])
    report=dict(body=BODY,floors=summary,destinationCount=len(LOCATIONS),unreachable=orphans,dead_links=dead,
        collisionCorrections=sorted(corrections,key=lambda x:-x[2]),overlaps=CONFLICTS,inventory=dict(CTR))
    file_json(BUILD/'Barriers.json',debug)
    file_json(BUILD/'WalkQA.json',report,True)
    file_json(BUILD/'Index.json',LOCATIONS,True)
    file_json(BUILD/'Links.json',LINKS,True)
    print('Walk links',len(LINKS),'places',len(LOCATIONS),'not connected',len(orphans),orphans[:9],'dead',len(dead),'overlap',len(CONFLICTS),'max correction',report['collisionCorrections'][:4],flush=True)
    if check:assert not orphans and not dead,(orphans[:10],dead[:10])
    file_json(WALKFILE,dict(version=2,eye=EYE,radius=BODY,floors=list(floor_dict.values()),portals=LINKS,spots=LOCATIONS,
            belts=TRACKS,emitters=LIGHTS,motion=ACTIVITY))
def generate():
    for wav in (DATA/'Passenger').glob('*.wav'):
        out=RDATA/wav.name
        if not out.exists() or wav.read_bytes()!=out.read_bytes():out.write_bytes(wav.read_bytes())
    S.info.update(inside=2,spaces=list(FLOORS.keys()),eye=EYE,body=BODY,units='m',collision='PVGAtlas/Content/PassengerData/PVG_Walk.json')
    from inside import board,layout
    board.publish()
    layout.finish()
    S.save()

