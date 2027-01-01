"""Fit continuous vertical profiles on the OSM graph. All heights except local facade anchors
are design estimates. The optimization controls rendering geometry, not engineering clearance.
"""
from site_pvg import *
import osqp
import scipy.sparse as sp
from scipy.spatial import cKDTree
from shapely.strtree import STRtree
from collections import defaultdict

CURB={'w204306701','w332394478','w332394480','w864112881','w1290378291'}
WALK={'footway','cycleway','steps','path','pedestrian'}
GND=.073
def zrail(way,x,y):
    # Preserve the surveyed plan of the covered rail crossing. Set the station
    # soffit above the pedestrian hall, tapering to the outer guideway.
    hall=np.clip((y-995.)/183.,0.,1.)*np.clip((1888.-y)/239.,0.,1.)*np.clip((84.-np.abs(x-132.))/26.,0.,1.)
    if way.t.get('railway')=='monorail':
        base=8.32+6.*np.clip((y-2250)/160,0,1)
        return base+4.192*hall+4.96*np.clip(1.-np.maximum(0.,np.abs(y-5196.)-39.)/197.,0,1)
    return 6.75+5.762*hall+6.13*np.clip((y-2342.)/266.,0,1)
def gallery(f):
    return f.h=='footway' and f.t.get('covered')=='yes' and -126.<f.c[0]<380. and 1160.<f.c[1]<1690.
def split_axis(p,z):
    d=np.linalg.norm(np.diff(p,axis=0),axis=1)
    out=[p[0]]
    for i,v in enumerate(d):
        if v<.005:continue
        n=ceil(v/(10. if z>.24 or z<0 else 16.))
        out.extend(p[i]+j/n*(p[i+1]-p[i]) for j in range(1,n+1))
    return np.array(out)
def graph(items):
    if not (QA/'roadnodes.json').exists():
        from roadnodes import build
        build()
    membership=json.loads((QA/'roadnodes.json').read_text('utf8'))
    vertices={};ids=[];chains=[];all_types=[];positions=[]
    for i,(f,c,lanes,w,hub,z,area) in enumerate(items):
        q=split_axis(np.asarray(c.coords),z);chains.append(q)
        original={tuple(np.round(p,4)):n for p,n in zip(f.g.coords,membership[f.uid])}
        group=int(gallery(f))
        row=[]
        for j,xy in enumerate(q):
            m=original.get(tuple(np.round(xy,4)))
            k=(m,group) if m is not None else ('sample',i,j)
            if k not in vertices:
                vertices[k]=len(positions)
                positions.append(xy);all_types.append([])
            number=vertices[k]
            row.append(number)
            all_types[number].append((i,j))
        ids.append(np.asarray(row))
    return chains,ids,np.array(positions),all_types
def crosscheck(items,chains,ids,positions):
    geo=[LineString(q) for q in chains]
    dist=[np.r_[0.,np.linalg.norm(np.diff(a,axis=0),axis=1).cumsum()] for a in chains]
    tree=STRtree(geo)
    def interval(i,xy):
        x=geo[i].project(Point(xy))
        j=max(0,min(len(chains[i])-2,np.searchsorted(dist[i],x)-1))
        alpha=(x-dist[i][j])/(dist[i][j+1]-dist[i][j])
        dr=(chains[i][j+1]-chains[i][j])/(dist[i][j+1]-dist[i][j])
        return [(ids[i][j],1.-alpha),(ids[i][j+1],alpha)],dr
    pairs=tree.query(geo,predicate='intersects')
    output=[];atgrade=set()
    for i,j in pairs.T:
        if i>=j:continue
        u,v=items[i],items[j]
        surface=0<u[5]<.2 and 0<v[5]<.2
        for p in parts(geo[i].intersection(geo[j]),'Point'):
            xy=np.array(p.coords[0]);p1,d1=interval(i,xy);p2,d2=interval(j,xy)
            if {a for a,k in p1 if k>.9999}&{a for a,k in p2 if k>.9999}:continue
            if u[0].h in WALK or v[0].h in WALK:continue
            if surface:
                atgrade.update(a for a,w in p1+p2 if w>.0005)
                continue
            if abs(d1@d2)>.999 and u[0].h==v[0].h:continue
            z1,z2=u[5],v[5]
            # A service bridge in the expressway approaches may have no layer tag.
            if abs(z1-z2)<.1:
                if '出发层' in v[0].name:z2+=1.
                if '下匝道' in u[0].name:z1-=1.
                if '南纬八路上' in v[0].name:z2-=1.
            if z1>=z2:hi,lo,h,l=i,j,p1,p2
            else:hi,lo,h,l=j,i,p2,p1
            # Include a tolerance for the thickness of the deck and the grade across its width.
            gap=6.24 if max(u[3],v[3])>=8.5 else 5.78
            if min(u[5],v[5])<0:gap=5.55
            output.append((int(hi),int(lo),xy,h,l,gap))
    return output,atgrade
