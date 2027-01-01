"""Join contiguous OSM seawall segments for the far shore. All points use the same PVG frame."""
from geometry import *
def outline():
    import osmium as osm
    raw=DATA/'shanghai-20261225.osm.pbf'
    source=osm.FileProcessor(str(raw)).with_locations().with_filter(osm.filter.TagFilter(('natural','coastline')))
    segments={}
    for f in source:
        if f.type_str()!='w' or len(f.nodes)<2:continue
        a=np.array([(q.lon,q.lat) for q in f.nodes if q.location.valid()])
        if len(a)<2:continue
        g=sh.transform(LineString(a),local,interleaved=False)
        if not g.intersects(box(-22500,-36000,28000,29500)):continue
        segments[f.id]=g
    raw=sh.line_merge(MultiLineString(list(segments.values())))
    mainland=next(f for f in lines(raw) if f.distance(Point(4305.,-4587.))<15)
    if mainland.coords[0][1]>mainland.coords[-1][1]:mainland=sh.reverse(mainland)
    shores=mainland.simplify(2.,preserve_topology=False)
    print('Main coast length:',round(shores.length),'m, limits',shores.bounds)
    if not shores.is_ring:
        a,b=shores.coords[0],shores.coords[-1]
        main=clean(Polygon([*shores.coords,(b[0]-11200,b[1]+20700),(-26000,54000),(-90000,54000),(-90000,-65000),(a[0]-17500,a[1]-21500)]))
    else:main=clean(Polygon(shores))
    others=[clean(Polygon(g)) for g in lines(raw) if g.is_ring and g.length>300 and g.distance(Point(0,0))<23500 and not g.equals(mainland)]
    main=sh.union_all([main,*others])
    assert main.contains(Point(0.,0.)) and not main.contains(Point(8200.,0)),str(main.bounds)
    return main,shores
if __name__=='__main__':
    g,shore=outline()
    (QA/'land.wkb').write_bytes(sh.to_wkb(g))
    (QA/'seawall.wkb').write_bytes(sh.to_wkb(shore))
