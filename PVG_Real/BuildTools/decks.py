"""Read back the interpolated 3-D road graph. Diagnose grade and layer conflicts."""
from audit import *
def split(rows):
    return [np.asarray(x['xyh']) for x in rows]
def elevated(s):
    return s['z']>.24 or s['z']<0 or s.get('gallery',False)
def node(p):
    return tuple(int(round(v*100.)) for v in p[:2])
def conflicts(axes,rec):
    geom=[LineString(a[:,:2]) for a in axes]
    pairs=STRtree(geom).query(geom,predicate='intersects')
    hits=[];touches=[];grade=[]
    for i,j in pairs.T:
        if i>=j or (not elevated(rec[i]) and not elevated(rec[j]) and all(rec[k].get('z_min_m',.073)>.00 and rec[k].get('z_max_m',.073)<.20 for k in [i,j])):continue
        def pos(i,p):
            a=axes[i];d=np.linalg.norm(a[:,:2]-p,axis=1)
            b=geom[i].project(Point(p))
            height=np.interp(b,np.r_[0,np.linalg.norm(np.diff(a[:,:2],axis=0),axis=1).cumsum()],a[:,2])
            return bool(d.min()<.02),round(float(height),4),round(min(b,geom[i].length-b),3)
        for g in parts(geom[i].intersection(geom[j]),'Point'):
            p=np.array(g.coords[0])
            n,h,end=pos(i,p)
            m,z,start=pos(j,p)
            row=dict(id1=int(i),id2=int(j),xy=p.round(3).tolist(),z1=h,z2=z,gap=round(abs(h-z),4),e1=end,e2=start,level1=rec[i]['level'],level2=rec[j]['level'])
            if not elevated(rec[i]) and not elevated(rec[j]) and not (n and m):grade.append(row)
            elif n and m and rec[i].get('gallery',False)==rec[j].get('gallery',False):touches.append(row)
            else:hits.append(row)
    return hits,touches,grade
def main():
    src=read(QA/'road_graph.json')
    r=meta('Access')['links'];coords=split(src)
    hits,touches,grade_contacts=conflicts(coords,r)
    jump=[t for t in touches if t['gap']>.05]
    mistaken=[t for t in hits if t['gap']<4.8]
    grade=[];ends=collections.defaultdict(list)
    for i,(s,a) in enumerate(zip(r,coords)):
        slope=np.max(np.abs(np.diff(a[:,2]))/np.linalg.norm(np.diff(a[:,:2],axis=0),axis=1))
        grade.append(float(slope))
        for j in [0,-1]:ends[node(a[j])].append((i,float(a[j,2])))
    fails=[rows for rows in ends.values() if max(z for i,z in rows)-min(z for i,z in rows)>.05]
    highway=[t for t in hits if not {r[t[k]]['category'] for k in ('id1','id2')} & {'footway','pedestrian','cycleway','path','steps'}]
    rail=[]
    from profiles import zrail
    roadgeom=[LineString(a[:,:2]) for a in coords]
    tree=STRtree(roadgeom)
    for f in F:
        if f.t.get('railway') not in ('monorail','subway') or f.g.geom_type!='LineString' or f.t.get('tunnel') or tagnum(f.t.get('layer'))<0:continue
        for k in tree.query(f.g,predicate='intersects'):
            for p in parts(roadgeom[k].intersection(f.g),'Point'):
                a=coords[k]
                h=np.interp(roadgeom[k].project(p),np.r_[0,np.linalg.norm(np.diff(a[:,:2],axis=0),axis=1).cumsum()],a[:,2])
                tr=zrail(f,p.x,p.y)
                rail.append(dict(rail=f.uid,road=r[k]['id'],category=r[k]['category'],x=round(p.x,3),y=round(p.y,3),road_z=round(h,4),rail_z=round(tr,4),gap_m=round(abs(h-tr),4)))
    print('low rail',[(p['rail'],p['road'],p['gap_m']) for p in rail if p['gap_m']<4.80][:16])
    csvtable('grade_rail',rail)
    data=dict(surface_intersections=len(grade_contacts),surface_delta_m=max([p['gap'] for p in grade_contacts]+[0.]),elevated_junctions=len(touches),junction_mismatch=len(jump),coincident_endpoints=sum(len(v)>=2 for v in ends.values()),disconnected_endpoints=len(fails),crossings=len(hits),
      road_vehicle_crossings=len(highway),min_vehicle_crossing_gap_m=min(p['gap'] for p in highway),rail_intersections=len(rail),
        min_rail_gap_m=float(min(p['gap_m'] for p in rail)),under_4_8m=len(mistaken),grades_above_10pct=sum(a>.1001 for a in grade),max_grade=round(max(grade),5))
    print(data)
    print('height discontinuities',[(x['id1'],x['id2'],x['gap']) for x in jump][:20])
    print('short gaps',[(x['id1'],x['id2'],x['gap']) for x in mistaken][:26])
    csvtable('grade_crossings',hits)
    csvtable('grade_junctions',touches)
    if grade_contacts:csvtable('grade_surface',grade_contacts)
    csvtable('grade_links',[dict(segment=i,way=v['id'],category=v['category'],grade=round(g,6)) for i,(v,g) in enumerate(zip(r,grade))])
    (QA/'grades.json').write_text(json.dumps(dict(**data,jumps=jump,short=mistaken,breaks=fails),indent=2),'utf8')
if __name__=='__main__':main()