def fit(items):
    chains,ids,positions,incident=graph(items)
    n=len(positions)
    crosses,atgrade=crosscheck(items,chains,ids,positions)
    heights=np.array([13.59 if gallery(row[0]) else (1.07 if row[0].h in WALK and row[1].length<80 and row[5]>.2 else row[5]) for row in items])
    deck=(heights<0.)|(heights>.20)
    deck_nodes=np.unique(np.concatenate([a for q,a in zip(deck,ids) if q]))
    # Optimise the elevated graph and a 146 m approach along any adjacent surface road.
    can_move=np.zeros(n,bool);can_move[deck_nodes]=True
    for k,ii in enumerate(ids):
        if deck[k] or not can_move[ii].any():continue
        distances=np.r_[0,np.linalg.norm(np.diff(chains[k],axis=0),axis=1).cumsum()]
        q=np.flatnonzero(np.isin(ii,deck_nodes))
        for j in q:can_move[ii[np.abs(distances-distances[j])<146]]=True
    descent=np.zeros(n,bool)
    for k,ii in enumerate(ids):
        if deck[k] or not can_move[ii].any():continue
        distances=np.r_[0,np.linalg.norm(np.diff(chains[k],axis=0),axis=1).cumsum()]
        near=np.flatnonzero(can_move[ii])
        for j in near:
            if any(heights[u]<0 for u,m in incident[ii[j]]):
                descent[ii[np.abs(distances-distances[j])<102.]]=True
    # Keep the horizontal edges fixed, with one height per shared OSM node.
    movable=np.flatnonzero(can_move)
    change=np.full(n,-1,int);change[movable]=np.arange(len(movable))
    ni=len(movable)
    xs=[];ys=[];vs=[];values=[]
    axs=[];ays=[];avs=[];low=[];high=[]
    def addrow(row,val,weight=1.):
        k=len(values)
        for i,w in row:
            if i==-1:val-=w*GND
            elif abs(w)>1.e-10:xs.append(k);ys.append(i);vs.append(weight*w)
        values.append(val*weight)
    def bound(row,a,b):
        k=len(low)
        for i,w in row:
            if i==-1:a-=w*GND;b-=w*GND
            elif abs(w)>1.e-10:axs.append(k);ays.append(i);avs.append(w)
        low.append(a);high.append(b)
    for v in movable:
        xyz=positions[v];x,y=xyz
        data=incident[v]
        levels=[heights[i] for i,j in data]
        above=max(levels)>.20
        below=min(levels)<0.
        is_surface=any(.0<z<.2 for z in levels)
        goal=np.mean([min(19.7,z) for z in levels])
        ordinary=not (above or below)
        if is_surface:goal=GND
        if is_surface or ordinary:
            lo=-6.46 if descent[v] else GND
            hi=6.85 if above or not descent[v] else .073
            # Ground-level vehicle lanes along the forecourts are below two other decks.
            if -220<x<370 and 860<y<1660 and not above:hi=.073
        elif below:lo=-16.;hi=GND
        else:lo=GND;hi=30.
        weight=(.79 if descent[v] else 2.43) if is_surface else (.52 if below else .27)
        for i,j in data:
            f=items[i][0]
            if f.uid in ('w470460686','w1087835912') and 1221.<y<1591.:
                hi=min(hi,2.052);goal=1.986
            if f.uid in CURB:
                lo=hi=12.04 if x<110 else 12.93
            if gallery(f):
                lo=hi=13.59
            if f.uid in ('w1088993527','w1523942454','w89504925','w470455778','w470455773','w470455774','w88609556','w88609557') and 107.<x<159. and (970.<y<1040. or 1960.<y<2220.):
                lo=max(lo,14.76);goal=14.81;weight=1.56
            # Short rural crossings may have a shallow underpass. A 6th layer is an ordering hint only.
            if f.uid=='w1539536675':goal=min(goal,18.4)
        if v in atgrade and is_surface:lo=hi=GND
        addrow([(change[v],1.)],goal,weight)
        bound([(change[v],1.)],lo,hi)
    # Piecewise linear grades. Penalize sharp changes in slope and join ramps over OSM way splits.
    tangent=defaultdict(list)
    for k,(row,axis) in enumerate(zip(ids,chains)):
        if not can_move[row].any():continue
        ix=change[row];ds=np.linalg.norm(np.diff(axis,axis=0),axis=1)
        f=items[k][0]
        maximum=.072 if f.h in ('trunk','motorway','primary') else .088
        if f.h in WALK:maximum=.096
        if heights[k]<0:maximum=.096
        for j,r in enumerate(ds):
            a,b=ix[j],ix[j+1]
            if a==-1 and b==-1:continue
            delta=[(a,-1),(b,1)]
            bound(delta,-maximum*r,maximum*r)
            addrow(delta,0.,2.73/sqrt(max(r,.04)))
            d=(axis[j+1]-axis[j])/r
            if a!=-1:tangent[a].append((b,d,r))
            if b!=-1:tangent[b].append((a,-d,r))
    for a,t in tangent.items():
        for j,(b,p,s) in enumerate(t):
            for c,d,r in t[j+1:]:
                if p@d>-.766:continue
                # keep tiny OSM segments from dominating conditioning
                addrow([(b,1/s),(c,1/r),(a,-1/s-1/r)],0.,min(31.,4.*sqrt(s*r)))
    # Soft constraints account for a few inconsistent joins on temporary works and parking ramps.
    # Keep the grade bound hard in all cases.
    for k,(u,v,xy,h,l,gap) in enumerate(crosses):
        row=[(change[q],w) for q,w in h]+[(change[q],-w) for q,w in l]
        bound(row+[(ni+k,1.)],gap,np.inf)
        addrow([(ni+k,1.)],0.,22. if min(heights[u],heights[v])<0 else 15.)
    total=ni+len(crosses)
    R=sp.csc_matrix((vs,(xs,ys)),shape=(len(values),total))
    H=sp.triu(R.T@R,format='csc')
    cost=-(R.T@np.asarray(values))
    C=sp.csc_matrix((avs,(axs,ays)),shape=(len(low),total))
    p=osqp.OSQP()
    p.setup(P=H,q=cost,A=C,l=np.array(low),u=np.array(high),eps_abs=.00013,eps_rel=.000012,polishing=True,verbose=False,max_iter=9000)
    solved=p.solve(raise_error=False)
    print('Profile fit',ni,'variables',len(crosses),'road crossings',solved.info.status,solved.info.iter,flush=True)
    if solved.info.status_val not in (1,2):raise RuntimeError(solved.info.status)
    height=np.full(n,GND);height[movable]=solved.x[:ni]
    height[np.abs(height-GND)<.0015]=GND
    check=[]
    for u,v,xy,h,l,gap in crosses:
        high=sum(height[q]*w for q,w in h)
        low=sum(height[q]*w for q,w in l)
        check.append(dict(upper=u,lower=v,xy=np.round(xy,3).tolist(),gap_m=round(float(high-low),4),target_m=gap))
    (QA/'deckfit.json').write_text(json.dumps(check),'utf8')
    print('Rendered gap below 4.8 m:',[(z['upper'],z['lower'],z['gap_m']) for z in check if z['gap_m']<4.8],flush=True)
    return [np.c_[q,height[i]] for q,i in zip(chains,ids)]
if __name__=='__main__':
    # Independent test against an existing network, without modifying any mesh.
    from audit import meta
    import roads
    items=[]
    for f in F:
        if not f.h or f.h in ['platform','proposed','bus_stop','services','elevator'] or f.g.geom_type not in ('LineString','MultiLineString'):continue
        lane,w,hub,z=roads.basic(f)
        for c in lines(f.g.intersection(domain)):
            if c.length>=.14:items.append((f,c,lane,w,hub,z,''))
    fitted=fit(items)
    trace=[dict(id=r[0].uid,xyh=a.round(4).tolist(),w=r[3]) for r,a in zip(items,fitted)]
    (QA/'road_trial.json').write_text(json.dumps(trace),'utf8')
