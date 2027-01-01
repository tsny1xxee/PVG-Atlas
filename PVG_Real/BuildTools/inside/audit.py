"""Independent geometric check. Project original mesh triangles through the passenger headroom slab."""
from inside.core import *
import re
def intersect_z(tri,lo,hi):
    z=tri[:,:,2]
    sel=(np.minimum.reduce(z,axis=1)<=hi)&(np.maximum.reduce(z,axis=1)>=lo)
    a=tri[sel]
    if not len(a):return []
    b=np.roll(a,1,axis=1)
    pt=a[:,:,:2].copy()
    pt[(a[:,:,2]<lo)|(a[:,:,2]>hi)]=np.nan
    cloud=[pt]
    for level in (lo,hi):
        good=((a[:,:,2]<=level)&(b[:,:,2]>level))|((a[:,:,2]>level)&(b[:,:,2]<=level))
        dz=b[:,:,2]-a[:,:,2]
        t=(level-a[:,:,2])/np.where(good,dz,1.)
        q=a[:,:,:2]+(b[:,:,:2]-a[:,:,:2])*t[:,:,None]
        q[~good]=np.nan
        cloud.append(q)
    cloud=np.hstack(cloud)
    mask=np.isfinite(cloud[:,:,0])
    row=np.nonzero(mask)[0].astype('i')
    return sh.convex_hull(sh.multipoints(sh.points(cloud[mask]),indices=row))
def loadmesh(rec):
    t=(OUT/'Geometry'/(rec['name']+'.pvg')).read_bytes()
    magic,n,m=struct.unpack_from('<4sII',t)
    assert magic==b'PVGM'
    p=np.frombuffer(t,dtype='<f4',offset=12,count=n*14).reshape(n,14)[:,:3].astype(float)+rec['at']
    v=np.frombuffer(t,dtype='<u4',offset=12+n*56).reshape(m,3)
    return p,v
def objects():
    for path in sorted(OUT.glob('*.json')):
        if path.stem=='Interior':continue
        for item in json.loads(path.read_bytes()).get('meshes',[]):
            yield item
def for_box(rects,pl0,tol=.0,exclude=(),source=None,skip=None,head=2.12,foot=.115):
    '''Compute all rendered collisions before targeting the already expanded passenger space.'''
    report=collections.defaultdict(list)
    keys=list(rects);reg=[rects[k][0] for k in keys];elev=[rects[k][1] for k in keys]
    geo=sh.STRtree(reg)
    bboxes=np.array([g.bounds for g in reg]);elev=np.asarray(elev)
    def visit(verts,tri,name):
        pp=verts[tri]
        mn=pp.min(axis=1);mx=pp.max(axis=1)
        lo=mn.min(axis=0);hi=mx.max(axis=0)
        if hi[2]<min(elev)+foot or lo[2]>max(elev)+head:return
        for i in geo.query(box(*lo[:2],*hi[:2])):
            shape=reg[i];key=keys[i];z=elev[i]
            if skip and skip(key,name):continue
            if hi[2]<z+foot or lo[2]>z+head:continue
            x,y,u,v=bboxes[i]
            hit=(mn[:,0]<=u)&(mn[:,1]<=v)&(mx[:,0]>=x)&(mx[:,1]>=y)&(mn[:,2]<=z+head)&(mx[:,2]>=z+foot)
            if not hit.any():continue
            # broad phase by footprint before projecting
            ids=np.nonzero(hit)[0]
            mask=sh.intersects(shape,sh.box(mn[ids,0]-.001,mn[ids,1]-.001,mx[ids,0]+.001,mx[ids,1]+.001))
            ids=ids[mask]
            if not len(ids):continue
            projected=intersect_z(pp[ids],z+foot,z+head)
            part=projected[sh.intersects(shape,projected)] if len(projected) else []
            if not len(part):continue
            p=sh.union_all(sh.buffer(part,.024,quad_segs=1,cap_style='square',join_style='bevel'),grid_size=.002)
            if p.is_empty:continue
            c=sh.intersection(shape,p,grid_size=.002)
            if c.is_empty:continue
            report[key].append((name,c))
    for obj in (objects() if source is None else source):
        name=obj['name']
        if name.startswith(tuple(exclude)):continue
        if obj['prefab']:
            p0=np.asarray(obj.get('placements',[]))
            if not len(p0):continue
            bb=np.abs(np.asarray(obj['bbox'])).max()
            m=sh.box(p0[:,0]-bb,p0[:,1]-bb,p0[:,0]+bb,p0[:,1]+bb)
            k=geo.query(m,predicate='intersects')
            if not k.shape[1]:continue
            pts,tri=loadmesh(obj)
            for idx in set(k[0]):
                x,y,z,r,scx,scy,scz=p0[idx]
                vertices=pts*(scx,scy,scz)
                u=right(-r)
                vertices[:,:2]=vertices[:,:2]@np.array([u,left(u)])
                visit(vertices+(x,y,z),tri,name)
        else:
            lo,hi=obj['bbox']
            if hi[2]<min(elev)+foot or lo[2]>max(elev)+head:continue
            if not len(geo.query(box(*lo[:2],*hi[:2]),predicate='intersects')):continue
            p,t=loadmesh(obj)
            visit(p,t,name)
    return report
