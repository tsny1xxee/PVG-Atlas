"""Geometry and continuity checks for the terminal reader, gangway and seats."""
from jetway import doc,BUILD,RDATA,OUT,mag,spans,lin
import numpy as np
from shapely.geometry import LineString,Polygon,Point
import shapely as sh
from collections import Counter
import json
def row_access(types,cabins):
    """Partition rows at occupied places and propagate access from the open aisles."""
    counts=Counter()
    by_plane={}
    for ident,plane in cabins.items():
        t=types[plane['type']]
        companions={'5D','8C'}
        occupied=set(plane['occupied'])
        seats=set()
        reachable=set()
        assert not companions&occupied
        for row in t['rows']:
            assert t['cross'][0][0]<row['s']<t['cross'][-1][0]
            names=[f"{row['n']}{letter}" for letter in row['letters']]
            row_nodes=[(x,k) for x,k in zip(row['x'],names)]+[(x,None) for x in t['aisles']]
            bank=sorted(row_nodes)
            assert len({x for x,_ in bank})==len(bank)
            seats.update(names)
            for i,(_,key) in enumerate(bank):
                if key is not None:continue
                for direction in (-1,1):
                    j=i+direction
                    while 0<=j<len(bank):
                        candidate=bank[j][1]
                        if candidate is None or candidate in occupied or candidate in companions:break
                        reachable.add(candidate)
                        j+=direction
        assert '6A' in reachable and not (reachable&(occupied|companions))
        blocked=seats-reachable-occupied-companions
        assert len(seats)==len(reachable)+len(blocked)+len(companions)+len(occupied)
        tally=dict(available=len(reachable),obstructed=len(blocked),seated=len(occupied),reserved=2)
        counts.update(tally)
        by_plane[ident]=tally
    return dict(total=dict(counts),cabins=by_plane)

def main():
    walk=doc(RDATA/'PVG_Walk.json');paths=doc(RDATA/'PVG_Boarding.json')
    byid={s['id']:s for s in walk['spots']}
    floors={f['id']:f for f in walk['floors']}
    boundaries={}
    for p in paths['paths']:
        deck=p['deck']
        if deck not in boundaries:
            lines=[]
            for line in floors[deck]['loops']:
                a=np.array(line).reshape(-1,2);lines.append(LineString(np.vstack([a,a[0]])))
            boundaries[deck]=sh.STRtree(lines)
    routes=paths['paths'];cabins=paths['cabins'];types=paths['types'];inventory=paths['inventory']
    assert len(routes)==143 and len(cabins)==103 and len(types)==7
    for field in ('id','key','flight','shot'):assert len({r[field] for r in routes})==len(routes),field
    assert len({r['group'] for r in routes})==142
    assert {r['stand'] for r in routes}==set(cabins)
    assert {b['type'] for b in cabins.values()}==set(types)
    capacity={};seats=static=0
    for stand,c in cabins.items():
        t=types[c['type']];rows=t['rows']
        assert all(len(r['x'])==len(r['letters']) and sorted(r['x'])==r['x'] for r in rows)
        assert [r['n'] for r in rows]==list(range(1,len(rows)+1))
        names={str(r['n'])+k for r in rows for k in r['letters']}
        assert len(names)==sum(len(r['x']) for r in rows)
        taken=set(c['occupied'])
        assert len(taken)==len(c['occupied']) and taken<=names
        assert {'5D','8C','6A',str(len(rows))+rows[-1]['letters'][-1]}<=names-taken
        seats+=len(names);static+=len(taken)
        capacity[c['type']]=dict(name=t['name'],rows=len(rows),seats=len(names),aisles=len(t['aisles']))
    assert seats==inventory['seats'] and static==inventory['guests'] and len(cabins)==inventory['aircraft']
    bad=[];angles=[];risers=[];km=0;necks=[]
    for p in paths['paths']:
        s=byid[p['id']]
        pts=[(np.array(r[:2]),*r[2:]) for r in p['nodes']]
        c=paths['cabins'][p['stand']];t=paths['types'][c['type']]
        assert abs(pts[0][1]-floors[p['deck']]['z'])<.001
        assert mag(np.array(c['entry'])-pts[-1][0])<.001
        assert abs(pts[-1][1]-c['sill'])<.001
        a=LineString([s['p'],pts[0][0]])
        tree=boundaries[p['deck']]
        if tree.query(a,predicate='intersects').size:bad.append([p['key'],list(a.coords)])
        ds,ax=spans(pts)
        km+=a.length
        for i,(u,v) in enumerate(zip(pts,pts[1:])):
            width0=.516 if not i else u[2]+.306
            width1=v[2]+.307
            L=mag(v[0]-u[0]);km+=L
            for side in (-1,1):
                dist=np.dot((v[0]+side*ax[i+1]*width1)-(u[0]+side*ax[i]*width0),ds[i])
                if dist<.029:necks.append([p['key'],i,round(float(dist),4)])
            n=p['steps'][i+1]
            if n:risers.append(abs(u[1]-v[1])/n)
            else:angles.append(abs(u[1]-v[1])/L)
    # The runtime solves the indoor gate -> reader leg over the walk mesh.
    # A blocked straight line needs a queue detour, not a diagonal through a desk.
    print('Direct segment detours',len(bad),[a[0] for a in bad])
    print('Corners',len(necks),necks[:12])
    print('Length',km,'rise',max(risers),'grade',max(angles))
    res=dict(paths=len(paths['paths']),stands=len(paths['cabins']),types=len(paths['types']),length_m=km,
             direct_segment_detours=bad,folds=necks,highest_riser=max(risers),max_grade=max(angles),
             inventory=inventory,by_type=capacity,readers=len({r['group'] for r in routes}),
             routes_by_terminal=dict(Counter(p['id'].split('_')[0] for p in routes)))
    res['access']=row_access(types,cabins)
    assert sum(res['access']['total'].values())==seats
    assert '6K' not in cabins[next(p['stand'] for p in routes if p['key']=='10')]['occupied']
    print('Seat access',res['access']['total'])
    assert not necks and max(risers)<=.18 and max(angles)<=.181,res
    (BUILD/'BoardingProof.json').write_text(json.dumps(res,indent=2),'utf8')
if __name__=='__main__':main()
