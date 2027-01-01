"""Independent sweep over ALL static interior prefab placements.
First reject projected bounding rectangles using the final collision domain.
A second pass clips triangles for a single template in asset coordinates.
The last test uses the actual scaled height of the asset on this floor.
"""
from inside.audit import *
from functools import lru_cache

def main():
    records=json.loads((OUT/'Interior.json').read_bytes())['meshes']
    rects=drawn()
    issues=collections.defaultdict(list)
    stats=collections.Counter();detail=collections.Counter()
    for obj in records:
        if not obj['prefab']:continue
        name=obj['name'];p0=np.asarray(obj['placements'])
        if not len(p0):continue
        if obj['material'] in ('WalkPace','WalkDoor') or '/TrackCase' in name:
            stats['dynamic']+=len(p0)
            continue
        stats['fixed']+=len(p0)
        x,y,z,a,sx,sy,sz=p0.T
        vx=np.cos(np.radians(a));vy=-np.sin(np.radians(a))
        points,ix=loadmesh(obj)
        lo=points.min(axis=0);hi=points.max(axis=0)
        span_x=np.abs(vx*sx)*(hi[0]-lo[0])*.5+np.abs(vy*sy)*(hi[1]-lo[1])*.5
        span_y=np.abs(vy*sx)*(hi[0]-lo[0])*.5+np.abs(vx*sy)*(hi[1]-lo[1])*.5
        cx=x+vx*sx*(hi[0]+lo[0])*.5-vy*sy*(hi[1]+lo[1])*.5
        cy=y+vy*sx*(hi[0]+lo[0])*.5+vx*sy*(hi[1]+lo[1])*.5
        # The convex projection of the whole object is a safe reject even
        # when the floor cuts off a part of its base or crown. Reuse across scales.
        whole=MultiPoint(points[:,:2]).convex_hull.buffer(.009,quad_segs=4)
        @lru_cache(40)
        def projected(low,high):
            faces=intersect_z(points[ix],low,high)
            if not len(faces):return Polygon()
            total=sh.union_all(faces,grid_size=.0005)
            return total.buffer(.008,quad_segs=2)
        @lru_cache(40)
        def hull(low,high):
            pts=points[points[:,2]<=high]
            if low<=lo[2] and high>=hi[2]:return MultiPoint(pts[:,:2]).convex_hull
            faces=intersect_z(points[ix],low,high)
            return sh.convex_hull(sh.geometrycollections(faces)) if len(faces) else Polygon()
        for key,(area,alt) in rects.items():
            floor=alt+.11;top=alt+1.953
            lowx,lowy,highx,highy=area.bounds
            ids=np.flatnonzero((z+sz*hi[2]>=floor)&(z+sz*lo[2]<=top)&
                (cx+span_x>=lowx)&(cx-span_x<=highx)&(cy+span_y>=lowy)&(cy-span_y<=highy))
            if not len(ids):continue
            shapes=sh.box(cx[ids]-span_x[ids],cy[ids]-span_y[ids],cx[ids]+span_x[ids],cy[ids]+span_y[ids])
            ids=ids[sh.intersects(area,shapes)]
            for i in ids:
                params=[vx[i]*sx[i],-vy[i]*sy[i],vy[i]*sx[i],vx[i]*sy[i],x[i],y[i]]
                if not area.intersects(af.affine_transform(whole,params)):continue
                # Reuse conservative envelopes for footprints before exact testing.
                m0=max(lo[2]-.001,np.floor((floor-z[i])/sz[i]*25)*.04)
                m1=min(hi[2]+.001,np.ceil((top-z[i])/sz[i]*25)*.04)
                if not area.intersects(af.affine_transform(hull(m0,m1).buffer(.009,quad_segs=4),params)):continue
                stats['tested']+=1
                arm=af.affine_transform(projected(m0,m1),params)
                if not area.intersects(arm):continue
                # Complete clipping verifies contacts with no height rounding.
                m0=max(lo[2]-.001,(floor-z[i])/sz[i])
                m1=min(hi[2]+.001,(top-z[i])/sz[i])
                true=af.affine_transform(projected(m0,m1),params)
                if not area.intersects(true):continue
                part=area.intersection(true)
                if part.area<=.000001:continue
                stats['affected']+=1;detail[name]+=1
                issues[key].append([name,int(i),round(part.area,6),np.round(part.bounds,4).tolist(),p0[i].tolist()])
    result=dict(counts=stats,types=detail,floors=issues)
    file_json(BUILD/'StaticInstances.json',result,True)
    print(stats,detail.most_common(15),flush=True)
    return result
if __name__=='__main__':main()