def format_report(report):
    records={}
    for key,groups in report.items():
        dat=collections.defaultdict(list)
        for name,g in groups:dat[name].append(g)
        out=[]
        for name,geos in dat.items():
            u=merged(geos);parts=sorted(list(polys(u)),key=lambda p:-p.area)
            out.append([name,round(u.area,3),len(parts),[np.round(p.bounds,3).tolist() for p in parts[:15]]])
        records[key]=sorted(out,key=lambda a:-a[1])
    return records
def audit_runtime():
    data=json.loads((RDATA/'PVG_Walk.json').read_bytes())
    targets={}
    for d in data['floors']:
        shape=Polygon()
        for path in sorted(d['loops'],key=lambda q:-Polygon(np.array(q).reshape(-1,2)).area):
            p=Polygon(np.array(path).reshape(-1,2))
            if p.area<=.02:continue
            shape=shape.symmetric_difference(clean(p))
        targets[d['id']]=(shape,d['z'])
    return targets
def drawn():
    data=json.loads((RDATA/'PVG_Walk.json').read_bytes())
    targets={}
    for d in data['floors']:
        shapes=[Polygon(np.asarray(path).reshape(-1,2)) for path in d['loops']]
        poly=sh.build_area(sh.union_all([a.boundary for a in shapes]))
        sh.prepare(poly)
        targets[d['id']]=(poly,d['z'])
    return targets
def from_drawn():
    res=for_box(drawn(),None)
    # The entrance wings are interlocked. JetNNN and ViewNNN only exist
    # after control has transferred to the corresponding passenger route.
    # Keep their public-area projections as separate, inspectable evidence.
    idle=collections.defaultdict(list)
    active=collections.defaultdict(list)
    for key,groups in res.items():
        for name,area in groups:
            target=active if re.fullmatch(r'Onboard/(?:Jet|View)\d{3}',name) else idle
            target[key].append((name,area))
    file_json(BUILD/'GateFootprints.json',format_report(active),True)
    file_json(BUILD/'Audit.json',format_report(idle),True)
    print('Static contacts',[(k,len(v)) for k,v in idle.items()])
    print('Operating entrance zones',[(k,len(v)) for k,v in active.items()])
    return idle
def inside(own=False,head=1.967):
    # Evaluate all unique, static surfaces independently of the builder.
    # Sliding doors are animated and are verified separately in motion.
    models=json.loads((OUT/'Interior.json').read_bytes())['meshes']
    data=[x for x in models if not x['prefab'] and x['material'] not in ['WalkDoor']]
    def skip(key,name):
        return (name.startswith('Inside/'+key+'/'))!=own
    res=for_box(drawn(),None,source=data,skip=skip,head=head,foot=.111)
    doc=format_report(res)
    file_json(BUILD/('Fixtures.json' if own else 'Overhang.json'),doc,True)
    for k,v in doc.items():print(k,len(v),[r[:3] for r in v[:4]])
    return res
if __name__=='__main__':
    import sys
    if '--over' in sys.argv:inside()
    elif '--same' in sys.argv:inside(True)
    else:from_drawn()

